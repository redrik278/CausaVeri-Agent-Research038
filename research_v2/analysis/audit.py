#!/usr/bin/env python3
"""Reanalyse frozen result archives, not an environment rerun. Python 3 + numpy."""
import csv, hashlib, io, json, math, sys, zipfile, tempfile
from pathlib import Path
from collections import defaultdict, Counter
import numpy as np
BASE=Path(__file__).resolve().parents[1]; OUT=BASE/'analysis'/'derived'; OUT.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def readcsv(z,n):return list(csv.DictReader(io.StringIO(z.read(n).decode())))
def save(n,rows):
 if not rows:return
 with (OUT/n).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def key(r):return tuple(r[x] for x in ('repeat','family','seed','condition','arm'))
def val(r,k):return int(r[k])
def cost(r):return val(r,'steps')+220*(1-val(r,'success'))
def ck(x,msg):
 if not x:raise ValueError(msg)
def maybe(x):return None if x=='' else int(x)
def paired_delta(a,b,external):return val(b,'success')-val(a,'success') if external else cost(a)-cost(b)
def calc_stats(d,g):
 d=np.array(d,float);g=np.array(g);n=len(d);rng=np.random.default_rng(20261130);boot=np.zeros(10000)
 for v in np.unique(g):
  ix=np.flatnonzero(g==v);boot+=d[rng.choice(ix,(10000,len(ix)),replace=True)].sum(1)/n
 perm=(rng.choice([-1,1],(20000,n))*d).mean(1);m=d.mean();p=(1+np.count_nonzero(np.abs(perm)>=abs(m)-1e-12))/20001
 sd=d.std(ddof=1);return m,np.quantile(boot,[.025,.975]),p,(float(m/sd) if sd else None),int((d<0).sum()),int((d==0).sum()),int((d>0).sum())
def holm(rows,field):
 top=0
 for i,r in enumerate(sorted(rows,key=lambda r:r['p_raw'])):
  top=max(top,min(1,r['p_raw']*(len(rows)-i)));r[field]=top
z=zipfile.ZipFile(BASE/'archives/strengthening_results.zip');old=zipfile.ZipFile(BASE/'archives/campaign_rgb_repair.zip');first=zipfile.ZipFile(BASE/'archives/campaign_original.zip')
for a in (z,old,first):ck(a.testzip() is None,'CRC failure')
status=json.loads(z.read('results/status.json'));ck(status['all_planned_complete'],'incomplete')
for n,h in status['signature'].items():ck(sha(z.read('protocol_and_code/'+n))==h,n+' hash mismatch')
ck(z.read('frozen_prior/frozen_campaign.zip')==(BASE/'archives/campaign_rgb_repair.zip').read_bytes(),'prior ZIP differs')
ck(sha(z.read('frozen_prior/frozen_campaign.zip'))==status['frozen']['sha256'],'frozen SHA')
counts=[];failure=[];effects=[];feedback=[];forecast=[];joint_pairs=[];allseeds={};checkpoint_count=0
for stage in ('native_existing','native_new_rules','rgb_symbolic'):
 e=readcsv(old,stage+'/episodes.csv');p=readcsv(old,stage+'/predictions.csv');ck(len(set(map(key,e)))==len(e),'duplicate old episode');ck(len(p)==sum(val(r,'toggles') for r in e),'old trace count');ck(all(val(r,'native_verifier_violations')==0 for r in e),'old verifier');counts.append({'stage':stage,'episodes':len(e),'prediction_rows':len(p)})
 if stage!='rgb_symbolic':
  for suffix in ('episodes.csv','predictions.csv','summary.json','checkpoint.json'):ck(old.read(stage+'/'+suffix)==first.read(stage+'/'+suffix),'prior files changed')
for stage,n,arms,conds in [('native_reliability',120,('reliability','fixed','adaptive','hedge','fixed_share'),('clean','persistent','switch')),('native_visual',40,('joint_learned','rgb_learned','joint_template','symbolic'),('clean','noise','occlusion')),('external_doorkey',120,('joint_learned','rgb_learned','joint_template','symbolic'),('clean','noise','occlusion'))]:
 prefix='results/'+stage+'/';e=readcsv(z,prefix+'episodes.csv');p=readcsv(z,prefix+'predictions.csv');external=stage=='external_doorkey';ck(len(e)==n*len(arms)*len(conds) and len(set(map(key,e)))==len(e),'bad episodes');pairs=defaultdict(dict);trace=Counter(map(key,p));allseeds[stage]={r['seed'] for r in e};ck(len(allseeds[stage])==n,'bad seeds')
 for r in e:
  k=key(r);pairs[k[:3]][k[3:]]=r;ck(trace[k]==val(r,'probes' if external else 'toggles'),'trace count mismatch');ck(external or val(r,'native_verifier_violations')==0,'verifier violation')
 ck(set(trace)<=set(map(key,e)),'orphan predictions');ck(all(set(x)=={(c,a) for c in conds for a in arms} for x in pairs.values()),'unmatched arm');counts.append({'stage':stage,'episodes':len(e),'prediction_rows':len(p)})
 # Check saved checkpoints against CSV values, including ordering within the individual trace.
 def canonical(r):return {k:('' if v is None else str(v)) for k,v in r.items()}
 ep_by={key(r):r for r in e};pr_by=defaultdict(list)
 for r in p:pr_by[key(r)].append(r)
 for fn in sorted(z.namelist()):
  if not fn.startswith(prefix+'checkpoints/') or not fn.endswith('.json'):continue
  obj=json.loads(z.read(fn));checkpoint_count+=1
  for r in obj['episodes']:ck(canonical(r)==ep_by[key(canonical(r))],fn+' episode differs')
  grouped=defaultdict(list)
  for r in obj['predictions']:grouped[key(canonical(r))].append(canonical(r))
  for k,v in grouped.items():ck(v==pr_by[k],fn+' trace differs')
 summary=json.loads(z.read(prefix+'summary.json'));summary=summary.get('conditions',summary);stage_effects=[]
 for cond in conds:
  for a in arms:
   rr=[r for r in e if r['condition']==cond and r['arm']==a];rec=summary[cond]['summary'][a];ck(math.isclose(np.mean([val(r,'success') for r in rr]),rec['success_rate']),'success mismatch');ck(math.isclose(np.mean([val(r,'steps') if external else cost(r) for r in rr]),rec['mean_actual_steps' if external else 'mean_penalized_cost']),'cost mismatch')
   for fam in sorted({r['family'] for r in rr}):
    v=[r for r in rr if r['family']==fam];failure.append(dict(stage=stage,condition=cond,arm=a,family=fam,n=len(v),success=sum(val(r,'success') for r in v),mean_steps=np.mean([val(r,'steps') for r in v]),mean_penalized_cost='' if external else np.mean([cost(r) for r in v]),mean_toggles='' if external else np.mean([val(r,'toggles') for r in v]),mean_route_switches=np.mean([val(r,'route_switches') for r in v]) if stage=='native_reliability' else ''))
   t=[r for r in p if r['condition']==cond and r['arm']==a]
   if not external:
    bs=np.mean([(float(r['p'])-val(r,'outcome'))**2 for r in t]);ck(math.isclose(bs,rec['forecast']['brier'],abs_tol=1e-12),'Brier mismatch');forecast.append(dict(stage=stage,condition=cond,arm=a,n=len(t),brier=bs,scope='policy-dependent observed trajectory'))
   if stage!='native_reliability':
    cc=Counter();
    for r in t:
     s,v,f=map(lambda k:maybe(r[k]),('symbolic','rgb','feedback'));y=val(r,'truth' if external else 'outcome');cc['both']+=s is not None and v is not None;cc['symbolic_only']+=s is not None and v is None;cc['rgb_only']+=s is None and v is not None;cc['neither']+=s is None and v is None;cc['conflict']+=s is not None and v is not None and s!=v;cc['accepted']+=f is not None;cc['wrong']+=f is not None and f!=y
    feedback.append(dict(stage=stage,condition=cond,arm=a,n=len(t),**{k:cc[k] for k in ('both','symbolic_only','rgb_only','neither','conflict','accepted','wrong')},coverage=cc['accepted']/len(t)))
  for a in arms[1:]:
   d=[paired_delta(v[(cond,arms[0])],v[(cond,a)],external) for v in pairs.values()];g=[k[1] if external else k[0]+':'+k[1] for k in pairs];m,ci,pv,dz,lo,tie,hi=calc_stats(d,g);ref=summary[cond]['comparisons'][a];ck(math.isclose(m,ref['mean_delta'],abs_tol=1e-10) and np.allclose(ci,ref['ci95_percentile'],atol=1e-10) and math.isclose(pv,ref['p_two_sided'],abs_tol=1e-12),'paired stats mismatch');stage_effects.append(dict(stage=stage,condition=cond,reference=arms[0],comparator=a,endpoint='comparator success minus reference success' if external else 'reference penalized cost minus comparator',n=len(d),mean_delta=m,ci_low=ci[0],ci_high=ci[1],paired_dz=dz,p_raw=pv,lower=lo,tied=tie,higher=hi,holm_stage=None,holm_primary=None))
 holm(stage_effects,'holm_stage');primary=[r for r in stage_effects if stage=='native_reliability' and r['condition']=='switch' and r['comparator'] in ('adaptive','fixed')];holm(primary,'holm_primary')
 for r in stage_effects:
  ref=summary[r['condition']]['comparisons'][r['comparator']];ck(math.isclose(r['holm_stage'],ref.get('holm_all_stage',ref.get('holm_stage')),abs_tol=1e-12),'Holm mismatch')
 effects+=stage_effects
 if stage!='native_reliability':
  for cond in conds:
   ds=[v[(cond,'joint_learned')] for v in pairs.values()];rs=[v[(cond,'rgb_learned')] for v in pairs.values()];joint_pairs.append(dict(stage=stage,condition=cond,n=len(ds),joint_success_advantage=sum(val(x,'success')-val(y,'success') for x,y in zip(ds,rs)),joint_total_accepted=sum(val(x,'accepted') if external else val(x,'toggles')-val(x,'abstentions') for x in ds),rgb_total_accepted=sum(val(x,'accepted') if external else val(x,'toggles')-val(x,'abstentions') for x in rs),joint_total_steps=sum(val(x,'steps') for x in ds),rgb_total_steps=sum(val(x,'steps') for x in rs)))
# disjoint training and evaluation seeds, image hashes and labels
train=readcsv(z,'results/visual_training/training_index.csv');npz=np.load(io.BytesIO(z.read('results/visual_training/native_training_frames.npz')),allow_pickle=False);ck(len(train)==400==len(npz['frames']),'training count');ck(all(sha(im.tobytes())==r['frame_sha256'] and y==val(r,'label') for r,im,y in zip(train,npz['frames'],npz['labels'])),'training image or label mismatch');allseeds['training']={r['seed'] for r in train};ck(len(allseeds['training'])==80,'training seeds')
for i,a in enumerate(allseeds):
 for b in list(allseeds)[i+1:]:ck(not allseeds[a]&allseeds[b],'seed overlap')
train_hashes={r['frame_sha256'] for r in train};external_trace=readcsv(z,'results/external_doorkey/predictions.csv');tiles=[sha(im[80:96,48:64,:].tobytes()) for im in npz['frames']];diversity={'training_frame_count':len(train),'unique_full_frame_hashes':len(train_hashes),'unique_clean_input_tiles':len(set(tiles)),'unique_clean_tiles_by_label':{str(y):len({h for h,r in zip(tiles,train) if val(r,'label')==y}) for y in (0,1)},'external_unique_full_frame_hashes':len({r['frame_sha256'] for r in external_trace}),'external_full_frame_exact_overlap_rows':sum(r['frame_sha256'] in train_hashes for r in external_trace),'external_tile_overlap':'not verifiable: external RGB pixels not archived, full-frame hash does not prove crop novelty'}
(OUT/'visual_diversity.json').write_text(json.dumps(diversity,indent=2)+'\n')
replay=readcsv(z,'results/archive_replay/predictions.csv');ck(len(replay)==74670,'replay size');ck(len({(r['stage'],r['repeat'],r['family'],r['seed'],r['index']) for r in replay})==4978,'replay observations')
for cond in ('clean','persistent','switch'):
 for a in ('reliability','fixed','adaptive','hedge','fixed_share'):
  t=[r for r in replay if r['condition']==cond and r['arm']==a];ck(len(t)==4978,'replay missing arm');bs=np.mean([(float(r['p'])-val(r,'outcome'))**2 for r in t]);forecast.append(dict(stage='archive_replay',condition=cond,arm=a,n=len(t),brier=bs,scope='common-feedback retrospective; controlled perturbation'))
for name,rows in [('counts.csv',counts),('family_failure_analysis.csv',failure),('paired_effects.csv',effects),('modality_feedback.csv',feedback),('joint_vs_rgb.csv',joint_pairs),('forecast_brier.csv',forecast)]:save(name,rows)
report={'episodes':sum(r['episodes'] for r in counts),'prediction_rows':sum(r['prediction_rows'] for r in counts),'archive_replay_rows':len(replay),'stage_counts':counts,'code_hashes_verified':len(status['signature']),'training_hashes_verified':len(train),'unique_training_images':len({r['frame_sha256'] for r in train}),'unique_clean_input_tiles':len(set(tiles)),'checkpoints_checked':checkpoint_count,'scope':'archive-only reanalysis; no new simulator executions; matched seed intervals conditional on existing pretraining strata','limitations':['No physical validation','No matched contemporary end-to-end SOTA','No observed learned-channel conflicts','Full-text citation verification incomplete']};(OUT/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
