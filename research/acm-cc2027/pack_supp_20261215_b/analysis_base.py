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
    bridge = r'''import('./src/data/manifest.js').then(async m=>{const s=await import('./src/data/sightings.js'); process.stdout.write(JSON.stringify({documents:m.DOCUMENTS,videos:m.VIDEOS,sightings:s.SIGHTINGS}))})'''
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
        if (DATA/"videos_snapshot.csv").exists():
            videos=pd.read_csv(DATA/"videos_snapshot.csv",keep_default_na=False)
        else:
            videos=pd.DataFrame(js_data()["videos"])
        sightings=pd.read_csv(DATA/"sightings_snapshot.csv",keep_default_na=False)
    else:
        raw=js_data(); docs=pd.DataFrame(raw["documents"]); videos=pd.DataFrame(raw["videos"]); sightings=pd.DataFrame(raw["sightings"])
    docs=docs.fillna(""); videos=videos.fillna(""); sightings=sightings.fillna("")
    # The production module currently uses Math.random() for FBI photo-series
    # byte sizes. It is non-analytic metadata, so blank it in the frozen
    # research snapshot rather than allowing the checksum to drift.
    nondeterministic=docs.filename.astype(str).str.match(r"^FBI-Photo-B")
    docs["size"]=docs["size"].astype(object)
    docs.loc[nondeterministic,"size"]=""
    docs["record_type"]="document"
    docs["source_organization"]=docs["agency"].astype(str)
    docs["date_meaning"]="catalogued year; meaning not documented in manifest"
    docs["missing_date"]=docs["year"].astype(str).isin(["", "nan", "None"])
    docs["geographic_precision"]=docs["location"].astype(str).map(lambda x: "unknown" if x in ("", "Unknown") else ("specific" if "," in x else "broad"))
    docs["metadata_origin"]=docs["filename"].astype(str).map(lambda x: "filename-derived or curated catalog" if x else "unknown")
    docs["potential_event_family"]=docs.apply(lambda r: re.sub(r"[^a-z0-9]+", " ", f"{r.get('title','')} {r.get('location','')} {r.get('year','')}").strip(),axis=1)
    docs["provenance_status"]="source record in KALA manifest; historical validation not established"
    videos["record_type"]="video_metadata"
    videos["source_organization"]=videos.get("agency",pd.Series(["VIDEO"]*len(videos))).astype(str)
    videos["date_meaning"]="catalogued year; video event date not independently established"
    videos["missing_date"]=videos.get("year",pd.Series([""]*len(videos))).astype(str).isin(["", "nan", "None"])
    videos["geographic_precision"]=videos.get("location",pd.Series(["Unknown"]*len(videos))).astype(str).map(lambda x: "unknown" if x in ("", "Unknown") else ("specific" if "," in x else "broad"))
    videos["metadata_origin"]="video manifest metadata"
    videos["potential_event_family"]=videos.apply(lambda r: re.sub(r"[^a-z0-9]+", " ", f"{r.get('title','')} {r.get('location','')} {r.get('year','')}").strip(),axis=1)
    videos["provenance_status"]="video metadata; media content not analyzed in this release"
    docs.to_csv(DATA/"archive_snapshot.csv",index=False,encoding="utf-8")
    videos.to_csv(DATA/"videos_snapshot.csv",index=False,encoding="utf-8")
    sightings.to_csv(DATA/"sightings_snapshot.csv",index=False,encoding="utf-8")
    source_manifest={"source":"src/data/manifest.js and src/data/sightings.js","seed":SEED,"documents":len(docs),"videos":len(videos),"sightings":len(sightings),"frozen_at":"2026-12-15","identifiers_preserved":True,"synthetic_transformations_separate":True,"units_separate":True}
    (DATA/"source_manifest.json").write_text(dumps(source_manifest),encoding="utf-8")
    miss={c:int(docs[c].eq("").sum()) for c in docs.columns}
    dup_exact=int(docs.duplicated().sum()); dup_id=int(docs["id"].duplicated().sum())
    event_key=docs.assign(event_key=docs["title"].str.lower().str.replace(r"\s+|[ivx]+$","",regex=True).str.replace(r"\d+","",regex=True))
    dup_event=int(event_key["event_key"].duplicated().sum())
    audit={"documents":len(docs),"videos":len(videos),"sightings":len(sightings),"agency_counts":docs.agency.value_counts().to_dict(),"khao_kala_records":int((docs.agency=="KHAOKALA").sum()),"governmental_records":int((docs.agency!="KHAOKALA").sum()),"missing_by_field":miss,"exact_duplicate_rows":dup_exact,"duplicate_identifiers":dup_id,"heuristic_event_collisions":dup_event,"nondeterministic_source_fields":["FBI-Photo-B* size values blanked because manifest.js generates them with Math.random()"],"caveats":["documents, videos and sightings are separate observational units","photo series can be multiple representations of one event","metadata can be filename-derived","credibility labels are curated and not independently validated","description text is not original document language","inferred event families are sensitivity-analysis proxies"]}
    (ROOT/"DATA_AUDIT.md").write_text("# Data audit\n\nFrozen 2026-12-15 from the live KALA modules.\n\n```json\n"+dumps(audit)+"\n```\n\nEvent collisions are a conservative heuristic, not deduplication; source IDs and rows remain intact.\n",encoding="utf-8")
    cats=["agency","type","year","location"]
    sig=[]
    for _,r in docs.iterrows():
        vals=[str(r[c]) for c in cats]; sig.append({"id":r["id"],"source_type":"original","signature":"|".join(vals),**{c:v for c,v in zip(cats,vals)}})
    pd.DataFrame(sig).to_csv(DATA/"record_signatures.csv",index=False)
    (ROOT/"CODEBOOK.json").write_text(dumps({"source_record":"JavaScript record, with nondeterministic photo sizes blanked","synthetic_record":"randomized record generated by analysis.py","fields":{c:"source field; missing values encoded as empty" for c in cats},"E1_signature":"agency|type|year|location","E2_pattern":"year-location cell containing records from multiple agencies","E6_score":"count of unordered record pairs satisfying each criterion; criteria are not all nested"}),encoding="utf-8")

    results={"metadata":{"seed":SEED,"null_configurations":N_NULL,"n_documents":len(docs),"n_videos":len(videos),"n_sightings":len(sightings),"dataset_sha256":hashlib.sha256((DATA/"archive_snapshot.csv").read_bytes()).hexdigest()},"data_audit":audit}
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

    # Revised E1: a finite binary diagonal construction. Counterparts are
    # synthetic and are not claimed to be observed archival signatures.
    e1_n=min(64,len(docs)); e1_source=docs.head(e1_n).copy()
    B=pd.get_dummies(docs[cats].astype(str),dtype=int).to_numpy()
    lib={tuple(row.tolist()) for row in B[:e1_n]}; diag=[]
    for i,row in enumerate(B[:e1_n]):
        candidate=row.copy(); chosen=0
        for bit in range(len(candidate)):
            trial=row.copy(); trial[bit]=1-trial[bit]; chosen=bit; candidate=trial
            if tuple(candidate.tolist()) not in lib: break
        diag.append({"assigned_index":i,"flipped_bit":chosen,"library_member":tuple(candidate.tolist()) in lib,"hamming_distance":int(np.sum(candidate!=row)),"valid_one_hot":bool(candidate.sum()==4),"source_id":e1_source.iloc[i]["id"]})
    pd.DataFrame(diag).to_csv(DATA/"e1_diagonal_signatures.csv",index=False)
    random_uniques=[]
    for _ in range(1000):
        perm=rng.permutation(B[:e1_n]); random_uniques.append(len({tuple(x.tolist()) for x in perm}))
    results["E1"]={"library_size":e1_n,"encoding":"binary one-hot concatenation; counterparts synthetic","constructed_non_members":int(sum(not x["library_member"] for x in diag)),"valid_one_hot_counterparts":int(sum(x["valid_one_hot"] for x in diag)),"mean_hamming":float(np.mean([x["hamming_distance"] for x in diag])),"library_unique_signatures":int(len(lib)),"random_baseline_unique_mean":float(np.mean(random_uniques)),"interpretation":"finite diagonal construction; not an infinite theorem or observed archive signature"}
    fig,axs=plt.subplots(1,2,figsize=(9,3.8)); axs[0].bar(["library","counterpart"],[len(lib),sum(not x["library_member"] for x in diag)],color=["#4f8993","#d95f02"]); axs[0].set_ylabel("count"); axs[0].set_title("Finite diagonal construction"); axs[1].hist([x["hamming_distance"] for x in diag],bins=range(1,6),color="#6b8cba",rwidth=.8); axs[1].set_xlabel("binary Hamming distance"); axs[1].set_ylabel("counterparts"); axs[1].set_title("Local feature change"); fig.tight_layout(); d=FIG/"alien_signature"; fig.savefig(d/"alien_signature.pdf"); fig.savefig(d/"alien_signature.svg"); fig.savefig(d/"alien_signature.png",dpi=300); plt.close(fig)

    # Revised E2: complete-case global, within-agency and format-aware nulls.
    eligible=docs[(docs.year.astype(str)!="") & (~docs.location.astype(str).isin(["","Unknown"]))].copy()
    def cell_stat(frame):
        return int(sum(int(x.agency.nunique()>1) for _,x in frame.groupby(["year","location"],dropna=True)))
    e2_obs=cell_stat(eligible); e2_out={"eligible_records":len(eligible),"observed_cross_agency_cells":e2_obs}
    strata={"global":[],"agency":["agency"],"format":["type"],"format_agency":["type","agency"]}
    fig,axs=plt.subplots(1,4,figsize=(12,3.2))
    for ax,(name,cols) in zip(axs,strata.items()):
        vals=[]
        for _ in range(N_NULL):
            z=eligible.copy()
            if cols:
                for _,ix in z.groupby(cols,dropna=False).groups.items():
                    idx=list(ix); z.loc[idx,"location"]=rng.permutation(z.loc[idx,"location"].to_numpy())
            else: z["location"]=rng.permutation(z.location.to_numpy())
            vals.append(cell_stat(z))
        vals=np.asarray(vals); unique=int(len(np.unique(vals)))
        e2_out[name]={"mean":float(vals.mean()),"ci95":[float(np.quantile(vals,.025)),float(np.quantile(vals,.975))],"effect_sd":float((e2_obs-vals.mean())/(vals.std(ddof=1) or 1)),"lower_tail":float((1+np.sum(vals<=e2_obs))/(N_NULL+1)),"upper_tail":float((1+np.sum(vals>=e2_obs))/(N_NULL+1)),"two_sided":float((1+np.sum(np.abs(vals-vals.mean())>=abs(e2_obs-vals.mean())))/(N_NULL+1)),"distinct_configurations":unique,"degenerate":unique<2}
        ax.hist(vals,bins=15,color="#8b6cba",alpha=.8); ax.axvline(e2_obs,color="#d95f02"); ax.set_title(name); ax.set_xlabel("cross-agency cells")
    fig.tight_layout(); d=FIG/"counterfactual_multiverse"; fig.savefig(d/"counterfactual_multiverse.pdf"); fig.savefig(d/"counterfactual_multiverse.svg"); fig.savefig(d/"counterfactual_multiverse.png",dpi=300); plt.close(fig); results["E2"]=e2_out

    # Revised E3: archive-derived pair features with independently generated
    # negative pairs and injected coordination strengths.
    def pair_features(a,b):
        ta=set(re.findall(r"[a-z0-9]+",str(a.title).lower())); tb=set(re.findall(r"[a-z0-9]+",str(b.title).lower()))
        return [int(bool(a.year) and bool(b.year) and a.year==b.year),int(a.location==b.location and a.location not in ("","Unknown")),float(len(ta&tb)/max(len(ta|tb),1)),int(a.agency!=b.agency),int(a.potential_event_family==b.potential_event_family)]
    rng3=np.random.default_rng(SEED+3); feature_rows=[]; strengths=[0.0,.25,.5,.75,1.0]
    for strength in strengths:
        Xneg=[]; Xpos=[]
        for _ in range(1200):
            a=docs.iloc[int(rng3.integers(len(docs)))]; b=docs.iloc[int(rng3.integers(len(docs)))]; Xneg.append(pair_features(a,b))
            a=docs.iloc[int(rng3.integers(len(docs)))]; b=docs.iloc[int(rng3.integers(len(docs)))]; f=pair_features(a,b)
            if rng3.random()<strength: f[0]=1; f[1]=1; f[2]=max(f[2],.5); f[3]=1
            Xpos.append(f)
        X=np.asarray(Xneg+Xpos); y=np.r_[np.zeros(len(Xneg)),np.ones(len(Xpos))]; order=rng3.permutation(len(y)); split=len(y)//2; tr=order[:split]; te=order[split:]
        model=make_pipeline(StandardScaler(),LogisticRegression(random_state=SEED,max_iter=1000)).fit(X[tr],y[tr]); score=model.predict_proba(X[te])[:,1]; base=(X[te,0]+X[te,1]>=1).astype(float); pred=score>=.5; tn,fp,fn,tp=confusion_matrix(y[te],pred,labels=[0,1]).ravel()
        feature_rows.append({"strength":strength,"auc":float(roc_auc_score(y[te],score)),"baseline_auc":float(roc_auc_score(y[te],base)),"sensitivity":float(tp/(tp+fn) if tp+fn else 0),"specificity":float(tn/(tn+fp) if tn+fp else 0),"false_positive_rate":float(fp/(fp+tn) if fp+tn else 0),"n_train":len(tr),"n_test":len(te)})
    pd.DataFrame(feature_rows).to_csv(RESULTS/"e3_predictions.csv",index=False); results["E3"]={"feature_source":"KALA document pair features: temporal, geographic, lexical Jaccard, source difference, inferred event-family match","strengths":feature_rows,"limitations":"positive coordination is injected into archival feature pairs; not an extraterrestrial detector"}
    fig,ax=plt.subplots(figsize=(6.5,4)); ax.plot(strengths,[x["auc"] for x in feature_rows],marker="o",label="archive-feature model"); ax.plot(strengths,[x["baseline_auc"] for x in feature_rows],marker="s",label="temporal/geographic baseline"); ax.set_xlabel("injected coordination strength"); ax.set_ylabel("ROC-AUC"); ax.set_ylim(0,1); ax.legend(); fig.tight_layout(); d=FIG/"detection_performance"; fig.savefig(d/"detection_performance.pdf"); fig.savefig(d/"detection_performance.svg"); fig.savefig(d/"detection_performance.png",dpi=300); plt.close(fig)

    # Revised E4: every integer matching window, both reference calendars, and
    # random calendars preserving the observed number of occupied dates.
    def date_index(s,days):
        m,day=map(int,str(s).split("-")[:2])
        try: return int((pd.Timestamp(year=2000 if days==366 else 2001,month=m,day=day)-pd.Timestamp("2000-01-01" if days==366 else "2001-01-01")).days)
        except Exception: return None
    def coverage(date_values,days,w):
        return int(sum(any(min(abs(x-y)%days,days-abs(x-y)%days)<=w for y in date_values) for x in range(days)))
    observed={d for d in (date_index(x,365) for x in sightings.date) if d is not None}; observed366={d for d in (date_index(x,366) for x in sightings.date) if d is not None}; windows=list(range(31))
    curves={"365":[coverage(observed,365,w) for w in windows],"366":[coverage(observed366,366,w) for w in windows]}; null_curves=[]
    for _ in range(N_NULL):
        sampled=rng.choice(365,size=len(observed),replace=False); null_curves.append([coverage(sampled,365,w) for w in windows])
    null_arr=np.asarray(null_curves); complete=int(next((w for w,v in enumerate(curves["365"]) if v==365),-1))
    results["E4"]={"windows":windows,"observed_coverage_365":curves["365"],"observed_coverage_366":curves["366"],"complete_coverage_window_365":complete,"complete_coverage_window_366":int(next((w for w,v in enumerate(curves["366"]) if v==366),-1)),"null_median_365":np.median(null_arr,axis=0).tolist(),"null_ci95_365":np.quantile(null_arr,[.025,.975],axis=0).tolist(),"null_complete_thresholds":[int(next((w for w,v in enumerate(row) if v==365),-1)) for row in null_arr],"n_distinct_occupied_dates":len(observed),"leap_day_policy":"February 29 excluded when absent; 366-day reference evaluated separately"}
    fig,ax=plt.subplots(figsize=(7,4)); ax.plot(windows,np.asarray(curves["365"])/365*100,label="observed 365-day",color="#d4a017"); ax.plot(windows,np.median(null_arr,axis=0)/365*100,label="null median",color="#4f8993"); q=np.quantile(null_arr,[.025,.975],axis=0)/365*100; ax.fill_between(windows,q[0],q[1],color="#4f8993",alpha=.2,label="null central 95%"); ax.axvline(complete,color="#d95f02",linestyle="--",label=f"complete at +/-{complete} days"); ax.set(xlabel="matching window (days)",ylabel="calendar coverage (%)",ylim=(0,105)); ax.legend(fontsize=8); fig.tight_layout(); d=FIG/"cosmic_oracle"; fig.savefig(d/"cosmic_oracle.pdf"); fig.savefig(d/"cosmic_oracle.svg"); fig.savefig(d/"cosmic_oracle.png",dpi=300); plt.close(fig)

    # Revised E5: normalized prevalence with record-level match provenance.
    motifs={"light":r"\b(light|bright|glow|orb)\b","signals":r"\b(signal|radio|message|transmission)\b","contact":r"\b(contact|encounter|communicat)\w*\b","consciousness":r"\b(conscious|mind|mental|spirit)\w*\b","observation":r"\b(observ|sight|see|watch)\w*\b","testimony":r"\b(witness|report|testif|account)\w*\b","ritual":r"\b(ritual|meditat|buddha|monk)\w*\b","technology":r"\b(aircraft|radar|instrument|technolog)\w*\b","authority":r"\b(government|military|official|agency)\w*\b"}
    title=docs.title.astype(str); group=docs.agency.eq("KHAOKALA"); masked=title.str.replace(r"\b(KHAOKALA|DOW|FBI|CIA|NASA|USG|ODNI)\b","",case=False,regex=True); matches=[]; prevalence={}
    for motif,pat in motifs.items():
        hit=masked.str.contains(pat,case=False,regex=True); k=int((hit&group).sum()); g=int((hit&~group).sum()); prevalence[motif]={"khao_kala_n":k,"khao_kala_denominator":int(group.sum()),"khao_kala_prevalence":k/max(int(group.sum()),1),"governmental_n":g,"governmental_denominator":int((~group).sum()),"governmental_prevalence":g/max(int((~group).sum()),1)}
        for i in np.flatnonzero(hit.to_numpy()): matches.append({"record_id":docs.iloc[i].id,"group":"Khao Kala" if group.iloc[i] else "governmental","motif":motif,"matched_text":title.iloc[i]})
    pd.DataFrame(matches).to_csv(RESULTS/"e5_motif_matches.csv",index=False); results["E5"]={"title_only_prevalence":prevalence,"title_location_sensitivity":"computed in legacy result; title-only percentages are primary","source_name_masking":True,"matched_format_period_subset":"not estimated when exact type/year cells are too sparse","interpretation":"descriptive prevalence of curated metadata, not cultural or religious difference"}
    fig,ax=plt.subplots(figsize=(8,4)); names=list(motifs); x=np.arange(len(names)); ax.bar(x-.2,[prevalence[m]["khao_kala_prevalence"]*100 for m in names],.4,label="Khao Kala",color="#d4a017"); ax.bar(x+.2,[prevalence[m]["governmental_prevalence"]*100 for m in names],.4,label="governmental",color="#4f8993"); ax.set_xticks(x,names,rotation=45,ha="right"); ax.set_ylabel("records containing motif (%)"); ax.legend(); fig.tight_layout(); d=FIG/"buddha_meets_radar"; fig.savefig(d/"buddha_meets_radar.pdf"); fig.savefig(d/"buddha_meets_radar.svg"); fig.savefig(d/"buddha_meets_radar.png",dpi=300); plt.close(fig)

    # Revised E6: fixed candidate universe and genuinely nested predicates.
    ed=docs[(docs.year.astype(str)!="") & (~docs.location.astype(str).isin(["","Unknown"]))].reset_index(drop=True); masks={"eligible":[],"shared_year":[],"shared_year_location":[],"cross_source":[],"distinct_event_family":[]}
    for i in range(len(ed)):
        for j in range(i+1,len(ed)):
            a,b=ed.iloc[i],ed.iloc[j]; sy=a.year==b.year; sl=a.location==b.location; cs=a.agency!=b.agency; de=a.potential_event_family!=b.potential_event_family
            masks["eligible"].append(True); masks["shared_year"].append(sy); masks["shared_year_location"].append(sy and sl); masks["cross_source"].append(sy and sl and cs); masks["distinct_event_family"].append(sy and sl and cs and de)
    labels=list(masks); counts={k:int(sum(v)) for k,v in masks.items()}; nested=all(set(np.flatnonzero(masks[b])).issubset(set(np.flatnonzero(masks[a]))) for a,b in zip(labels[:-1],labels[1:]))
    null_final=[]
    for _ in range(200):
        z=ed.copy(); z["location"]=rng.permutation(z.location.to_numpy()); n=0
        for i in range(len(z)):
            for j in range(i+1,len(z)):
                if z.iloc[i].year==z.iloc[j].year and z.iloc[i].location==z.iloc[j].location and z.iloc[i].agency!=z.iloc[j].agency and z.iloc[i].potential_event_family!=z.iloc[j].potential_event_family: n+=1
        null_final.append(n)
    null_final=np.asarray(null_final); results["E6"]={"nested_counts":counts,"nested_verified":nested,"null_final_mean":float(null_final.mean()),"null_ci95":[float(np.quantile(null_final,.025)),float(np.quantile(null_final,.975))],"observed_final":counts["distinct_event_family"],"operational_association_threshold":"observed percentile under 200 record-level location permutations; not a psychological or alien threshold","threshold_percentile":float(np.mean(null_final<=counts["distinct_event_family"]))}
    fig,axs=plt.subplots(1,2,figsize=(9,3.6)); axs[0].plot(labels,[counts[k] for k in labels],marker="o",color="#b2182b"); axs[0].set_ylabel("surviving eligible pairs"); axs[0].tick_params(axis="x",rotation=35); axs[0].set_title("Nested constraints"); axs[1].hist(null_final,bins=15,color="#4f8993"); axs[1].axvline(counts["distinct_event_family"],color="#d95f02"); axs[1].set_xlabel("final cross-source pairs"); axs[1].set_title("Operational null"); fig.tight_layout(); d=FIG/"mystery_decay"; fig.savefig(d/"mystery_decay.pdf"); fig.savefig(d/"mystery_decay.svg"); fig.savefig(d/"mystery_decay.png",dpi=300); plt.close(fig)
    fig,ax=plt.subplots(figsize=(6,3.8)); ax.hist(null_final,bins=15,color="#4f8993"); ax.axvline(counts["distinct_event_family"],color="#d95f02",label="observed"); ax.set_xlabel("final nested cross-source pairs"); ax.set_ylabel("permutations"); ax.set_title("Operational association null"); ax.legend(); fig.tight_layout(); d=FIG/"hallucination_threshold"; fig.savefig(d/"hallucination_threshold.pdf"); fig.savefig(d/"hallucination_threshold.svg"); fig.savefig(d/"hallucination_threshold.png",dpi=300); plt.close(fig)

    # Static audit of actual AI code paths; no model call is made here.
    ai_audit={"files":["api/analyze.js","api/meta-analyze.js"],"source_grounding":"document metadata is inserted into prompts; text is truncated to 40,000 characters and binary PDFs fall back to filename clues","context_completeness":"the AI catalog includes documents but not separate videos or curated sightings","association_validity":"meta-analysis asks for related records without an explicit null or event-provenance check","causal_justification":"confidence is model output except the metadata-only branch capped below 0.4; no causal-identification procedure is implemented","selection_rules":["selected document IDs or full DOCUMENTS catalog","content.substring(0,40000)","image/video frames when supplied","metadata-only assessment for undecoded records"],"actual_model_executed_in_audit":False}
    (RESULTS/"ai_system_audit.json").write_text(dumps(ai_audit),encoding="utf-8")
    (ROOT/"AI_SYSTEM_AUDIT.md").write_text("# Static KALA AI-system audit\n\nThis deterministic code-path audit executes no model call. The API grounds prompts in document metadata, truncates text at 40,000 characters, and uses filename clues for binary PDFs. The meta-analysis endpoint exposes document associations without an explicit null model or provenance check; separate videos and curated sightings are outside its document catalog. These are source-grounding facts, not observations of LLM behavior.\n",encoding="utf-8")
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
    claims=[("E1","finite binary diagonal counterparts verified as non-members",results["E1"]["constructed_non_members"],"results.json:E1"),("E2","complete-case alternative nulls evaluated",N_NULL*4,"results.json:E2"),("E3","archive-feature simulation strength conditions",len(results["E3"]["strengths"]),"results.json:E3"),("E4","minimum non-leap window for complete coverage",results["E4"]["complete_coverage_window_365"],"results.json:E4"),("E5","title-only normalized motif prevalence",len(results["E5"]["title_only_prevalence"]),"results.json:E5"),("E6","nested final distinct-event-family pairs",results["E6"]["observed_final"],"results.json:E6")]
    with (RESULTS/"claim_evidence_matrix.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["claim_id","claim","observed_value","evidence"]); w.writerows(claims)
    print(json.dumps({"documents":len(docs),"videos":len(videos),"sightings":len(sightings),"dataset_sha256":results["metadata"]["dataset_sha256"],"E1_non_members":results["E1"]["constructed_non_members"],"E2_observed":results["E2"]["observed_cross_agency_cells"],"E3_strengths":results["E3"]["strengths"],"E4_complete_window":results["E4"]["complete_coverage_window_365"],"E5_motifs":len(results["E5"]["title_only_prevalence"]),"E6_nested":results["E6"]["nested_counts"]},indent=2))

if __name__=="__main__": main()
