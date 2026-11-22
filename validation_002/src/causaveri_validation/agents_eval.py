"""Matched synthetic full-system evaluations using trained masked/unmasked dynamics.

No published baselines. This program does NOT claim causal identification or
novelty, and keeps these results separate from external MiniGrid experiments.
"""
from __future__ import annotations
import json,pickle,time
from pathlib import Path
import numpy as np
from causaveri_research.world import KeyDoorWorld
from causaveri_research.perception import MultimodalPerception
from causaveri_research.agents import CoordinatorAgent, MemoryAgent, PlannerAgent
from causaveri_research.causal import featurize
from .core import JamKeyDoorWorld, write_csv, atomic_json, bootstrap_diff

class DynamicsAdapter:
    def __init__(self, model):
        self.model=model
        self._last_key=None
        self._last=None
    def predict(self,state,action):
        # The six-agent controller queries all seven actions for the same belief;
        # batch them once and cache the result to avoid repeated tree traversals.
        key=tuple(np.asarray(state,dtype=float).round(5).tolist())
        if key!=self._last_key:
            matrix=np.stack([featurize(state,a) for a in range(7)])
            self._last=self.model.predict(matrix)
            self._last_key=key
        mean,sd=self._last
        return mean[int(action)],sd[int(action)]


def simulate(root,seed,mode,dynamics,vlm=False,mechanism='normal',step_limit=55):
    root=Path(root)
    env=JamKeyDoorWorld(seed=seed,max_steps=step_limit,jam_probability=0.35 if mechanism=='jam' else 0)
    # Memory is isolated by mode & mechanism. Exclude cross-policy test leakage.
    mem=MemoryAgent(root/'memory'/f'{mechanism}_{mode}.sqlite3')
    vision=MultimodalPerception(require_vlm=vlm,vlm_every=4)
    agent=CoordinatorAgent(dynamics,mem,
        use_causal=(mode!='unmasked_dynamics'),
        use_memory=(mode not in ('direct','no_memory')),
        use_uncertainty=(mode not in ('direct','no_uncertainty')))
    direct=PlannerAgent()
    tmp=root/'frames_scratch';tmp.mkdir(parents=True,exist_ok=True)
    prev=None;log=[];t0=time.monotonic()
    try:
        for step in range(step_limit):
            frame=env.render(tmp/'observation.png')
            sound=env.audio(tmp/'observation.wav')
            observation=env.observation()
            belief,evidence=vision.observe(frame,sound,observation['mission'],previous=prev,feedback=observation,step=step)
            if mode=='direct':
                _,a,_=direct.propose(belief)
                action=a;reason='handcoded_grid_planner'
            else:
                decision=agent.decide(belief)
                action=int(decision.action);reason=decision.reason
            _,reward,done,info=env.step(action)
            mem.store(seed,step,belief,action,info['event'],env.goal,'validation002')
            log.append({'step':step,'action':action,'reason':reason,'event':info['event'],
                        'reward':float(reward),'visual_model_observation':evidence.get('vlm_observation'),
                        'vlm_disagreement':evidence.get('vlm_rgb_disagreement',None)})
            prev=belief
            if done:break
        outcome={'seed':int(seed),'mode':mode,'mechanism':mechanism,'success':int(env.goal),
                 'steps':len(log),'VLM_calls':vision.calls,'runtime_seconds':round(time.monotonic()-t0,3),
                 'perception':'VLM+deterministic_RGB_guard' if vlm else 'deterministic_RGB_reference'}
        return outcome
    finally:mem.close()


def run_synthetic(out,models_dir,eval_seeds=24,vlm_seeds=2):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    with (Path(models_dir)/'causal_screen_masked.pkl').open('rb') as f:masked= DynamicsAdapter(pickle.load(f))
    with (Path(models_dir)/'matched_unmasked.pkl').open('rb') as f:unmasked=DynamicsAdapter(pickle.load(f))
    rows=[]
    modes=('direct','masked_full','unmasked_dynamics','no_memory','no_uncertainty')
    for mechanism in ('normal','jam'):
        for seed in range(61000,61000+eval_seeds):
            for mode in modes:
                dyn=unmasked if mode=='unmasked_dynamics' else masked
                rows.append(simulate(out,seed,mode,dyn,vlm=False,mechanism=mechanism))
        write_csv(out/f'synthetic_{mechanism}.csv',[r for r in rows if r['mechanism']==mechanism])
    # Small live VLM DIAGNOSTIC, isolated from numeric/reference-only outcomes.
    if vlm_seeds:
        live_root=out/'live_vlm';live_rows=[]
        for mechanism in ('normal','jam'):
            for seed in range(71000,71000+vlm_seeds):
                for mode in ('direct','masked_full','unmasked_dynamics'):
                    dyn=unmasked if mode=='unmasked_dynamics' else masked
                    live_rows.append(simulate(live_root,seed,mode,dyn,vlm=True,mechanism=mechanism))
                    print('[SYNTH-VLM]',live_rows[-1],flush=True)
        write_csv(out/'synthetic_live_vlm.csv',live_rows)
    summary={'description':'Matched synthetic KeyDoor world. Baseline direct planner includes hand-coded 6x5 map rules; not a published agent benchmark. All numeric comparisons are reference RGB unless noted.',
             'eval_seeds':eval_seeds,'live_vlm_seeds':vlm_seeds,'modes':{},'paired_differences':{}}
    for mechanism in ('normal','jam'):
        for mode in modes:
            subset=[r for r in rows if r['mode']==mode and r['mechanism']==mechanism]
            summary['modes'][f'{mechanism}:{mode}']={
                'n':len(subset),'success_rate':float(np.mean([r['success'] for r in subset])),
                'mean_steps':float(np.mean([r['steps'] for r in subset])),
                'mean_runtime_seconds':float(np.mean([r['runtime_seconds'] for r in subset]))}
        for comparison in ('direct','unmasked_dynamics','no_memory','no_uncertainty'):
            lhs=[r for r in rows if r['mechanism']==mechanism and r['mode']=='masked_full']
            rhs=[r for r in rows if r['mechanism']==mechanism and r['mode']==comparison]
            a={r['seed']:r['success'] for r in lhs};b={r['seed']:r['success'] for r in rhs}
            summary['paired_differences'][f'{mechanism}:masked_minus_{comparison}']=bootstrap_diff([a[s] for s in sorted(a)],[b[s] for s in sorted(a)])
    atomic_json(out/'synthetic_summary.json',summary)
    return summary
