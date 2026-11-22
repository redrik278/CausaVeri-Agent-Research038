"""Matched external MiniGrid evaluation for inventory-aware structured planners.

No model downloads and no GPU required. Oracle position/carrying are logged
ONLY AFTER the planner has selected its action; they never enter the policy.
Previous Nav004 policies run unchanged for matched-seed comparisons.
"""
from __future__ import annotations
import argparse, json, time
from collections import Counter
from pathlib import Path
from causaveri_nav.interventions import train_model
from causaveri_nav004.runner import (
    ENVS, evaluate_episode as old_episode, summarize, paired_bootstrap,
    json_dump, write_csv,
)
from causaveri_nav005.inventory import InventoryBeliefMap, InventoryPlanner

POLICIES=('prerequisite_map','prerequisite_intervention',
          'inventory_map','inventory_intervention')


def evaluate_episode(env_id, seed, policy, model=None, step_cap=140, trace_path=None,
                     env_factory=None):
    if policy in ('prerequisite_map','prerequisite_intervention'):
        r=old_episode(env_id,seed,policy,model,step_cap,trace_path,env_factory)
        r.update({'drop_attempts':0,'confirmed_drops':0,'rejected_drops':0,
                  'target_pickup_rejections':0,'inventory_policy':False})
        return r
    if policy not in POLICIES:
        raise ValueError('Unknown policy: '+policy)
    if env_factory is None:
        import gymnasium as gym
        import minigrid  # noqa: F401
        env_factory=gym.make
    env=env_factory(env_id)
    belief=InventoryBeliefMap()
    planner=InventoryPlanner(model if policy=='inventory_intervention' else None)
    obs,_=env.reset(seed=int(seed))
    success=False;terminated=False;truncated=False;deadlock=False
    blocked=0;unchanged=0;turns=0;interactions=0
    previous=None;trace=[];started=time.monotonic()
    try:
        native_cap=getattr(env.unwrapped,'max_steps',None)
        if native_cap is None:
            native_cap=getattr(getattr(env,'spec',None),'max_episode_steps',None)
        for step in range(int(step_cap)):
            im=obs['image']
            image_bytes=im.tobytes()
            if previous==image_bytes:unchanged+=1
            belief.observe(im,obs['direction'])
            action,reason=planner.act(belief,obs.get('mission',''))
            if reason.startswith('deadlock_') or reason=='goal_stance_without_environment_success':
                deadlock=True
                trace.append({'step':step,'action':None,'reason':reason,'blocked_forward':False})
                break
            before=tuple(int(x) for x in env.unwrapped.agent_pos)
            carried_before=type(env.unwrapped.carrying).__name__ if env.unwrapped.carrying is not None else 'None'
            predicted_carry_before=bool(belief.carrying_key)
            obs,reward,terminated,truncated,info=env.step(int(action))
            after=tuple(int(x) for x in env.unwrapped.agent_pos)
            carried_after=type(env.unwrapped.carrying).__name__ if env.unwrapped.carrying is not None else 'None'
            was_blocked=(int(action)==2 and before==after)
            blocked+=int(was_blocked)
            turns+=int(action in (0,1))
            interactions+=int(action in (3,4,5))
            belief.on_action(action)
            trace.append({'step':step,'action':int(action),'reason':reason,
                          'blocked_forward':was_blocked,'reward':float(reward),
                          'oracle_pos_before':before,'oracle_pos_after':after,
                          'oracle_carry_before':carried_before,
                          'oracle_carry_after':carried_after,
                          'belief_holding_before':predicted_carry_before,
                          'belief_pos':belief.pos})
            previous=image_bytes
            if terminated or truncated:
                success=bool(terminated and reward>0)
                break
        r={'environment':env_id,'seed':int(seed),'policy':policy,
           'success':int(success),'steps':sum(t['action'] is not None for t in trace),
           'decisions':len(trace),'blocked_forward':blocked,'unchanged_views':unchanged,
           'turns':turns,'interactions':interactions,'deadlock':int(deadlock),
           'terminated':int(bool(terminated)),'truncated':int(bool(truncated)),
           'native_step_cap':int(native_cap) if native_cap is not None else '',
           'requested_step_cap':int(step_cap),'real_model_calls':0,
           'source':'MiniGrid public symbolic partial observation',
           'uses_hidden_state_for_actions':False,'uses_ensemble_causal_world_model':False,
           'intervention_conditioned_forward_cost':int(policy=='inventory_intervention'),
           'runtime_seconds':round(time.monotonic()-started,3),
           'drop_attempts':belief.drop_attempts,
           'confirmed_drops':belief.confirmed_drops,
           'rejected_drops':belief.rejected_drops,
           'target_pickup_rejections':belief.target_pickup_rejections,
           'inventory_policy':True}
        if trace_path:json_dump(trace_path,{'summary':r,'trajectory':trace})
        return r
    finally:
        env.close()


def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True)
    p.add_argument('--seeds',type=int,default=12)
    p.add_argument('--train-episodes',type=int,default=25)
    p.add_argument('--steps',type=int,default=140)
    p.add_argument('--env-ids',nargs='*',default=list(ENVS))
    a=p.parse_args(argv)
    if a.seeds < 1 or a.train_episodes < 1 or a.steps < 5:p.error('Invalid evaluation sizes')
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    print('[MODEL] Training same Patch 003 action-cost comparator on separate seeds ...',flush=True)
    model=train_model(a.env_ids,episodes_per_env=a.train_episodes)
    json_dump(out/'action_outcome_model.json',model.to_json())
    rows=[]
    for env in a.env_ids:
        for seed in range(91000,91000+a.seeds):
            for policy in POLICIES:
                r=evaluate_episode(env,seed,policy,model,a.steps,out/'traces'/f'{env}__{seed}__{policy}.json')
                rows.append(r)
                print(f'[NAV005] {env} seed={seed} {policy}: '
                      f'success={r["success"]} steps={r["steps"]} '
                      f'drops={r["confirmed_drops"]} truncated={r["truncated"]}',flush=True)
    summary=summarize(rows)
    for item in summary:
        rr=[r for r in rows if r['environment']==item['environment'] and r['policy']==item['policy']]
        item['confirmed_drops']=sum(r['confirmed_drops'] for r in rr)
        item['rejected_drops']=sum(r['rejected_drops'] for r in rr)
    ci=paired_bootstrap(rows,base='prerequisite_map',test='inventory_map')
    ci+=paired_bootstrap(rows,base='prerequisite_intervention',test='inventory_intervention')
    write_csv(out/'episodes.csv',rows)
    write_csv(out/'summary.csv',summary)
    write_csv(out/'paired_ci.csv',ci)
    status={'status':'diagnostic_completed','publication_ready':False,
       'run_type':'structured observation inventory failure repair',
       'policy_input':'MiniGrid public symbolic partial observations only',
       'oracle_fields':'used for diagnostics, never policy actions',
       'real_vlm_used':False,'full_six_agent_transfer':False,
       'independently_identified_causal_graph':False,
       'source_trace_evidence':'Nav004 repeated pickups while carrying key',
       'environment_native_truncation_applies':True,
       'training_seed_start':81000,'evaluation_seed_start':91000,
       'summary':summary,'paired_bootstrap':ci}
    json_dump(out/'NAV005_STATUS.json',status)
    lines=['# CausaVeri-Agent — Inventory Repair Diagnostic 005','',
           '**Engineering diagnostic only; not a Q1 publication result.**','',
           'The change is explicit key-drop planning before mission-object pickup.',
           'All methods use public MiniGrid partial symbolic observations, not a VLM.','',
           '| Environment | Policy | N | Success | Mean steps | Confirmed drops | Truncated |',
           '|---|---|---:|---:|---:|---:|---:|']
    for r in summary:
        rr=[x for x in rows if x['environment']==r['environment'] and x['policy']==r['policy']]
        lines.append(f'| {r["environment"]} | {r["policy"]} | {r["n"]} | '
                     f'{r["success_rate"]:.1%} | {r["avg_steps"]:.1f} | '
                     f'{r["confirmed_drops"]} | {r["truncation_count"]} |')
    lines.extend(['','## Controls and next validation','',
        '- All policies are run on the same evaluation seeds with a fixed maximum step request.',
        '- Native environment truncation still applies (e.g., 72 steps for UnlockPickup).',
        '- Evaluated policies do not use simulator pose or inventory oracle inputs.',
        '- The stateful planner and intervention-cost planner are engineering baselines, not verified causal structural models.',
        '- Required next: full external causal model transfer, true VLM perception, proper published comparators, calibration and held-out statistical evaluation.',''])
    (out/'NAV005_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    print('[COMPLETE] '+str(out),flush=True)
    return status

if __name__=='__main__': main()
