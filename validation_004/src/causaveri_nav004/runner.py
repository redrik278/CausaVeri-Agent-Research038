"""Evaluation of prerequisite planning against Patch 003 policies.

No GPU inference. Uses standard public partial symbolic observations.
Simulator internals are only read for offline evaluation metrics and to
create the already-declared *training* action-outcome dataset.
"""
from __future__ import annotations
import argparse, csv, json, time
from collections import Counter
from pathlib import Path
import numpy as np
from causaveri_nav.navigation import BeliefMap, MissionPlanner
from causaveri_nav.interventions import train_model
from causaveri_nav004.hierarchy import VerifiedBeliefMap, PrerequisitePlanner

ENVS=('BabyAI-GoToRedBallGrey-v0','BabyAI-GoToRedBallNoDists-v0',
      'BabyAI-Unlock-v0','BabyAI-UnlockPickup-v0')
POLICIES=('stateful_map','intervention_model','prerequisite_map','prerequisite_intervention')


def json_dump(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2),encoding='utf-8')


def write_csv(path,records):
    if not records: return
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)


def evaluate_episode(env_id, seed, policy, model=None, step_cap=140, trace_path=None, env_factory=None):
    if env_factory is None:
        import gymnasium as gym
        import minigrid  # noqa: F401: registers environment IDs
        env_factory=gym.make
    env=env_factory(env_id)
    if policy not in POLICIES:raise ValueError('Invalid policy '+policy)
    use_model=policy in ('intervention_model','prerequisite_intervention')
    advanced=policy.startswith('prerequisite_')
    belief=VerifiedBeliefMap() if advanced else BeliefMap()
    planner=PrerequisitePlanner(model if use_model else None) if advanced else MissionPlanner(model if use_model else None)
    obs,_=env.reset(seed=int(seed))
    success=False;terminated=False;truncated=False;deadlock=False
    n_blocked=0;n_unchanged=0;n_turns=0;n_interactions=0
    previous=None;trace=[];start=time.monotonic()
    try:
        spec=getattr(env,'spec',None)
        native_cap=getattr(env.unwrapped,'max_steps',None)
        if native_cap is None and spec is not None:
            native_cap=getattr(spec,'max_episode_steps',None)
        for step in range(step_cap):
            img=obs['image'];image_bytes=img.tobytes()
            if previous==image_bytes:n_unchanged+=1
            belief.observe(img,obs['direction'])
            action,reason=planner.act(belief,obs.get('mission',''))
            if reason in ('deadlock_no_reachable_prerequisite_or_frontier',
                          'goal_stance_without_environment_success'):
                deadlock=True
                trace.append({'step':step,'action':None,'reason':reason,'blocked_forward':False})
                break
            # Offline diagnostics ONLY: pose is not passed to planner or belief.
            before=tuple(int(x) for x in env.unwrapped.agent_pos)
            obs,reward,terminated,truncated,info=env.step(int(action))
            after=tuple(int(x) for x in env.unwrapped.agent_pos)
            blocked=(int(action)==2 and before==after)
            n_blocked+=int(blocked)
            n_turns+=int(action in (0,1))
            n_interactions+=int(action in (3,4,5))
            belief.on_action(action)
            trace.append({'step':step,'action':int(action),'reason':reason,
                          'blocked_forward':bool(blocked),'reward':float(reward),
                          'oracle_pos_before':before,'oracle_pos_after':after,
                          'belief_pos':belief.pos})
            previous=image_bytes
            if terminated or truncated:
                success=bool(terminated and reward>0)
                break
        result={'environment':env_id,'seed':int(seed),'policy':policy,'success':int(success),
                'steps':sum(t['action'] is not None for t in trace),'decisions':len(trace),'blocked_forward':n_blocked,'unchanged_views':n_unchanged,
                'turns':n_turns,'interactions':n_interactions,
                'deadlock':int(deadlock),'terminated':int(bool(terminated)),
                'truncated':int(bool(truncated)),
                'native_step_cap':int(native_cap) if native_cap is not None else '',
                'requested_step_cap':int(step_cap),
                'real_model_calls':0,'source':'MiniGrid standard partial symbolic observation',
                'uses_hidden_state_for_actions':False,
                'uses_ensemble_causal_world_model':False,
                'intervention_conditioned_forward_cost':int(use_model),
                'runtime_seconds':round(time.monotonic()-start,3)}
        if trace_path:json_dump(trace_path,{'summary':result,'trajectory':trace})
        return result
    finally:
        env.close()


def summarize(rows):
    out=[]
    groups={}
    for r in rows:groups.setdefault((r['environment'],r['policy']),[]).append(r)
    for (env,policy),records in sorted(groups.items()):
        out.append({'environment':env,'policy':policy,'n':len(records),
            'success_rate':round(float(np.mean([r['success'] for r in records])),6),
            'avg_steps':round(float(np.mean([r['steps'] for r in records])),3),
            'avg_blocked_forward':round(float(np.mean([r['blocked_forward'] for r in records])),3),
            'deadlock_count':sum(r['deadlock'] for r in records),
            'truncation_count':sum(r['truncated'] for r in records)})
    return out


def paired_bootstrap(rows, base='stateful_map', test='prerequisite_map', repeats=2000):
    groups={}
    for r in rows:groups[(r['environment'],r['seed'],r['policy'])]=r
    out=[];rng=np.random.default_rng(904)
    for env in sorted({r['environment'] for r in rows}):
        keys=sorted({seed for e,seed,pol in groups if e==env and pol==test and (e,seed,base) in groups})
        if not keys:continue
        differences=np.array([groups[(env,seed,test)]['success']-groups[(env,seed,base)]['success'] for seed in keys],dtype=float)
        draws=rng.choice(differences,size=(repeats,len(differences)),replace=True).mean(axis=1)
        out.append({'environment':env,'comparison':test+' - '+base,'n':len(keys),
                    'success_difference':round(float(differences.mean()),6),
                    'ci95_low':round(float(np.quantile(draws,.025)),6),
                    'ci95_high':round(float(np.quantile(draws,.975)),6),
                    'note':'Exploratory paired bootstrap; not definitive with small n'})
    return out


def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True)
    p.add_argument('--seeds',type=int,default=12)
    p.add_argument('--train-episodes',type=int,default=25)
    p.add_argument('--steps',type=int,default=140)
    p.add_argument('--env-ids',nargs='*',default=list(ENVS))
    a=p.parse_args(argv)
    if a.seeds<1 or a.train_episodes<1 or a.steps<5:p.error('seeds/train-episodes/steps must be positive')
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    print('[MODEL] Refit same intervention-conditioned model on separate training seeds ...',flush=True)
    model=train_model(a.env_ids,episodes_per_env=a.train_episodes)
    json_dump(out/'action_outcome_model.json',model.to_json())
    records=[]
    for env in a.env_ids:
        for seed in range(91000,91000+a.seeds):
            for policy in POLICIES:
                row=evaluate_episode(env,seed,policy,model,a.steps,
                    out/'traces'/f'{env}__{seed}__{policy}.json')
                records.append(row)
                print(f'[NAV004] {env} seed={seed} {policy}: success={row["success"]} '
                      f'steps={row["steps"]} deadlock={row["deadlock"]} '
                      f'truncated={row["truncated"]}',flush=True)
    summary=summarize(records)
    comparisons=paired_bootstrap(records)
    comparisons+=paired_bootstrap(records,base='intervention_model',test='prerequisite_intervention')
    write_csv(out/'episodes.csv',records)
    write_csv(out/'summary.csv',summary)
    write_csv(out/'paired_ci.csv',comparisons)
    meta={'status':'diagnostic_completed','n_episodes':len(records),'n_training_episodes':model.n_training_episodes,
          'train_seed_start':81000,'test_seed_start':91000,'pilot_n_seeds_per_policy_env':a.seeds,
          'model_used':'Patch 003 empirical action-conditioned forward cost, not an identified SCM',
          'policy_observations':'standard public MiniGrid symbolic partial images and mission text',
          'oracle_diagnostics_only':True,'real_vlm_used':False,'full_six_agent_transfer':False,
          'publication_ready':False,'summary':summary,'paired_bootstrap':comparisons}
    json_dump(out/'NAV004_STATUS.json',meta)
    lines=['# CausaVeri-Agent — Prerequisite Navigation Diagnostic 004','',
        '**Engineering diagnostic only. Not a publication-ready causal or multimodal result.**','',
        'All policies use standard public MiniGrid partial **symbolic** observations.',
        'Training outcomes may use simulator pose labels, but evaluated action policies do not.',
        'A native environment truncation can end an episode earlier than the requested --steps cap.','',
        '| Environment | Policy | N | Success | Avg steps | Deadlocks | Truncated |',
        '|---|---|---:|---:|---:|---:|---:|']
    for r in summary:
        lines.append(f'| {r["environment"]} | {r["policy"]} | {r["n"]} | {r["success_rate"]:.1%} | '
                     f'{r["avg_steps"]:.1f} | {r["deadlock_count"]} | {r["truncation_count"]} |')
    lines+=['','## Experimental controls and limitations','',
        '- Paired seeds across four evaluated policies, separate model-training seeds.',
        '- Directly compare the same older planner with and without prerequisite planning.',
        '- Pairwise bootstrap CIs are exploratory, not publication-grade with only 12 seeds.',
        '- This is **not** VLM perception, not an identified causal structural model, and not a six-agent transfer.',
        '- External navigation success does not establish an advantage of causal world modeling.',
        '- Before Q1 submission: full external causal transfer, VLM grounding, strong baselines, extended multi-seed evaluation, and novelty review.','']
    (out/'NAV004_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    print('[DONE] '+str(out),flush=True)
    return meta

if __name__=='__main__':main()
