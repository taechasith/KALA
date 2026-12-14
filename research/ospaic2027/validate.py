#!/usr/bin/env python3
import csv, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
required=["README.md","VERSION","CHANGELOG.md","PROTOCOL.md","DATA_AUDIT.md","requirements.txt","Makefile","analysis.py","CODEBOOK.json","validate.py","AI_CONTRIBUTION_LOG.md","COMPLETION_TRACKER.json","RUN_REPORT.md"]
required += ["data/archive_snapshot.csv","data/sightings_snapshot.csv","data/record_signatures.csv","data/source_manifest.json","results/results.json","results/statistical_tests.csv","results/robustness.json","results/claim_evidence_matrix.csv","formal/PROOF_STATUS.md","manuscript/main.tex","manuscript/author_outline.md","manuscript/research_scaffold.pdf","manuscript/references.bib","submission/READINESS.json","release/RELEASE_NOTES.md"]
missing=[x for x in required if not (ROOT/x).exists()]
figs=["methodology","dataset_composition","alien_signature","counterfactual_multiverse","detection_performance","cosmic_oracle","buddha_meets_radar","mystery_decay","hallucination_threshold"]
badfig=[]
for n in figs:
    for ext in ("svg","pdf","png"):
        p=ROOT/"figures"/n/(n+"."+ext)
        if not p.exists() or p.stat().st_size==0: badfig.append(str(p))
res=json.loads((ROOT/"results/results.json").read_text(encoding="utf-8")) if (ROOT/"results/results.json").exists() else {}
checks={"missing":missing,"bad_figures":badfig,"documents":res.get("metadata",{}).get("n_documents"),"sightings":res.get("metadata",{}).get("n_sightings"),"seed":res.get("metadata",{}).get("seed"),"research_artifacts_present":not missing and not badfig}
print(json.dumps(checks,indent=2)); sys.exit(1 if missing or badfig else 0)
