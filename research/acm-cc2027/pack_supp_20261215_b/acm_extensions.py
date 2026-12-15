"""ACM C&C extensions using frozen KALA snapshots."""
from pathlib import Path
import itertools, json, math
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import pairwise_distances
ROOT=Path(__file__).resolve().parent; DATA=ROOT/"data"; RES=ROOT/"results"; FIG=ROOT/"figures"
SEED=20261215; B=1000; rng=np.random.default_rng(SEED)
docs=pd.read_csv(DATA/"documents.csv",keep_default_na=False); sight=pd.read_csv(DATA/"sightings.csv",keep_default_na=False)
docs["year_num"]=pd.to_numeric(docs["year"],errors="coerce"); docs["loc"]=docs["location"].astype(str).str.strip().str.casefold(); docs["known_loc"]=~docs["loc"].isin(["","unknown","space"]); docs["text"]=docs["title"].astype(str)
docs[["id","title","year","location","potential_event_family"]].assign(grouping_rationale="conservative existing title/date/location proxy; not validated event identity").to_csv(DATA/"event_family_candidates.csv",index=False)
out=json.loads((RES/"results.json").read_text(encoding="utf-8"))
def savefig(name,draw):
 d=FIG/name; d.mkdir(parents=True,exist_ok=True); f,ax=plt.subplots(figsize=(8,4.8)); draw(ax); f.tight_layout()
 for ext,kw in [("pdf",{}),("svg",{}),("png",{"dpi":300})]: f.savefig(d/(name+"."+ext),**kw)
 plt.close(f)
def edge_stats(es,n):
 adj=[set() for _ in range(n)]
 for i,j in es: adj[i].add(j); adj[j].add(i)
 seen=set(); comps=[]
 for i in range(n):
  if i in seen: continue
  q=[i]; seen.add(i); c=[]
  while q:
   x=q.pop(); c.append(x)
   for y in adj[x]:
    if y not in seen: seen.add(y); q.append(y)
  comps.append(c)
 deg=[len(x) for x in adj]
 return {"edges":len(es),"density":len(es)/(n*(n-1)/2),"components":len(comps),"largest_component_proportion":max(map(len,comps))/n,"degree_mean":float(np.mean(deg)),"degree_max":max(deg)}
# I: reproduce exact JS rule and alternatives.
pairs=list(itertools.combinations(range(len(docs)),2)); original=set(); weights={}
for i,j in pairs:
 a,b=docs.iloc[i],docs.iloc[j]; w=0
 if a.location==b.location and a.location!="Unknown": w+=3
 if a.agency==b.agency: w+=1
 if a.era==b.era and a.era: w+=1
 if a.type==b.type: w+=.5
 weights[i,j]=w
 if w>=3: original.add((i,j))
same={(i,j) for i,j in pairs if docs.iloc[i]["location"]==docs.iloc[j]["location"] and docs.iloc[i]["location"]!="Unknown"}; assert original==same
configs={}
for label,threshold,fn in [("original",3,lambda a,b:(a.location==b.location and a.location!="Unknown")*3+(a.agency==b.agency)+(a.era==b.era and bool(a.era))+(a.type==b.type)*.5),("equal_weights",2,lambda a,b:(a.location==b.location and a.location!="Unknown")+(a.agency==b.agency)+(a.era==b.era and bool(a.era))+(a.type==b.type))]:
 es={(i,j) for i,j in pairs if fn(docs.iloc[i],docs.iloc[j])>=threshold}; configs[label]=edge_stats(es,len(docs))|{"edge_jaccard":len(es&original)/max(1,len(es|original)),"new_edges":len(es-original)}
for t in [1,2,2.5,3,3.5]:
 es={(i,j) for i,j in pairs if weights[i,j]>=t}; configs["original_threshold_"+str(t)]=edge_stats(es,len(docs))|{"edge_jaccard":len(es&original)/max(1,len(es|original)),"new_edges":len(es-original)}
out["I"]={"rule":"location +3, agency +1, era +1, type +0.5, threshold >=3","edge_logic_verified":True,"original":edge_stats(original,len(docs)),"same_known_location_edges":len(same),"configurations":configs}
savefig("hidden_axiom",lambda ax:(ax.bar(list(configs),[x["edges"] for x in configs.values()],color="#4f8993"),ax.tick_params(axis="x",rotation=70),ax.set_ylabel("edges")))
# II: finite diagonal and valid recombination.
cols=["agency","type","year_num","loc"]; cat=docs[cols].astype(str); X=pd.get_dummies(cat).to_numpy(); m=min(X.shape[1],64); library=X[:m]
for i in range(m):
 v=library[i].copy(); v[i%X.shape[1]]^=1; assert not any(np.array_equal(v,z) for z in library)
vals=[sorted(cat[c].unique()) for c in cols]; observed={tuple(x) for x in cat.to_numpy()}; pairset={tuple([x[a],x[b]]) for x in cat.to_numpy() for a,b in itertools.combinations(range(4),2)}
novel=novel_pair=0; sample=[]
for tup in itertools.islice(itertools.product(*vals),200000):
 exists=tup in observed; familiar=all((tup[a],tup[b]) in pairset for a,b in itertools.combinations(range(4),2))
 if not exists: novel+=1; novel_pair+=int(familiar)
 sample.append({"signature":"|".join(tup),"exists":exists,"all_feature_pairs_familiar":familiar})
pd.DataFrame(sample).to_csv(DATA/"recombination_samples.csv",index=False)
out["II"]={"binary_dimension":int(X.shape[1]),"diagonal_library_size":m,"diagonal_non_members":m,"valid_one_hot_warning":True,"categorical_product_size":int(np.prod([len(x) for x in vals])),"evaluated_recombinations":len(sample),"globally_novel_count":novel,"globally_novel_familiar_pair_count":novel_pair}
savefig("recombination",lambda ax:(ax.bar(["novel","novel + familiar pairs"],[novel,novel_pair],color=["#d95f02","#4f8993"]),ax.set_ylabel("synthetic tuples")))
# III: complete-case four nulls.
elig=docs[docs.year_num.notna()&docs.known_loc].copy()
def T(x):
 g=x.groupby(["year_num","loc"]).agency.nunique(); return int((g>1).sum()),int(sum(n*(n-1)//2 for n in g))
obs=T(elig); nulls={}
for kind in ["N1_global","N2_agency","N3_agency_type","N4_family"]:
 vals=[]
 for b in range(B):
  z=elig.copy(); rr=np.random.default_rng(SEED+3000+b)
  if kind=="N1_global": z["loc"]=rr.permutation(z["loc"].to_numpy())
  elif kind=="N2_agency": z["loc"]=z.groupby("agency",group_keys=False).apply(lambda q:q.assign(loc=rr.permutation(q["loc"].to_numpy()))).sort_index()["loc"]
  elif kind=="N3_agency_type": z["loc"]=z.groupby(["agency","type"],group_keys=False).apply(lambda q:q.assign(loc=rr.permutation(q["loc"].to_numpy()))).sort_index()["loc"]
  else: z=z.drop_duplicates("potential_event_family")
  vals.append(T(z))
 a=np.array(vals); nulls[kind]={"mean":float(a[:,0].mean()),"median":float(np.median(a[:,0])),"ci95":[float(np.quantile(a[:,0],.025)),float(np.quantile(a[:,0],.975))],"difference":float(obs[0]-a[:,0].mean()),"lower_tail":float((1+(a[:,0]<=obs[0]).sum())/(B+1)),"upper_tail":float((1+(a[:,0]>=obs[0]).sum())/(B+1)),"distinct_configurations":int(len(set(map(tuple,a))))}
out["III"]={"eligible_records":len(elig),"observed_cells":obs[0],"observed_cross_agency_pairs":obs[1],"nulls":nulls,"null_properties":{"N1_global":"global known-location labels","N2_agency":"within agency","N3_agency_type":"within agency and type","N4_family":"one representative per inferred family"},"exploratory":True}
savefig("multiverse",lambda ax:(ax.boxplot([[nulls[k]["mean"]] for k in nulls],labels=list(nulls)),ax.axhline(obs[0],color="#d95f02"),ax.set_ylabel("null mean cells")))
# IV: exhaustive calendar and maximum-gap formula.
def day(s,D):
 m,d=map(int,str(s).split("-")); starts=[31,29 if D==366 else 28,31,30,31,30,31,31,30,31,30,31]; return sum(starts[:m-1])+d-1
def cov(occ,D,w): return sum(any(min(abs(x-y),D-abs(x-y))<=w for y in occ) for x in range(D))
occ=sorted({day(x,365) for x in sight.date}); gaps=[(occ[(i+1)%len(occ)]-occ[i])%365 for i in range(len(occ))]; formula=max(gaps)//2
observed={str(w):cov(occ,365,w) for w in range(31)}; assert min(int(w) for w,v in observed.items() if v==365)==formula
out["IV"]={"occupied_dates":len(occ),"observed_coverage_365":observed,"maximum_circular_gap":max(gaps),"formula_radius":formula,"complete_radius_365":formula,"analytical_expected_with_replacement":"1-(1-min(2w+1,D)/D)^n"}
savefig("cosmic_oracle",lambda ax:(ax.plot(range(31),[observed[str(w)]/365*100 for w in range(31)],color="#d4a017"),ax.axvline(formula,color="#d95f02",ls="--"),ax.set(xlabel="radius (days)",ylabel="coverage (%)")))
# V: normalized title-only motifs.
motifs={"light":r"\b(light|luminous|glow|bright|orb|sphere)","signal":r"\b(signal|transmission|frequency|radio|radar)","contact":r"\b(contact|encounter|communication)","observation":r"\b(observe|observation|sighting|watching)","testimony":r"\b(witness|statement|testimony|interview)","ritual":r"\b(ritual|ceremony|meditation|prayer|buddhist|monk)","technology":r"\b(aircraft|sensor|instrument|camera|spacecraft)","authority":r"\b(government|military|official|scientist|expert)","public_mediation":r"\b(television|newspaper|exhibition|broadcast|conference)"}
coding={}
for k,p in motifs.items():
 coding[k]={}
 for label,mask in [("khao_kala",docs.agency=="KHAOKALA"),("governmental",docs.agency!="KHAOKALA")]:
  hits=docs.loc[mask,"text"].str.lower().str.contains(p,regex=True); coding[k][label]={"count":int(hits.sum()),"denominator":int(mask.sum()),"prevalence":float(hits.mean())}
out["V"]={"representation":"title-only primary","motifs":coding,"denominators":{"khao_kala":58,"governmental":199}}
savefig("motifs",lambda ax:(ax.bar(np.arange(len(motifs))-.2,[coding[k]["khao_kala"]["prevalence"]*100 for k in motifs],.4,label="Khao Kala"),ax.bar(np.arange(len(motifs))+.2,[coding[k]["governmental"]["prevalence"]*100 for k in motifs],.4,label="governmental"),ax.set_xticks(range(len(motifs)),motifs,rotation=60,ha="right"),ax.set_ylabel("records (%)"),ax.legend()))
# VI: four soft predicates and nested violation budgets.
e=docs[docs.year_num.notna()&docs.known_loc&(docs.text.str.strip()!="")&(docs.agency.str.strip()!="")].copy(); M=TfidfVectorizer(stop_words="english",ngram_range=(1,2),min_df=1).fit_transform(e.text); sim=1-pairwise_distances(M,metric="cosine"); rows=[]
for i,j in itertools.combinations(range(len(e)),2):
 a,b=e.iloc[i],e.iloc[j]; violated=sum([a.year_num!=b.year_num,a.loc!=b.loc,sim[i,j]<.25,a.agency==b.agency]); rows.append((i,j,violated))
budgets={}; sets={}
for k in range(5):
 q={(i,j) for i,j,v in rows if v<=k}; sets[k]=q; cross=[x for x in q if e.iloc[x[0]].agency!=e.iloc[x[1]].agency]; sp=[tuple(sorted((e.iloc[i].agency,e.iloc[j].agency))) for i,j in q]; counts=pd.Series(sp).value_counts(normalize=True) if sp else pd.Series(dtype=float)
 budgets[str(k)]={"pairs":len(q),"fraction":len(q)/max(len(rows),1),"cross_source_pairs":len(cross),"cross_source_proportion":len(cross)/max(len(q),1),"distinct_record_ids":len(set(sum(([i,j] for i,j in q),[]))),"source_pair_entropy":float(sum(-p*math.log2(p) for p in counts)) if len(counts) else 0}
for k in range(4): assert sets[k]<=sets[k+1]
out["VI"]={"eligible_pairs":len(rows),"predicates":["same known year","same normalized known terrestrial location","title TF-IDF cosine >= .25","different source organization"],"semantic_sensitivity":[.10,.50],"budgets":budgets,"nested_verified":True,"novelty_is_not_truth":True}
savefig("emergence_space",lambda ax:(ax.plot(range(5),[budgets[str(k)]["pairs"] for k in range(5)],marker="o"),ax.set(xlabel="violated predicates k",ylabel="available pairs")))
# Static AI selection audit, no model call.
ids=list(docs.id); ai={"api_analyze_context_limit":40,"api_meta_analyze_context_limit":50,"model_executed":False}
for label,order in [("repository",ids),("reverse",list(reversed(ids))),("seeded",list(np.random.default_rng(SEED).permutation(ids))),("source_stratified",list(docs.sort_values(["agency","id"]).id))]:
 selected=order[:50]; ai[label]={"ids":selected,"omitted":len(ids)-len(selected),"agency_counts":docs[docs.id.isin(selected)].agency.value_counts().to_dict()}
out["AI_SYSTEM"]=ai
(RES/"results.json").write_text(json.dumps(out,indent=2,sort_keys=True),encoding="utf-8")
(RES/"claim_evidence_matrix.csv").write_text("claim,evidence\nHidden axiom,results.json:I\nFinite diagonalization,results.json:II\nCalendar maximum-gap verification,results.json:IV\nNested constraint relaxation,results.json:VI\nAI context selection,results.json:AI_SYSTEM\n",encoding="utf-8")
print(json.dumps({"I_edges":len(original),"II_novel":novel,"III_observed_cells":obs[0],"IV_formula_radius":formula,"VI_eligible_pairs":len(rows),"nested":True},indent=2))

