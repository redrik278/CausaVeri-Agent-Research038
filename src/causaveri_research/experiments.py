"""Measured experimental runs. Never generates fabricated success counts or citations."""
from __future__ import annotations
import csv
import json
import pickle
import time
from pathlib import Path
import numpy as np
from .world import KeyDoorWorld, ACTIONS, oracle_policy, KEY_LOCS
from .perception import MultimodalPerception, as_vector
from .causal import CausalDynamicsEnsemble, featurize
from .agents import CoordinatorAgent,MemoryAgent,PlannerAgent


def collect(root,episodes=36,max_steps=45,seed_offset=101):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    X=[];Y=[];R=[];S=[];A=[]
    rng=np.random.default_rng(102)
    for ep in range(episodes):
        env=KeyDoorWorld(seed=ep+seed_offset,regime=ep%2,max_steps=max_steps)
        for t in range(max_steps):
            before=env.vector()
            # Deliberate exploration includes directed actions AND interventions.
            # The privileged expert is exclusively the exploration policy.
            if rng.random()<.78: a=oracle_policy(before)
            else: a=int(rng.integers(0,len(ACTIONS)))
            env.step(a)
            X.append(featurize(before,a));Y.append(env.vector())
            R.append(env.regime);S.append(before);A.append(a)
            if env.goal: break
    X=np.asarray(X);Y=np.asarray(Y)
    np.savez_compressed(root/'transitions.npz',X=X,Y=Y,regime=R,states=S,actions=A)
    return {'transitions':len(X),'episodes':episodes, 'regimes':sorted(set(R))}


def train(root):
    root=Path(root)
    data=np.load(root/'datasets'/'transitions.npz')
    X=data['X'];Y=data['Y'];R=data['regime']
    # Held-out EPISODES needed for publication, current early pilot splits by row
    # are for integration diagnostics only and explicitly reported as such.
    rng=np.random.default_rng(22)
    ids=rng.permutation(len(X));cut=max(30,int(.8*len(ids)))
    train_idx,val_idx=ids[:cut],ids[cut:]
    model=CausalDynamicsEnsemble(members=5,seed=17)
    model.fit(X[train_idx],Y[train_idx],R[train_idx])
    means=np.mean(np.stack([m.predict(X[val_idx]) for m in model.models]),axis=0)
    mse=float(np.mean((means-Y[val_idx])**2))
    errors=np.abs(means-Y[val_idx])
    calibration=float(np.quantile(np.mean(errors,axis=1),.9))
    (root/'models').mkdir(parents=True,exist_ok=True)
    model.save(root/'models'/'causal_ensemble.pkl')
    report={'transitions_train':len(train_idx),'transitions_val':len(val_idx),
            'validation_mse':mse,'q90_mean_absolute_error':calibration,
            'validation_limitation':'Random transition split; adjacent samples from same episode may leak. Not publication evidence.',
            'causal_identification':'Causal graph is a predictive intervention-dependence SCREEN, not proven identified structural DAG.',
            'graph_edges':[(str(i),str(j)) for i,j in zip(*np.where(model.mask==1))]}
    (root/'experiments').mkdir(exist_ok=True)
    (root/'experiments'/'model_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


def episode(root,seed,mode='full',require_vlm=False,max_steps=45,save_frames=True):
    root=Path(root)
    approved=root/'models'/'adapted_approved.pkl'
    model=CausalDynamicsEnsemble.load(approved if approved.exists() else root/'models'/'causal_ensemble.pkl')
    mem=MemoryAgent(root/'memory'/'experiences.sqlite3')
    env=KeyDoorWorld(seed=seed,max_steps=max_steps)
    visual=MultimodalPerception(require_vlm=require_vlm,vlm_every=4)
    agent=CoordinatorAgent(model,mem,
                 use_causal=mode not in ('no_causal','direct'),
                 use_memory=mode not in ('no_memory','direct'),
                 use_uncertainty=mode not in ('no_uncertainty','direct'))
    outputs=root/'experiments'/'episodes'/f'{mode}_{seed}'
    outputs.mkdir(parents=True,exist_ok=True)
    logs=[];last=None;prev=None;start=time.time()
    try:
        for t in range(max_steps):
            obs=env.observation()
            im=env.render(outputs/f'frame_{t:03d}.png')
            wav=env.audio(outputs/f'audio_{t:03d}.wav')
            belief,evidence=visual.observe(im,wav,obs['mission'],previous=prev,feedback=obs,step=t)
            # Input to baseline and planner is exactly the same observed belief.
            if mode=='direct':
                _,a,_=PlannerAgent().propose(belief)
                from .agents import Decision
                decision=Decision(a,'direct_visual_planner',0.,0.,0.,True)
            else: decision=agent.decide(belief)
            _,rew,done,info=env.step(decision.action)
            mem.store(seed,t,belief,decision.action,info['event'],env.goal,'v0.2.0')
            record={'step':t,'belief':belief,'action':ACTIONS[decision.action],
                    'reason':decision.reason,'uncertainty':decision.uncertainty,
                    'risk':decision.risk,'event':info['event'],'reward':rew,
                    'evidence':evidence,'approved':decision.approved}
            logs.append(record);prev=belief
            if done: break
        outcome={'seed':seed,'mode':mode,'success':int(env.goal),'steps':len(logs),
                 'runtime_seconds':round(time.time()-start,3),'VLM_calls':visual.calls,
                 'perception_mode':'real_local_VLM' if require_vlm else 'deterministic_RGB_reference',
                 'total_reward':float(sum(t['reward'] for t in logs))}
        (outputs/'episode.json').write_text(json.dumps({'outcome':outcome,'trajectory':logs},indent=2),encoding='utf-8')
        if not save_frames:
            for p in outputs.glob('*.png'): p.unlink()
            for p in outputs.glob('*.wav'):p.unlink()
        return outcome
    finally: mem.close()


def benchmark(root,seeds=(300,301,302,303,304), require_vlm=False, modes=('direct','no_causal','no_memory','no_uncertainty','full')):
    rows=[]
    for mode in modes:
        for seed in seeds:
            result=episode(root,seed,mode=mode,require_vlm=require_vlm,save_frames=False)
            rows.append(result)
    p=Path(root)/'experiments'/('baselines.csv' if set(modes)=={'direct','full'} else 'ablations.csv')
    with p.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0].keys()));writer.writeheader();writer.writerows(rows)
    summary={m:{'n':len([r for r in rows if r['mode']==m]),
                'success_rate':float(np.mean([r['success'] for r in rows if r['mode']==m])),
                'mean_steps':float(np.mean([r['steps'] for r in rows if r['mode']==m])),
                'mean_runtime_seconds':float(np.mean([r['runtime_seconds'] for r in rows if r['mode']==m]))}
             for m in modes}
    (Path(root)/'experiments'/('baseline_summary.json' if set(modes)=={'direct','full'} else 'ablation_summary.json')).write_text(json.dumps(summary,indent=2),encoding='utf-8')
    return summary
