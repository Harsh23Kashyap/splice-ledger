"""Independent saved-fit arithmetic checks; never modifies first outcomes."""
from pathlib import Path
import json,gzip,hashlib
import numpy as np
from scipy.special import expit,logit
R=Path(__file__).resolve().parents[1]
reports={}
for assay in ['liao','fas','mfass']:
 with gzip.open(R/'cohort'/f'{assay}.jsonl.gz','rt') as f:rows=[json.loads(s) for s in f]
 y=np.array([x['y'] for x in rows]); raw=np.clip([x['raw'] for x in rows],.0001,.9999); split=np.array([x['split'] for x in rows]);a=split=='A';b=split=='B';c=split=='C';mfe=np.array([x['mfe'] for x in rows]);models=json.load(open(R/'analysis'/f'{assay}-models.json'));pred=np.load(R/'analysis'/f'{assay}-predictions.npz');summary=json.load(open(R/'analysis'/f'{assay}-summary.json'))
 feats=[]
 for row in rows:
  s=row['sequence'];n=len(s);nc=sum(x=='C' for x in s);ng=sum(x=='G' for x in s);cg=sum(s[i]=='C' and s[i+1]=='G' for i in range(n-1));gc=sum(s[i]=='G' and s[i+1]=='C' for i in range(n-1));st=sum(tuple(s[i:i+3]) in [('T','A','A'),('T','A','G'),('T','G','A')] for i in range(n-2));feats.append([(nc+ng)/n,gc*n/(nc*ng) if nc*ng else 0,n,cg*n/(nc*ng) if nc*ng else 0,st/n])
 feats=np.array(feats);maxerr=0.
 assert np.max(abs(pred['raw']-raw))<1e-15
 for arm in ['isotonic_A','isotonic_AB']:
  model=models[arm];replay=expit(np.interp(logit(raw),model['x'],model['y']));maxerr=max(maxerr,float(np.max(abs(replay-pred[arm]))));assert np.allclose(replay,pred[arm],rtol=0,atol=1e-12)
 base=pred['isotonic_A'];offset=float((y[b]-base[b]).mean());assert abs(offset-models['mean']['offset'])<1e-14;assert np.max(abs(np.clip(base+offset,0,1)-pred['mean']))<1e-12
 for arm in ['score','composition','sequence']+(['structure'] if assay=='liao' else []):
  columns=[base,base**2]
  if arm!='score':columns.extend(feats[:,:3].T)
  if arm in ['sequence','structure']:columns.extend(feats[:,3:5].T)
  if arm=='structure':columns += [mfe,mfe**2]
  x=np.array(columns).T;mu=x[b].mean(0);sd=x[b].std(0);sd[sd==0]=1;z=(x-mu)/sd;v=y[b]-base[b];zc=z[b]-z[b].mean(0);vc=v-v.mean();coef=np.linalg.solve(zc.T@zc+np.eye(z.shape[1]),zc.T@vc);intercept=v.mean()-z[b].mean(0)@coef
  assert np.allclose(coef,models[arm]['coef'],rtol=0,atol=1e-9),(assay,arm,'coef')
  replay=np.clip(base+z@coef+intercept,0,1);err=float(np.max(abs(replay-pred[arm])));maxerr=max(maxerr,err);assert err<1e-9,(assay,arm,err)
 for arm in pred.files:
  d=pred[arm][c]-y[c];m=summary['metrics'][arm]
  for k,value in [('mae',abs(d).mean()),('rmse',np.sqrt((d*d).mean())),('bias',d.mean())]:assert abs(value-m[k])<1e-12,(assay,arm,k)
 for name,v in summary['contrasts'].items():
  cand,ctrl=name.split('_minus_');diff=abs(pred[cand][c]-y[c])-abs(pred[ctrl][c]-y[c]);assert abs(diff.mean()-v['mean_absolute_error_difference'])<1e-12
  assert int((diff < -1e-12).sum())==v['wins'];assert int((diff>1e-12).sum())==v['losses'];assert int((abs(diff)<=1e-12).sum())==v['ties']
 reports[assay]={'units':len(rows),'test_units':int(c.sum()),'max_prediction_discrepancy':maxerr,'all_features_and_saved_predictions_checked':True,'ridge_independent_normal_equations':True,'metrics_and_paired_counts_checked':True,'bootstrap_independently_replayed':False,'isotonic_training_PAVA_independently_reimplemented':False}
complete=json.load(open(R/'analysis/COMPLETE.json'))
for name,sha in complete['files'].items():assert hashlib.sha256((R/'analysis'/name).read_bytes()).hexdigest()==sha,name
(R/'independent-check.json').write_text(json.dumps({'pass':True,'scope':'All saved predictions/feature reconstruction/Ridge normal equations/metrics/counts and first output hashes. Bootstrap and PAVA training remain separate checks.','assays':reports},indent=2)+'\n');print('INDEPENDENT SAVED CHECK PASS')
