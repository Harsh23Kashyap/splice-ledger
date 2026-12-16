"""Project saved test cases into checksum-bound, lazily loaded browser files."""
from pathlib import Path
import json,gzip,hashlib
import numpy as np
R=Path(__file__).resolve().parents[1];S=R/'site';B=S/'blocks';B.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def write(path,v):
 b=(json.dumps(v,separators=(',',':'),allow_nan=False)+'\n').encode();path.write_bytes(b);return sha(b)
seals=json.load(open(R/'SCIENTIFIC_SEALS.json'))
for n,h in seals['files'].items():assert sha((R/n).read_bytes())==h,n
results=json.load(open(R/'analysis/results.json'));summary={'assays':{},'upstream':'97e60f29939f175905df6f8ac0dd967105931799','paper':'https://doi.org/10.1186/s13059-026-04124-9','scientific_seals_sha256':sha((R/'SCIENTIFIC_SEALS.json').read_bytes()),'scope':'Released teacher scores; fixed held-out post-processing. No new teacher inference or biological experiment.'}
for assay in ['liao','fas','mfass']:
 with gzip.open(R/'cohort'/f'{assay}.jsonl.gz','rt') as f:rows=[json.loads(s) for s in f]
 archive=np.load(R/'analysis'/f'{assay}-predictions.npz');arms=archive.files;pred={k:archive[k] for k in arms};models=json.load(open(R/'analysis'/f'{assay}-models.json'));idx=[];blocks=[];batch=[];selected=0
 for i,row in enumerate(rows):
  if row['split']!='C':continue
  item={**row,'predictions':{k:float(pred[k][i]) for k in arms},'y':row['y'],'raw':row['raw'],'mfe':row['mfe'],'features':row['features']}
  number=selected//256;idx.append([row['id'][:16],row['y']]+[float(pred[k][i]) for k in arms]);batch.append(item);selected+=1
  if len(batch)==256:
   name=f'{assay}-{number:03}.json';blocks.append({'file':'blocks/'+name,'sha256':write(B/name,batch),'n':len(batch)});batch=[]
 if batch:
  name=f'{assay}-{len(blocks):03}.json';blocks.append({'file':'blocks/'+name,'sha256':write(B/name,batch),'n':len(batch)})
 assert len({x[0] for x in idx})==len(idx)
 indexfile=f'{assay}-index.json';indexsha=write(S/indexfile,idx)
 summary['assays'][assay]={'arms':arms,'n':len(idx),'index':{'file':indexfile,'sha256':indexsha},'blocks':blocks,'models':models,'results':results[assay],'cohort':json.load(open(R/'cohort/manifest.json'))['assays'][assay]}
h=write(S/'data.json',summary);(S/'data.sha256').write_text(h+'\n');print('PROJECTED',sum(x['n'] for x in summary['assays'].values()),'test units')
