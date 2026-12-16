from pathlib import Path
import hashlib,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import features,load,ROOT
cases={'CGCGTAA':[4/7,7/4,7,3.5,1/7,1],'AAAA':[0,0,4,0,0,0],'TAATAGTGA':[2/9,0,9,0,3/9,3]}
for seq,expected in cases.items():assert np.allclose(features(seq),expected,atol=1e-15,rtol=0),(seq,features(seq),expected)
report={}
for assay in ['liao','fas','mfass']:
 rows=load(assay);seen={};ids=set();sources=set()
 for row in rows:
  assert row['id']==hashlib.sha256(row['sequence'].encode()).hexdigest();assert row['id'] not in ids;ids.add(row['id'])
  assert np.allclose(row['features'],features(row['sequence']),atol=0,rtol=0)
  if row['group'] in seen:assert seen[row['group']]==row['split']
  seen[row['group']]=row['split']
  assert not sources.intersection(row['source_rows']);sources.update(row['source_rows'])
 genes={}
 for row in rows:
  for gene in row['genes']:
   if gene in genes:assert genes[gene]==row['split']
   genes[gene]=row['split']
 report[assay]={'units':len(rows),'groups':len(seen),'genes':len(genes),'groups_disjoint':True,'sequences_unique':True,'source_rows_unique':True,'all_feature_checks':True}
(ROOT/'cohort/preflight.json').write_text(json.dumps({'pass':True,'feature_fixtures':len(cases),'assays':report},indent=2)+'\n');print('PREFLIGHT PASS')
