"""Verify every browser case against original cohorts and saved predictions."""
from pathlib import Path
import json,gzip,hashlib
import numpy as np
R=Path(__file__).resolve().parents[1];S=R/'site'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
summary=json.load(open(S/'data.json'));assert sha(S/'data.json')==(S/'data.sha256').read_text().strip();counts={}
for n,h in json.load(open(R/'SCIENTIFIC_SEALS.json'))['files'].items():assert sha(R/n)==h,n
for assay,a in summary['assays'].items():
 assert sha(S/a['index']['file'])==a['index']['sha256'];index=json.load(open(S/a['index']['file']));arm_archive=np.load(R/'analysis'/f'{assay}-predictions.npz');pred={k:arm_archive[k] for k in a['arms']}
 with gzip.open(R/'cohort'/f'{assay}.jsonl.gz','rt') as f:cohort=[json.loads(s) for s in f]
 cases=[]
 for b in a['blocks']:
  path=S/b['file'];assert sha(path)==b['sha256'];block=json.load(open(path));assert len(block)==b['n'];cases+=block
 assert len(cases)==a['n']==len(index)
 j=0
 for i,row in enumerate(cohort):
  if row['split']!='C':continue
  case=cases[j];expected=[row['id'][:16],row['y']]+[float(pred[k][i]) for k in a['arms']];assert index[j]==expected,(assay,j,'index')
  for k in ['id','sequence','group','split','bucket','source_rows','genes','y','raw','mfe','features']:assert case[k]==row[k],(assay,j,k)
  for k in a['arms']:assert case['predictions'][k]==float(pred[k][i]),(assay,j,k)
  j+=1
 assert a['results']==json.load(open(R/'analysis'/f'{assay}-summary.json'));assert a['models']==json.load(open(R/'analysis'/f'{assay}-models.json'));counts[assay]=j
assert sum(counts.values())==52416
(R/'qa').mkdir(exist_ok=True)
(R/'qa/projection-check.json').write_text(json.dumps({'pass':True,'cases':counts,'total':sum(counts.values()),'all_browser_cases_index_predictions_features_source_ids_verified':True,'all_26_scientific_seals_unchanged':True},indent=2)+'\n');print('ALL52416PROJECTEDCASES VERIFIED')
