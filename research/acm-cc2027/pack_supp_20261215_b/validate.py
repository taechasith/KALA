import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
required=['analysis.py','acm_extensions.py','Makefile','PROTOCOL.md','DATA_AUDIT.md','AI_RESEARCH_LOG.md','VALIDATION_REPORT.md','data/documents.csv','data/videos.csv','data/sightings.csv','data/source_manifest.json','results/results.json','results/statistical_tests.csv','results/robustness.json','results/claim_evidence_matrix.csv','manuscript/main.tex','manuscript/references.bib','submission/KALA_ACM_CC2027_ANONYMOUS.pdf','submission/ABSTRACT_150_WORDS.txt','submission/SUBMISSION_METADATA.md','submission/AUTHOR_INFORMATION.md','submission/AI_RESEARCH_DISCLOSURE.md','submission/SUBMISSION_CHECKLIST.md']
missing=[x for x in required if not (ROOT/x).exists()]
r=json.loads((ROOT/'results/results.json').read_text(encoding='utf-8'))
checks={'missing':missing,'documents':r['metadata'].get('documents',r['metadata'].get('n_documents')),'videos':r['metadata'].get('videos',r['metadata'].get('n_videos')),'sightings':r['metadata'].get('sightings',r['metadata'].get('n_sightings')),'graph_logic':r.get('I',{}).get('edge_logic_verified'),'diagonal_nonmembers':r.get('II',{}).get('diagonal_non_members'),'calendar_formula_radius':r.get('IV',{}).get('formula_radius'),'nested':r.get('VI',{}).get('nested_verified'),'model_executed':r.get('AI_SYSTEM',{}).get('model_executed')}
figs=['methodology','hidden_axiom','recombination','multiverse','cosmic_oracle','motifs','emergence_space']
checks['figures_valid']=all(all((ROOT/'figures'/f/(f+'.'+e)).exists() for e in ('pdf','svg','png')) for f in figs)
checks['numerical_assertions']=checks['documents']==257 and checks['videos']==90 and checks['sightings']==52 and checks['graph_logic'] is True and checks['diagonal_nonmembers']==64 and checks['calendar_formula_radius']==12 and checks['nested'] is True and checks['model_executed'] is False
checks['pdf_bytes']=(ROOT/'submission/KALA_ACM_CC2027_ANONYMOUS.pdf').stat().st_size if (ROOT/'submission/KALA_ACM_CC2027_ANONYMOUS.pdf').exists() else 0
checks['validated']=not missing and checks['figures_valid'] and checks['numerical_assertions'] and checks['pdf_bytes']<15_000_000
print(json.dumps(checks,indent=2)); sys.exit(0 if checks['validated'] else 1)
