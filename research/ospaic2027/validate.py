#!/usr/bin/env python3
import csv, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
required=["README.md","VERSION","CHANGELOG.md","PROTOCOL.md","DATA_AUDIT.md","requirements.txt","Makefile","analysis.py","CODEBOOK.json","validate.py","AI_CONTRIBUTION_LOG.md","COMPLETION_TRACKER.json","RUN_REPORT.md"]
required += ["data/archive_snapshot.csv","data/videos_snapshot.csv","data/sightings_snapshot.csv","data/record_signatures.csv","data/e1_diagonal_signatures.csv","data/source_manifest.json","results/results.json","results/statistical_tests.csv","results/robustness.json","results/claim_evidence_matrix.csv","results/e3_predictions.csv","results/e5_motif_matches.csv","results/e6_null_distribution.csv","results/ai_system_audit.json","AI_SYSTEM_AUDIT.md","manuscript/main.tex","manuscript/author_outline.md","manuscript/research_scaffold.pdf","manuscript/references.bib","submission/READINESS.json","release/RELEASE_NOTES.md"]
missing=[x for x in required if not (ROOT/x).exists()]
figs=["methodology","dataset_composition","alien_signature","counterfactual_multiverse","detection_performance","cosmic_oracle","buddha_meets_radar","mystery_decay","hallucination_threshold"]
badfig=[]
for n in figs:
    for ext in ("svg","pdf","png"):
        p=ROOT/"figures"/n/(n+"."+ext)
        if not p.exists() or p.stat().st_size==0: badfig.append(str(p))
res=json.loads((ROOT/"results/results.json").read_text(encoding="utf-8")) if (ROOT/"results/results.json").exists() else {}
checks={"missing":missing,"bad_figures":badfig,"documents":res.get("metadata",{}).get("n_documents"),"videos":res.get("metadata",{}).get("n_videos"),"sightings":res.get("metadata",{}).get("n_sightings"),"seed":res.get("metadata",{}).get("seed"),"nested_e6_verified":res.get("E6",{}).get("nested_verified"),"research_artifacts_present":not missing and not badfig}
checks.update({"e1_finite_nonmembers":res.get("E1",{}).get("constructed_non_members")==res.get("E1",{}).get("library_size"),"e1_no_valid_one_hot":res.get("E1",{}).get("valid_one_hot_counterparts")==0,"e6_nested_counts":res.get("E6",{}).get("nested_counts")})
n=checks["e6_nested_counts"] or {}
checks["numerical_invariants_pass"] = all([checks["documents"]==257, checks["videos"]==90, checks["sightings"]==52, checks["e1_finite_nonmembers"], checks["e1_no_valid_one_hot"], checks["nested_e6_verified"] is True, res.get("E4",{}).get("complete_coverage_window_365")==12, res.get("E4",{}).get("complete_coverage_window_366")==12, [n.get(k) for k in ("eligible","shared_year","shared_year_location","cross_source","distinct_event_family")] == sorted([n.get(k) for k in ("eligible","shared_year","shared_year_location","cross_source","distinct_event_family")], reverse=True)])
print(json.dumps(checks,indent=2)); sys.exit(1 if missing or badfig or not checks["numerical_invariants_pass"] else 0)
