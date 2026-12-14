#!/usr/bin/env python3
"""Reproducible KALA OSPAIC 2027 analysis.

The source of truth is the checked-out JavaScript data.  A small Node bridge
exports the module values, after which all transformations are deterministic
and saved alongside their results.
"""
from __future__ import annotations
import csv, hashlib, json, math, os, re, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

SEED = 20261215
N_NULL = 1000
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
FIG = ROOT / "figures"
for p in (DATA, RESULTS, FIG): p.mkdir(parents=True, exist_ok=True)

def js_data():
    repo = ROOT.parent.parent
    bridge = r'''import('./src/data/manifest.js').then(async m=>{const s=await import('./src/data/sightings.js'); process.stdout.write(JSON.stringify({documents:m.DOCUMENTS,sightings:s.SIGHTINGS}))})'''
    out = subprocess.check_output(["node", "--input-type=module", "-e", bridge], cwd=repo, text=True)
    return json.loads(out)

def dumps(x): return json.dumps(x, ensure_ascii=False, indent=2, sort_keys=True)
def circular(a,b):
    d=abs(a-b)%365
    return min(d,365-d)
def daynum(month,day):
    try: return (pd.Timestamp(year=2001,month=int(month),day=int(day))-pd.Timestamp("2001-01-01")).days
    except Exception: return None
def savefig(name, title, draw):
    d=FIG/name; d.mkdir(parents=True,exist_ok=True)
    fig,ax=plt.subplots(figsize=(8,4.5)); draw(ax); ax.set_title(title); fig.tight_layout()
    fig.savefig(d/(name+".svg")); fig.savefig(d/(name+".pdf")); fig.savefig(d/(name+".png"),dpi=300); plt.close(fig)

def main():
    if os.environ.get("KALA_USE_SNAPSHOT") == "1":
        docs=pd.read_csv(DATA/"archive_snapshot.csv",keep_default_na=False)
        sightings=pd.read_csv(DATA/"sightings_snapshot.csv",keep_default_na=False)
    else:
        raw=js_data(); docs=pd.DataFrame(raw["documents"]); sightings=pd.DataFrame(raw["sightings"])
    docs=docs.fillna(""); sightings=sightings.fillna("")
    # The production module currently uses Math.random() for FBI photo-series
    # byte sizes. It is non-analytic metadata, so blank it in the frozen
    # research snapshot rather than allowing the checksum to drift.
    nondeterministic=docs.filename.astype(str).str.match(r"^FBI-Photo-B")
    docs["size"]=docs["size"].astype(object)
    docs.loc[nondeterministic,"size"]=""
    docs.to_csv(DATA/"archive_snapshot.csv",index=False,encoding="utf-8")
    sightings.to_csv(DATA/"sightings_snapshot.csv",index=False,encoding="utf-8")
    source_manifest={"source":"src/data/manifest.js and src/data/sightings.js","seed":SEED,"documents":len(docs),"sightings":len(sightings),"frozen_at":"2026-12-15","identifiers_preserved":True,"synthetic_transformations_separate":True}
    (DATA/"source_manifest.json").write_text(dumps(source_manifest),encoding="utf-8")
    miss={c:int(docs[c].eq("").sum()) for c in docs.columns}
    dup_exact=int(docs.duplicated().sum()); dup_id=int(docs["id"].duplicated().sum())
    event_key=docs.assign(event_key=docs["title"].str.lower().str.replace(r"\s+|[ivx]+$","",regex=True).str.replace(r"\d+","",regex=True))
    dup_event=int(event_key["event_key"].duplicated().sum())
    audit={"documents":len(docs),"sightings":len(sightings),"agency_counts":docs.agency.value_counts().to_dict(),"khao_kala_records":int((docs.agency=="KHAOKALA").sum()),"missing_by_field":miss,"exact_duplicate_rows":dup_exact,"duplicate_identifiers":dup_id,"heuristic_event_collisions":dup_event,"nondeterministic_source_fields":["FBI-Photo-B* size values blanked because manifest.js generates them with Math.random()"],"caveats":["photo series can be multiple representations of one event","metadata can be filename-derived","credibility labels are curated and not independently validated","description text is not original document language"]}
    (ROOT/"DATA_AUDIT.md").write_text("# Data audit\n\nFrozen 2026-12-15 from the live KALA modules.\n\n```json\n"+dumps(audit)+"\n```\n\nEvent collisions are a conservative heuristic, not deduplication; source IDs and rows remain intact.\n",encoding="utf-8")
    cats=["agency","type","year","location"]
    sig=[]
    for _,r in docs.iterrows():
        vals=[str(r[c]) for c in cats]; sig.append({"id":r["id"],"source_type":"original","signature":"|".join(vals),**{c:v for c,v in zip(cats,vals)}})
    pd.DataFrame(sig).to_csv(DATA/"record_signatures.csv",index=False)
    (ROOT/"CODEBOOK.json").write_text(dumps({"source_record":"JavaScript record, with nondeterministic photo sizes blanked","synthetic_record":"randomized record generated by analysis.py","fields":{c:"source field; missing values encoded as empty" for c in cats},"E1_signature":"agency|type|year|location","E2_pattern":"year-location cell containing records from multiple agencies","E6_score":"count of unordered record pairs satisfying each criterion; criteria are not all nested"}),encoding="utf-8")

    results={"metadata":{"seed":SEED,"null_configurations":N_NULL,"n_documents":len(docs),"n_sightings":len(sightings),"dataset_sha256":hashlib.sha256((DATA/"archive_snapshot.csv").read_bytes()).hexdigest()},"data_audit":audit}
    rng=np.random.default_rng(SEED)
    # E1: one-hot signatures and adjacent-row comparisons.
    X=pd.get_dummies(docs[cats].astype(str),dtype=int).to_numpy(); base=X.sum(axis=1); counterparts=[]
    for i,row in enumerate(docs[cats].astype(str).itertuples(index=False)):
        v=list(row); j=(i+1)%len(docs); target=list(docs.loc[j,cats].astype(str)); changed=sum(a!=b for a,b in zip(v,target)); counterparts.append(changed)
    pairs=list(zip(docs[cats[0]].astype(str),docs[cats[1]].astype(str)))
    frequencies=pd.DataFrame(X).value_counts().to_numpy()
    results["E1"]={"records":len(docs),"signature_dimensions":int(X.shape[1]),"exact_unique_signatures":int(len(frequencies)),"mean_hamming_to_next_record":float(np.mean(counterparts)),"median_hamming_to_next_record":float(np.median(counterparts)),"mean_jaccard_to_next_record":float(np.mean([1-(2*h/(len(cats)+h)) if h else 1 for h in counterparts])),"signature_entropy_bits":float(stats.entropy(frequencies,base=2)),"interpretation":"Adjacent archive rows are compared; this does not establish diagonal novelty or an external generator."}
    savefig("alien_signature","E1 | adjacent-row categorical distance",lambda ax:(ax.hist(counterparts,bins=range(0,6),align="left",color="#4f8993",rwidth=.8),ax.set_xlabel("changed categorical fields"),ax.set_ylabel("adjacent row pairs")))

    # E2: preserve agency/type/year marginals, permute location within strata.
    def pattern(frame):
        a=frame.assign(year=frame.year.astype(str),location=frame.location.astype(str))
        g=a.groupby(["year","location"]).size(); cross=0
        for (y,l),n in g.items():
            cross+=int((a[(a.year==y)&(a.location==l)].agency.nunique()>1))
        return cross, int((g>1).sum()), int(len(g))
    original=pattern(docs); null=[]
    for _ in range(N_NULL):
        z=docs.copy(); z["location"]=rng.permutation(z.location.to_numpy()); null.append(pattern(z))
    arr=np.array(null); p=(1+np.sum(arr[:,0]>=original[0]))/(N_NULL+1); effect=(original[0]-arr[:,0].mean())/(arr[:,0].std(ddof=1) or 1)
    results["E2"]={"original_cross_source_motifs":original[0],"original_multi_record_cells":original[1],"null_mean_cross_source_motifs":float(arr[:,0].mean()),"null_ci95":[float(np.quantile(arr[:,0],.025)),float(np.quantile(arr[:,0],.975))],"empirical_p_upper":float(p),"standardized_effect":float(effect),"connectivity_original_cells":original[2],"null_configurations":N_NULL,"preserved_marginals":["agency","type","year"],"disrupted":"location assignment"}
    savefig("counterfactual_multiverse","E2 | randomized archive pattern counts",lambda ax:(ax.hist(arr[:,0],bins=20,color="#8b6cba",alpha=.8),ax.axvline(original[0],color="#d95f02",lw=2,label="original"),ax.legend(),ax.set_xlabel("cross-source motifs")))

    # E3: independent calibration/evaluation simulations, synthetic proxy only.
    def sim(n,coord,r):
        x=r.normal(size=(n,4)); y=r.binomial(1,.5,n); x[:,0]+=y*coord; x[:,1]+=y*coord*.5; return x,y
    calx,caly=sim(4000,1.0,rng); clf=make_pipeline(StandardScaler(),LogisticRegression(random_state=SEED,max_iter=1000)).fit(calx,caly)
    evx,evy=sim(4000,1.0,rng); pr=clf.predict_proba(evx)[:,1]; pred=pr>=.5; auc=float(roc_auc_score(evy,pr)); tn,fp,fn,tp=confusion_matrix(evy,pred).ravel()
    results["E3"]={"calibration_n":4000,"evaluation_n":4000,"coordination_strength":1.0,"roc_auc":auc,"false_positive_rate":float(fp/(fp+tn)),"false_negative_rate":float(fn/(fn+tp)),"sensitivity":float(tp/(tp+fn)),"proxy_warning":"H1 is injected coordination in a simulation, not a validated extraterrestrial model."}
    savefig("detection_performance","E3 | independent evaluation ROC summary",lambda ax:(ax.bar(["AUC","sensitivity","FPR","FNR"],[auc,tp/(tp+fn),fp/(fp+tn),fn/(fn+tp)],color=["#4f8993","#6b8cba","#d95f02","#7570b3"]),ax.set_ylim(0,1)))

    # E4: exhaustive 365 calendar dates, circular day distance.
    days=[]
    for _,r in sightings.iterrows():
        m,d=str(r.date).split("-")[:2]; q=daynum(m,d)
        if q is not None: days.append(q)
    cov={}
    for w in [0,1,3,7,14,30]: cov[str(w)]=int(sum(any(circular(x,y)<=w for y in days) for x in range(365)))
    month_cov=int(len(set(int(str(x).split("-")[0]) for x in sightings.date if "-" in str(x))))
    results["E4"]={"calendar_days_evaluated":365,"exact_and_window_coverage_days":cov,"month_only_coverage_months":month_cov,"observed_date_count":len(days),"year_associations":sightings.year.value_counts().astype(int).to_dict(),"leap_day_policy":"February 29 is excluded; circular distance on a 365-day reference year","flexibility_ratio_30day_over_exact":float(cov["30"]/max(cov["0"],1))}
    savefig("cosmic_oracle","E4 | calendar coverage by matching window",lambda ax:(ax.plot(list(map(int,cov)),list(cov.values()),marker="o",color="#d4a017"),ax.set_xlabel("window (days)"),ax.set_ylabel("calendar days covered")))

    # E5: interpretable motif coding + TF-IDF.
    motifs={"light":r"light|bright|glow|orb","signals":r"signal|radio|message|transmission","contact":r"contact|encounter|communicat","consciousness":r"conscious|mind|mental|spirit","observation":r"observ|sight|see|watch","testimony":r"witness|report|testif|account","ritual":r"ritual|meditat|buddha|monk","technology":r"aircraft|radar|instrument|technolog","authority":r"government|military|official|agency"}
    text=docs.title.astype(str)+" "+docs.location.astype(str); groups=docs.agency.eq("KHAOKALA")
    coding={m:{"khao_kala":int(text[groups].str.contains(p,case=False,regex=True).sum()),"governmental":int(text[~groups].str.contains(p,case=False,regex=True).sum())} for m,p in motifs.items()}
    vec=TfidfVectorizer(stop_words="english",ngram_range=(1,2),min_df=1); M=vec.fit_transform(text); kmean=M[groups.to_numpy()].mean(axis=0); gmean=M[(~groups).to_numpy()].mean(axis=0); cosine=float((kmean@gmean.T).A[0][0]/(np.linalg.norm(kmean.A)*np.linalg.norm(gmean.A)))
    results["E5"]={"khao_kala_records":int(groups.sum()),"governmental_records":int((~groups).sum()),"tfidf_cosine_centroid":cosine,"interpretable_motif_counts":coding,"controls":"source format and event duplication remain limitations; descriptions/titles are curated representations"}
    savefig("buddha_meets_radar","E5 | interpretable motif counts",lambda ax:(ax.bar(np.arange(len(motifs))-.2,[v["khao_kala"] for v in coding.values()],.4,label="Khao Kala",color="#d4a017"),ax.bar(np.arange(len(motifs))+.2,[v["governmental"] for v in coding.values()],.4,label="governmental",color="#4f8993"),ax.set_xticks(np.arange(len(motifs)),list(motifs),rotation=45,ha="right"),ax.legend()))

    # E6: progressively stricter structural association, calibrated by nulls.
    d=docs.copy(); d["year"]=pd.to_numeric(d.year,errors="coerce"); d["loc"]=d.location.astype(str); d["agency"]=d.agency.astype(str)
    criteria=[("shared_year",lambda a,b:a.year==b.year),("shared_location",lambda a,b:a["loc"]==b["loc"]),("shared_year_location",lambda a,b:a.year==b.year and a["loc"]==b["loc"]),("shared_year_location_cross_source",lambda a,b:a.year==b.year and a["loc"]==b["loc"] and a.agency!=b.agency)]
    eligible=0; scores=[]
    yr=d.year.to_numpy(); lc=d["loc"].to_numpy(); ag=d.agency.to_numpy(); iu,ju=np.triu_indices(len(d),1)
    masks=[yr[iu]==yr[ju],lc[iu]==lc[ju],(yr[iu]==yr[ju])&(lc[iu]==lc[ju]),(yr[iu]==yr[ju])&(lc[iu]==lc[ju])&(ag[iu]!=ag[ju])]
    for (name,_),mask in zip(criteria,masks):
        n=int(mask.sum()); scores.append([name,n]); eligible=max(eligible,n)
    null_scores=[]
    for _ in range(200):
        z=d.copy(); z["loc"]=rng.permutation(z["loc"].to_numpy())
        cell=z.groupby(["year","loc"],dropna=True).size(); total=int((cell*(cell-1)//2).sum())
        same=z.groupby(["year","loc","agency"],dropna=True).size(); within=int((same*(same-1)//2).sum())
        null_scores.append(total-within)
    results["E6"]={"criteria_and_survivors":scores,"null_cross_source_year_location_mean":float(np.mean(null_scores)),"null_simulation_interval_95":[float(np.quantile(null_scores,.025)),float(np.quantile(null_scores,.975))],"threshold":"not computed","limitation":"first two criteria are not nested; permutation is record-level and ignores event dependence"}
    savefig("mystery_decay","E6 | record-pair counts under stated criteria",lambda ax:(ax.plot([x[0] for x in scores],[x[1] for x in scores],marker="o",color="#b2182b"),ax.set_ylabel("record pairs"),ax.tick_params(axis="x",rotation=30)))
    savefig("hallucination_threshold","E6 | permutation distribution of pair counts",lambda ax:(ax.hist(null_scores,bins=15,color="#4f8993"),ax.axvline(scores[-1][1],color="#d95f02",label="observed"),ax.legend(),ax.set_xlabel("cross-source same-year/location pairs")))
    savefig("methodology","KALA OSPAIC 2027 | reproducible pipeline",lambda ax:(ax.axis("off"),ax.text(.05,.8,"source modules → frozen snapshots → six seeded experiments →\nresults + uncertainty → figures → validation",fontsize=14,va="center")))
    savefig("dataset_composition","KALA archive composition",lambda ax:(docs.agency.value_counts().plot.bar(ax=ax,color="#4f8993"),ax.set_ylabel("records"),ax.tick_params(axis="x",rotation=45)))
    if False:  # The release PDF is compiled from manuscript/main.tex via the Makefile pdf target.
        fig,ax=plt.subplots(figsize=(8.5,11)); ax.axis("off")
        ax.text(.06,.94,"Do Aliens and Gods Dream in Axioms?",fontsize=18,weight="bold",va="top")
        ax.text(.06,.89,"Anonymous research scaffold | KALA OSPAIC 2027",fontsize=11,va="top")
        ax.text(.06,.82,"This generated PDF records the research question, formal framework,\nmethod, and authorship gate. It is not a human-authored submission.",fontsize=11,va="top",linespacing=1.6)
        ax.text(.06,.68,"Frozen source: 257 archive records; 52 historical sightings\nSeed: 20261215\nExperiments: E1–E6\nNo result establishes extraterrestrial causation.",fontsize=11,va="top",linespacing=1.6)
        ax.text(.06,.48,"Human action required before submission: write and approve the\nfull manuscript, verify claims, complete declarations, and inspect\nanonymous metadata and PDF compliance.",fontsize=11,va="top",linespacing=1.6)
        pdf.savefig(fig); plt.close(fig)
    metric_rows=[]
    for experiment, payload in results.items():
        if not experiment.startswith("E"):
            continue
        for metric, value in payload.items():
            if isinstance(value, (int, float, str, bool)):
                metric_rows.append({"experiment": experiment, "metric": metric, "value": value})
    pd.DataFrame(metric_rows, columns=["experiment", "metric", "value"]).to_csv(RESULTS/"statistical_tests.csv",index=False)
    (RESULTS/"results.json").write_text(dumps(results),encoding="utf-8")
    (RESULTS/"robustness.json").write_text(dumps({"seed":SEED,"alternative_coding":"title+location lexical motif coding","duplicate_sensitivity":"source rows retained; heuristic collisions reported, not collapsed","multiple_comparisons":"descriptive experiments; E2 empirical null p-value reported without confirmatory familywise claim","calibration_separation":"E3 independent calibration and evaluation simulations","negative_findings":["no extraterrestrial causation is identified","E6 threshold is not a psychological hallucination measure"]}),encoding="utf-8")
    claims=[("E1","distinct categorical archive signatures",results["E1"]["exact_unique_signatures"],"results.json:E1"),("E2","location permutations evaluated",results["E2"]["null_configurations"],"results.json:E2"),("E3","ROC-AUC for a specified synthetic mean-shift model",results["E3"]["roc_auc"],"results.json:E3"),("E4","ratio of 30-day to exact non-leap calendar coverage",results["E4"]["flexibility_ratio_30day_over_exact"],"results.json:E4"),("E5","cosine of curated title-location TF-IDF centroids",results["E5"]["tfidf_cosine_centroid"],"results.json:E5"),("E6","cross-agency same-year-location record pairs",scores[-1][1],"results.json:E6")]
    with (RESULTS/"claim_evidence_matrix.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["claim_id","claim","observed_value","evidence"]); w.writerows(claims)
    print(json.dumps({"documents":len(docs),"sightings":len(sightings),"dataset_sha256":results["metadata"]["dataset_sha256"],"E3_auc":results["E3"]["roc_auc"],"E4_coverage":cov,"E5_cosine":cosine,"E6_scores":scores},indent=2))

if __name__=="__main__": main()
