import zipfile, json, hashlib, collections, io, math
from pathlib import Path
import pandas as pd, numpy as np
from scipy.stats import binomtest
root=Path(__file__).resolve().parent.parent; path=root/'V3_FULL_RESULTS.zip'; z=zipfile.ZipFile(path); launch=zipfile.ZipFile(root/'V3_ONE_RUN_CAMPAIGN.zip'); status=json.loads(z.read('results/status.json')); sha=lambda b: hashlib.sha256(b).hexdigest(); report={'archive_sha256':sha(path.read_bytes()),'signature':{},'tracks':{}}
for f,h in status['signature'].items():
 n='protocol_and_code/'+f; ln=next((a for a in launch.namelist() if a.endswith('/'+f)),None); report['signature'][f]={'launch_matches':bool(ln and sha(launch.read(ln))==h),'export_matches':sha(z.read(n))==h if n in z.namelist() else None}
print('signature',report['signature'],flush=True)
print('prior strengthening',sha(launch.read(next(n for n in launch.namelist() if n.endswith('/inputs/prior_strengthening.zip'))))==status['prior']['strengthening_sha256'],flush=True)
output=root/'audit_rerun';output.mkdir(exist_ok=True)
for track in ('native','external'):
 e=pd.read_csv(z.open('results/'+track+'/episodes.csv')); p=pd.read_csv(z.open('results/'+track+'/predictions.csv')); keys=['repeat','family','seed','condition','arm']; ckrows=[]; ckpred=[]
 for n in z.namelist():
  if n.startswith('results/'+track+'/checkpoints/') and n.endswith('.json'):
   d=json.loads(z.read(n)); ckrows.append(d['episode']); ckpred.extend(d['predictions'])
 ce=pd.DataFrame(ckrows); cp=pd.DataFrame(ckpred); nkeys=keys+(['gate','attempt'] if track=='native' else ['step']); assert not ce.duplicated(keys).any(); assert not cp.duplicated(nkeys).any();
 def compare(a,b,k):
  pd.testing.assert_frame_equal(a.sort_values(k).reset_index(drop=True),b[a.columns].sort_values(k).reset_index(drop=True),check_dtype=False,rtol=1e-12,atol=1e-12)
 compare(e,ce,keys);compare(p,cp,nkeys); del ce,cp,ckrows,ckpred
 s=json.loads(z.read('results/'+track+'/summary.json')); e['cost']=e.steps+220*(1-e.success) if track=='native' else 1-e.success; ref='context' if track=='native' else 'joint_conf'; w=e.pivot(index=['family','seed','condition'],columns='arm',values='cost'); comparisons=[]; ncomp=0
 for co,x in s['conditions'].items():
  for a,r in x['comparisons'].items():
   d=(w.loc[(slice(None),slice(None),co),ref]-w.loc[(slice(None),slice(None),co),a]).to_numpy();assert abs(d.mean()-r['mean_delta'])<1e-10; assert [int((d<0).sum()),int((d==0).sum()),int((d>0).sum())]==r['lower_tie_higher']; ncomp+=1
   if 'holm_primary' in r: comparisons.append({'condition':co,'comparator':a,'delta':float(d.mean()),'ci_reported':r['ci95_percentile'],'p_holm_reported':r['holm_primary'],'wins_ties_losses':r['lower_tie_higher'],'exact_sign_test_p':float(binomtest(int((d<0).sum()),int((d!=0).sum())).pvalue)})
 report['tracks'][track]={'episode_count':len(e),'trace_count':len(p),'checkpoint_csv_match':True,'comparison_effects_verified':ncomp,'primary_comparisons':comparisons};print(track,report['tracks'][track],flush=True)
 e.groupby(['condition','arm']).agg(episodes=('success','size'),successes=('success','sum'),success_rate=('success','mean'),mean_steps=('steps','mean'),mean_cost_or_failure=('cost','mean')).reset_index().to_csv(output/(track+'_recomputed.csv'),index=False)
 if track=='external':
  ext=set(p.frame_sha256); print('keycorridor',e.loc[e.family.str.contains('KeyCorridor'),'success'].agg(['sum','size']).to_dict(),'unique ext frames',len(ext),flush=True)
  e.groupby(['family','condition','arm']).success.agg(['sum','size','mean']).to_csv(output/'external_by_family.csv')
 else:
  e.groupby(['family','condition','arm']).success.agg(['sum','size','mean']).to_csv(output/'native_by_family.csv');print('raw steps switch',e.loc[e.condition=='switch'].groupby('arm').steps.mean().to_dict(),flush=True)
v={}
for split in ['train','validation']:
 files=[n for n in z.namelist() if n.startswith('results/visual_training/'+split+'_') and n.endswith('.npz')]; a=collections.defaultdict(list)
 for f in files:
  with np.load(io.BytesIO(z.read(f)),allow_pickle=False) as data:
   for k in data.files:a[k].append(data[k])
 v[split]={k:np.concatenate(x) for k,x in a.items()}
tr,va=v['train'],v['validation'];th=set(tr['hash']);vh=set(va['hash']); visual={'train_frames':len(tr['hash']),'validation_frames':len(va['hash']),'unique_train_frames':len(th),'unique_validation_frames':len(vh),'unique_overlap_train_validation':len(th&vh),'unique_overlap_train_external':len(th&ext),'validation_frame_fraction_seen_in_train':float(np.isin(va['hash'],list(th)).mean()),'unique_train_features':len(np.unique(tr['x'],axis=0)),'unique_clean_door_features':len(np.unique(tr['x'][np.isin(tr['y'],[3,4])],axis=0)),'train_validation_seed_overlap':len(set(tr['seeds'])&set(va['seeds'])),'validation_accuracies':[]}
for i in range(5):
 with np.load(io.BytesIO(z.read(f'results/visual_training/model_{i}.npz')),allow_pickle=False) as m:visual['validation_accuracies'].append(float((np.argmax(va['x']@m['w']+m['b'],axis=1)==va['y']).mean()))
print('visual',visual,flush=True); report['visual']=visual; ct=json.loads(z.read('results/context_training/context.json'));report['context_seed_split']={'train':len(set(ct['train_seeds'])),'validation':len(set(ct['validation_seeds'])),'overlap':len(set(ct['train_seeds'])&set(ct['validation_seeds']))}; print('context split',report['context_seed_split'],flush=True); (output/'verification.json').write_text(json.dumps(report,indent=2))
