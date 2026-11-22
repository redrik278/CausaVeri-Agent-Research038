"""Honest MiniGrid navigation evaluation: external structured-observation baselines.

No external evaluation result is presented as full transfer of the six-agent
CausaVeri framework. Hidden simulator pose is *only* used in evaluation logs,
not passed to a tested policy's action-selection logic.
"""
from __future__ import annotations
import argparse,csv,json,time
from collections import Counter
from pathlib import Path
import numpy as np
from .navigation import BeliefMap,MissionPlanner
from .interventions import train_model

DEFAULT_ENVS=('BabyAI-GoToRedBallNoDists-v0','BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0','BabyAI-UnlockPickup-v0')

def write_json(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,indent=2),encoding='utf-8')

def write_rows(p,rows):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    if not rows:return
    with p.open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)

def run_episode(env_id,seed,policy,model=None,max_steps=140,trace_path=None):
    import gymnasium as gym
    import minigrid  # registers BabyAI environment IDs
    env=gym.make(env_id)
    obs,_=env.reset(seed=int(seed))
    rng=np.random.default_rng(int(seed)+4653)
    belief=BeliefMap()
    planner=MissionPlanner(model if policy=='intervention_model' else None)
    trace=[];changed=0;blocked=0;success=0;vlm_calls=0
    t0=time.monotonic();prev_hash=None
    try:
        for t in range(int(max_steps)):
            image=obs['image']
            image_hash=hash(image.tobytes())
            if prev_hash is not None and prev_hash==image_hash:changed+=1
            if policy=='random':
                action=int(rng.integers(0,7));reason='random'
            elif policy in ('stateful_map','intervention_model'):
                belief.observe(image,obs['direction'])
                action,reason=planner.act(belief,obs.get('mission',''))
            else:raise ValueError(f'Unknown policy: {policy}')
            # Unwrapped state is read only for EVALUATION metrics, NEVER action planning.
            oracle_pos_before=tuple(int(i) for i in env.unwrapped.agent_pos)
            oracle_dir_before=int(env.unwrapped.agent_dir)
            obs,reward,terminated,truncated,info=env.step(action)
            oracle_pos_after=tuple(int(i) for i in env.unwrapped.agent_pos)
            oracle_dir_after=int(env.unwrapped.agent_dir)
            if action==2:
                blocked+=int(oracle_pos_after==oracle_pos_before)
            if policy!='random':belief.on_action(action)
            trace.append({'step':t,'action':int(action),'reason':reason,
                          'reward':float(reward), 'oracle_pos_before':oracle_pos_before,
                          'oracle_pos_after':oracle_pos_after,'oracle_dir_before':oracle_dir_before,
                          'oracle_dir_after':oracle_dir_after,
                          'oracle_action_blocked':bool(action==2 and oracle_pos_after==oracle_pos_before),
                          'belief_pos':belief.pos if policy!='random' else None})
            prev_hash=image_hash
            if terminated or truncated:
                success=int(bool(terminated) and reward>0)
                break
        result={'environment':env_id,'seed':int(seed),'policy':policy,'success':success,
                'steps':len(trace),'blocked_forward':blocked,'repeat_observation':changed,
                'vlm_calls':vlm_calls,'time_seconds':round(time.monotonic()-t0,3),
                'unique_visited_positions':len(set(tuple(step['oracle_pos_after']) for step in trace)),
                'cause_model_used':int(policy=='intervention_model'),
                'map_source':'standard_partial_symbolic_observation' if policy!='random' else 'none',
                'privileged_oracle_used_for_action_selection':False,
                'full_six_agent_controller_transferred':False}
        if trace_path:write_json(trace_path,{'summary':result,'trajectory':trace})
        return result
    finally:env.close()

def summarize(rows):
    groups={}
    for row in rows:groups.setdefault((row['environment'],row['policy']),[]).append(row)
    result=[]
    for (env,policy),items in sorted(groups.items()):
        result.append({'environment':env,'policy':policy,'n':len(items),
                       'successes':sum(r['success'] for r in items),
                       'success_rate':float(np.mean([r['success'] for r in items])),
                       'avg_steps':float(np.mean([r['steps'] for r in items])),
                       'avg_blocked_forward':float(np.mean([r['blocked_forward'] for r in items])),
                       'avg_repeated_observations':float(np.mean([r['repeat_observation'] for r in items]))})
    return result

def main(argv=None):
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',required=True)
    parser.add_argument('--seeds',type=int,default=12)
    parser.add_argument('--train-episodes',type=int,default=25)
    parser.add_argument('--steps',type=int,default=140)
    parser.add_argument('--env-ids',nargs='*',default=list(DEFAULT_ENVS))
    args=parser.parse_args(argv)
    if args.seeds<1 or args.train_episodes<1 or args.steps<5:parser.error('Positive seeds/train episodes and steps>=5 required')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    print('[TRAIN] Action-intervention-conditioned empirical transition model',flush=True)
    model=train_model(args.env_ids,episodes_per_env=args.train_episodes)
    write_json(out/'intervention_model.json',model.to_json())
    rows=[]
    for env_id in args.env_ids:
        for seed in range(91000,91000+args.seeds):
            for policy in ('random','stateful_map','intervention_model'):
                name=f'{env_id}__{seed}__{policy}.json'
                row=run_episode(env_id,seed,policy,model,max_steps=args.steps,
                        trace_path=out/'traces'/name)
                rows.append(row)
                print(f'[EXTERNAL 003] {env_id} seed={seed} {policy}: '
                      f'success={row["success"]} steps={row["steps"]} '
                      f'blocked_forward={row["blocked_forward"]}',flush=True)
    summary=summarize(rows)
    write_rows(out/'episodes.csv',rows)
    write_rows(out/'summary.csv',summary)
    result={'status':'evaluation_completed','n_episodes':len(rows),'n_train_episodes':model.n_training_episodes,
            'n_training_forward_interventions':model.n_forward_interventions,
            'train_seed_range':[81000,81000+args.train_episodes-1],
            'test_seed_range':[91000,91000+args.seeds-1],
            'step_limit':args.steps,'protocol':{
                'model':'Intervention-conditioned empirical forward model with structured semantic priors',
                'policy_observation':'standard MiniGrid local symbolic observation and mission text',
                'privileged_state_used_in_training_labels':True,
                'privileged_state_used_in_test_action_selection':False,
                'full_causal_graph_identified':False,
                'full_six_agent_transfer':False,
                'vlm_tested_in_this_patch':False,
                'published_baselines_reproduced':False,
                'publication_ready':False},'summary':summary}
    write_json(out/'NAV003_STATUS.json',result)
    report=['# CausaVeri-Agent: External Navigation Diagnostic 003','',
            '**Status: preliminary engineering evaluation, not publication-ready.**','',
            'The goal is to test whether stateful navigation addresses repeated forward actions and zero external task success.',
            'The stateful policies consume **MiniGrid symbolic partial observations**, not raw vision-language predictions.',
            'The empirical forward model is fitted from separate simulator training seeds with privileged **training labels only**.',
            'No identified causal DAG, full CausaVeri six-agent transfer, or VLM multimodal superiority is claimed.','',
            '| Environment | Policy | N | Success | Avg steps | Avg blocked forwards |',
            '|---|---|---:|---:|---:|---:|']
    for r in summary:
        report.append(f'| {r["environment"]} | {r["policy"]} | {r["n"]} | {r["success_rate"]:.2%} | {r["avg_steps"]:.1f} | {r["avg_blocked_forward"]:.2f} |')
    report+=['','## Next research requirements','',
             '1. Connect the complete causal graph/ensemble and six-agent controller to this external environment.',
             '2. Evaluate image-driven VLM belief extraction against the structured partial-observation baseline.',
             '3. Test matched published model-based and learned policies with uncertainty calibration.',
             '4. Repeat with enough seeds and confidence intervals; perform the novelty review.',
             '5. Do not combine the synthetic validation results with this separate external diagnostic.','']
    (out/'NAV003_REPORT.md').write_text('\n'.join(report),encoding='utf-8')
    print('[FINISHED] Diagnostic outputs at',str(out),flush=True)
    print('[WARNING] Not publication-ready; see NAV003_STATUS.json',flush=True)
    return result
if __name__=='__main__':main()
