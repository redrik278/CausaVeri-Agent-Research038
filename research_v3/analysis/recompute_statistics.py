import zipfile,json,numpy as np,pandas as pd
from pathlib import Path
root=Path(__file__).resolve().parent.parent; out=root/'audit_rerun';z=zipfile.ZipFile(root/'V3_FULL_RESULTS.zip');report=json.loads((out/'verification.json').read_text())
for track in ['native','external']:
 e=pd.read_csv(z.open('results/'+track+'/episodes.csv')); s=json.loads(z.read('results/'+track+'/summary.json'));e['cost']=e.steps+220*(1-e.success) if track=='native' else 1-e.success;ref='context' if track=='native' else 'joint_conf'; pvals={};ci_errors=[];p_errors=[]
 for co,v in s['conditions'].items():
  a=e[e.condition==co]; w=a.pivot(index=['family','seed'],columns='arm',values='cost'); groups=w.index.get_level_values('family').to_numpy();
  # File rows are in frozen plan order; family order in the original plan differs from alphabetical external names.
  ordered=a[a.arm==ref][['family','seed']]; w=w.loc[list(ordered.itertuples(index=False,name=None))];groups=w.index.get_level_values('family').to_numpy();
  for arm,r in v['comparisons'].items():
   d=(w[ref]-w[arm]).to_numpy();n=len(d);rng=np.random.default_rng(20261130);boot=np.zeros(10000)
   for g in np.unique(groups):
    ix=np.flatnonzero(groups==g);boot+=d[rng.choice(ix,size=(10000,len(ix)),replace=True)].sum(axis=1)/n
   perm=(rng.choice([-1,1],size=(20000,n))*d).mean(1);p=(1+int(np.sum(np.abs(perm)>=abs(d.mean())-1e-12)))/20001;pvals[co+':'+arm]=p
   if not np.allclose(np.quantile(boot,[.025,.975]),r['ci95_percentile'],atol=1e-10):ci_errors.append(co+':'+arm)
   if abs(p-r['p_two_sided'])>1e-12:p_errors.append(co+':'+arm)
 def holm(p):
  prev=0;adj={};n=len(p)
  for i,(k,v) in enumerate(sorted(p.items(),key=lambda x:x[1])):
   prev=max(prev,min(1,(n-i)*v));adj[k]=prev
  return adj
 adj=holm(pvals);primary=holm({k:pvals[k] for k in s['primary_comparators']}); holm_errors=[]
 for k,v in adj.items():
  co,a=k.split(':');r=s['conditions'][co]['comparisons'][a]
  if abs(v-r['holm_stage'])>1e-12 or (k in primary and abs(primary[k]-r['holm_primary'])>1e-12):holm_errors.append(k)
 print(track,'CI mismatches',ci_errors,'p mismatches',p_errors,'Holm mismatches',holm_errors)
 report['tracks'][track]['resampling_recalculation']={'ci_mismatches':ci_errors,'raw_p_mismatches':p_errors,'holm_mismatches':holm_errors}
(out/'verification.json').write_text(json.dumps(report,indent=2))
