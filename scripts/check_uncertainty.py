"""Separate PAVA implementation and scalar-replicate bootstrap replay."""
from pathlib import Path
import json,gzip
import numpy as np
from scipy.special import expit,logit
R=Path(__file__).resolve().parents[1]
def pava(x,y):
 order=np.argsort(x,kind='stable');sx=x[order];sy=y[order];u,first,count=np.unique(sx,return_index=True,return_counts=True);sums=np.add.reduceat(sy,first);blocks=[]
 for i,(total,w) in enumerate(zip(sums,count)):
  blocks.append([float(total),int(w),i,i+1])
  while len(blocks)>1 and blocks[-2][0]/blocks[-2][1]>blocks[-1][0]/blocks[-1][1]:
   b=blocks.pop();a=blocks.pop();blocks.append([a[0]+b[0],a[1]+b[1],a[2],b[3]])
 yy=np.empty(len(u))
 for total,w,start,end in blocks:yy[start:end]=total/w
 return u,yy
out={}
for assay in ['liao','fas','mfass']:
 with gzip.open(R/'cohort'/f'{assay}.jsonl.gz','rt') as f:rows=[json.loads(s) for s in f]
 raw=np.clip([r['raw'] for r in rows],1e-4,1-1e-4);x=logit(raw);y=np.array([r['y'] for r in rows]);splits=np.array([r['split'] for r in rows]);test=splits=='C';pred=np.load(R/'analysis'/f'{assay}-predictions.npz');summary=json.load(open(R/'analysis'/f'{assay}-summary.json'));report={}
 for arm,mask in [('isotonic_A',splits=='A'),('isotonic_AB',splits!='C')]:
  xx,yy=pava(x[mask],logit(np.clip(y[mask],.001,.999)));p=expit(np.interp(x,xx,yy));err=float(np.max(abs(p-pred[arm])));assert err<1e-10,(assay,arm,err);report[arm+'_pava_max_difference']=err
 for name,v in summary['contrasts'].items():
  a,b=name.split('_minus_');d=abs(pred[a][test]-y[test])-abs(pred[b][test]-y[test]);rng=np.random.default_rng(20261217);reps=np.array([d[rng.integers(len(d),size=len(d))].mean() for _ in range(2000)]);ci=np.quantile(reps,[.025,.975]);assert np.max(abs(ci-v['descriptive_bootstrap_95']))<1e-12,(assay,name)
  if assay=='mfass':
   groups={}
   for g,z in zip([r['group'] for r in rows if r['split']=='C'],d):groups.setdefault(g,[]).append(z)
   gd=np.array([np.mean(groups[g]) for g in sorted(groups)]);rng=np.random.default_rng(20261218);reps=np.array([np.mean(gd[rng.integers(len(gd),size=len(gd))]) for _ in range(2000)]);ci=np.quantile(reps,[.025,.975]);assert np.max(abs(ci-v['group_cluster_bootstrap_95']))<1e-12;assert abs(gd.mean()-v['group_equal_difference'])<1e-12
 report['all_registered_bootstrap_intervals_replayed']=True;out[assay]=report;print('CHECKED',assay,flush=True)
(R/'uncertainty-check.json').write_text(json.dumps({'pass':True,'scope':'Independent weighted PAVA fits and one-replicate-at-a-time seeded paired bootstrap; fixed data/fit uncertainty only.','assays':out},indent=2)+'\n');print('INDEPENDENT PAVA/BOOTSTRAP PASS')
