"""Read-only input preparation and fixed held-out post-processing experiment."""
from pathlib import Path
import csv, gzip, hashlib, json, sys, platform
from collections import defaultdict, Counter
import numpy as np
import pandas as pd
from scipy.special import logit, expit
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import Ridge

ROOT=Path(__file__).resolve().parents[1]
ASSAYS={'liao':'Liao_2023','fas':'Baeza_Centurion_2025','mfass':'Chong_2019'}
def digest(b):return hashlib.sha256(b).hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def features(s):
 n=len(s);c=s.count('C');g=s.count('G')
 ratio=lambda di:s.count(di)*n/(c*g) if c*g else 0.
 stop=sum(s[i:i+3] in {'TAA','TAG','TGA'} for i in range(n-2))
 return [(c+g)/n,ratio('GC'),n,ratio('CG'),stop/n,stop]
def prepare():
 out=ROOT/'cohort';out.mkdir(exist_ok=False)
 receipt=json.loads((ROOT/'sources/data-acquisition.json').read_text()); hashes={x['path']:x['sha256'] for x in receipt['files']};summary={}
 for assay,prefix in ASSAYS.items():
  path=ROOT/'sources/upstream/data'/f'{prefix}_SplicingPredictions.csv.gz';assert digest(path.read_bytes())==hashes[path.name]
  units={}; excluded=Counter();rows=0
  with gzip.open(path,'rt') as f:
   for ix,row in enumerate(csv.DictReader(f)):
    rows+=1
    if assay=='mfass' and not(row['label']=='exon' or row['category']=='natural'):excluded['author_filter']+=1;continue
    s=row['sequence'] if assay=='fas' else row['exon'];s=s.upper()
    if not s or set(s)-set('ACGT'):excluded['sequence']+=1;continue
    try:y=float(row['psi'])/100 if assay=='fas' else float(row['v2_index'] if assay=='mfass' else row['PSI']);raw=float(row['spliceai_avg']);mfe=float(row['predicted_MFE']) if assay=='liao' else 0.
    except (ValueError,KeyError):excluded['missing_number']+=1;continue
    if not np.isfinite(y) or not 0<=y<=1:excluded['invalid_measurement']+=1;continue
    if not np.isfinite(raw):excluded['invalid_score']+=1;continue
    if not np.isfinite(mfe):excluded['invalid_mfe']+=1;continue
    unit=units.setdefault(s,{'rows':[],'y':[],'raw':[],'mfe':[],'genes':set()});unit['rows'].append(ix);unit['y'].append(y);unit['raw'].append(raw);unit['mfe'].append(mfe)
    if assay=='mfass' and row['ensembl_id']:unit['genes'].add(row['ensembl_id'])
  seqs=sorted(units,key=lambda s:digest(s.encode()));ids=[digest(s.encode()) for s in seqs];parent=list(range(len(seqs)))
  def find(i):
   while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
   return i
  gene_owner={}
  for i,s in enumerate(seqs):
   for gene in sorted(units[s]['genes']):
    if gene in gene_owner:parent[find(i)]=find(gene_owner[gene])
    else:gene_owner[gene]=i
  components=defaultdict(list)
  for i in range(len(seqs)):components[find(i)].append(ids[i])
  tags={k:'|'.join(sorted(v)) for k,v in components.items()};counts=Counter()
  target=out/f'{assay}.jsonl.gz'
  with target.open('wb') as stream,gzip.GzipFile(filename='',mode='wb',fileobj=stream,mtime=0) as f:
   for i,s in enumerate(seqs):
    u=units[s];tag=tags[find(i)];b=hashlib.sha256(('splicing-heldout-v1|'+assay+'|'+tag).encode()).digest();bucket=int.from_bytes(b[:8],'big')%10;split='A' if bucket<6 else 'B' if bucket<8 else 'C';counts[split]+=1
    row={'id':ids[i],'sequence':s,'group':digest(tag.encode()),'split':split,'bucket':bucket,'source_rows':u['rows'],'genes':sorted(u['genes']),'y':float(np.mean(u['y'])),'raw':float(np.mean(u['raw'])),'mfe':float(np.mean(u['mfe'])),'features':features(s)}
    f.write((json.dumps(row,sort_keys=True,allow_nan=False)+'\n').encode())
  assert all(counts[x]>=50 for x in 'ABC'),counts
  summary[assay]={'input_rows':rows,'exclusions':dict(excluded),'units':len(seqs),'groups':len(components),'split':dict(counts),'cohort_sha256':digest(target.read_bytes())}
 save(out/'manifest.json',{'upstream_commit':receipt['upstream_commit'],'assays':summary,'scope':'Frozen cohort/split; no fitted outcomes.'});print(json.dumps(summary,indent=2))
def load(assay):
 with gzip.open(ROOT/'cohort'/f'{assay}.jsonl.gz','rt') as f:return [json.loads(s) for s in f]
def xmatrix(base,feat,mfe,arm):
 cols=[base,base*base]
 if arm in ['composition','sequence','structure']:cols += [feat[:,0],feat[:,1],feat[:,2]]
 if arm in ['sequence','structure']:cols += [feat[:,3],feat[:,4]]
 if arm=='structure':cols += [mfe,mfe*mfe]
 return np.column_stack(cols)
def isotonic(raw,y,fit):
 model=IsotonicRegression(out_of_bounds='clip').fit(logit(np.clip(raw[fit],1e-4,1-1e-4)),logit(np.clip(y[fit],.001,.999)))
 return expit(model.predict(logit(np.clip(raw,1e-4,1-1e-4)))),{'x':model.X_thresholds_.tolist(),'y':model.y_thresholds_.tolist()}
def metrics(y,p):
 return {'mae':float(np.mean(abs(p-y))),'rmse':float(np.sqrt(np.mean((p-y)**2))),'bias':float(np.mean(p-y)),'pearson':float(np.corrcoef(p,y)[0,1]) if np.std(y)>0 and np.std(p)>0 else None}
def bootstrap(d,seed):
 rng=np.random.default_rng(seed);vals=[]
 for start in range(0,2000,16):
  sample=rng.integers(0,len(d),size=(min(16,2000-start),len(d)));vals.extend(np.mean(d[sample],axis=1).tolist())
 return [float(v) for v in np.quantile(vals,[.025,.975])]
def run():
 out=ROOT/'analysis';out.mkdir(exist_ok=False);manifest=json.loads((ROOT/'cohort/manifest.json').read_text());result={}
 for assay in ASSAYS:
  path=ROOT/'cohort'/f'{assay}.jsonl.gz';assert digest(path.read_bytes())==manifest['assays'][assay]['cohort_sha256'];rows=load(assay);y=np.array([r['y'] for r in rows]);raw=np.array([r['raw'] for r in rows]);mfe=np.array([r['mfe'] for r in rows]);feat=np.array([r['features'] for r in rows]);split=np.array([r['split'] for r in rows]);a=split=='A';b=split=='B';c=split=='C';models={};pred={'raw':np.clip(raw,1e-4,1-1e-4)}
  base,models['isotonic_A']=isotonic(raw,y,a);pred['isotonic_A']=base;pred['isotonic_AB'],models['isotonic_AB']=isotonic(raw,y,a|b)
  offset=float(np.mean(y[b]-base[b]));pred['mean']=np.clip(base+offset,0,1);models['mean']={'offset':offset}
  for arm in ['score','composition','sequence']+(['structure'] if assay=='liao' else []):
   x=xmatrix(base,feat,mfe,arm);mean=x[b].mean(0);scale=x[b].std(0);scale[scale==0]=1;z=(x-mean)/scale
   model=Ridge(alpha=1.,fit_intercept=True,solver='cholesky').fit(z[b],y[b]-base[b]);pred[arm]=np.clip(base+model.predict(z),0,1);models[arm]={'mean':mean.tolist(),'scale':scale.tolist(),'coef':model.coef_.tolist(),'intercept':float(model.intercept_)}
  np.savez_compressed(out/f'{assay}-predictions.npz',**pred);save(out/f'{assay}-models.json',models)
  report={'n_test':int(c.sum()),'metrics':{arm:metrics(y[c],p[c]) for arm,p in pred.items()},'contrasts':{},'slices':{}}
  contrasts=[('structure','score'),('sequence','composition'),('structure','sequence'),('structure','isotonic_AB')] if assay=='liao' else [('sequence','score'),('sequence','isotonic_AB')]
  groups=np.array([r['group'] for r in rows])[c]
  for cand,ctrl in contrasts:
   d=abs(pred[cand][c]-y[c])-abs(pred[ctrl][c]-y[c]);v={'mean_absolute_error_difference':float(d.mean()),'descriptive_bootstrap_95':bootstrap(d,20261217),'wins':int((d < -1e-12).sum()),'ties':int((abs(d)<=1e-12).sum()),'losses':int((d>1e-12).sum())}
   if assay=='mfass':
    gd=pd.DataFrame({'group':groups,'d':d}).groupby('group',sort=True).d.mean().to_numpy();v['group_equal_difference']=float(gd.mean());v['group_cluster_bootstrap_95']=bootstrap(gd,20261218)
   report['contrasts'][cand+'_minus_'+ctrl]=v
  if assay=='mfass':
   report['group_equal_mae']={arm:float(pd.DataFrame({'group':groups,'loss':abs(p[c]-y[c])}).groupby('group',sort=True).loss.mean().mean()) for arm,p in pred.items()}
  slice_masks={'cpg_low':feat[:,3]<.5,'cpg_midlow':(feat[:,3]>=.5)&(feat[:,3]<1),'cpg_midhigh':(feat[:,3]>=1)&(feat[:,3]<1.5),'cpg_high':feat[:,3]>=1.5,'stop0':feat[:,5]==0,'stop1to2':(feat[:,5]>=1)&(feat[:,5]<=2),'stop3plus':feat[:,5]>=3}
  if assay=='liao':slice_masks.update({'mfe_below25':mfe < -25,'mfe_25to15':(mfe>=-25)&(mfe < -15),'mfe_above15':mfe>=-15})
  for name,mask in slice_masks.items():
   mask=mask&c;report['slices'][name]={'n':int(mask.sum()),'metrics':{arm:metrics(y[mask],p[mask]) for arm,p in pred.items()} if mask.any() else None}
  result[assay]=report;save(out/f'{assay}-summary.json',report);print('SAVED',assay,flush=True)
 save(out/'results.json',result);save(out/'environment.json',{'python':sys.version,'platform':platform.platform(),'numpy':np.__version__});save(out/'COMPLETE.json',{'assays':list(ASSAYS),'scope':'All fixed fits and held-out endpoints saved. Not independently validated yet.','files':{p.name:digest(p.read_bytes()) for p in out.iterdir() if p.is_file()}});print('TERMINAL COMPLETE',flush=True)
if __name__=='__main__':
 if sys.argv[1]=='prepare':prepare()
 elif sys.argv[1]=='run':run()
 else:raise ValueError(sys.argv[1])
