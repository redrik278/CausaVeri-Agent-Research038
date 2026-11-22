"""BabyAI transfer of the *adaptation algorithm*, not RouteWorld model weights.

Policies use the previously implemented RGB-only CoordinatorAgent for spatial
navigation; a BabyAI-domain mechanism adapter predicts whether its next door
interaction will work and may choose a bounded no-op instead of immediate
retry. This is NOT a new published-baseline result and the mechanism is
synthetic, installed without replacing tracked Door objects. No hidden grid
state is available to the decision component; simulator identity is used only
for offline integrity tests. A positive outcome is not assumed.
"""
from __future__ import annotations
import argparse,csv,json,time,traceback,sys
from pathlib import Path
from collections import defaultdict
from .adapter import EqualCapacityAdapter,DOOR_CELLS,babyai_key
from .experiment import json_out,csv_out,avg,cluster_ci
from causaveri_audit011b.doors import install_identity_preserving_delay,audit_snapshot
from causaveri_nav.navigation import DOOR

TASKS=('BabyAI-Unlock-v0','BabyAI-UnlockPickup-v0')
REGIMES=('normal','valid_delayed_door')
POLICIES=('rgb_recovery','module_local_rgb','capacity_matched_diffuse_rgb','module_frozen_rgb')


def context_from_agent(agent):
    """Only the RGB-decoded public front tile and action-inferred inventory."""
    front=agent.memory.belief.front()
    if not hasattr(front,'typ') or int(front.typ)!=DOOR:
        return None
    return babyai_key(getattr(front,'state',1),agent.memory.belief.carrying_key)


def front_public(agent):
    front=agent.memory.belief.front()
    return (int(front.typ),int(front.color),int(front.state))


def infer_public_toggle_effect(before,after):
    """Vision-only outcome: front object state/type change, no simulator grid."""
    return int(before[0]!=after[0] or (before[0]==DOOR and before[2]!=after[2]))


def model_for(policy,training,rate):
    if policy=='rgb_recovery':return None
    return EqualCapacityAdapter(DOOR_CELLS,training,
        kind='local' if policy.startswith('module') else 'diffuse',
        online=not policy.endswith('frozen_rgb'),rate=rate)


def run_episode(env_id,regime,seed,policy,decoder,training,max_steps,rate,risk_threshold,
                allow_wait=True,trace=False):
    import gymnasium as gym
    import minigrid # register environments
    import numpy as np
    from minigrid.core.world_object import Door
    from causaveri_integrate010.pipeline import CoordinatorAgent
    from causaveri_nav006.integration import render_public_rgb
    env=gym.make(env_id)
    start=time.monotonic();details=[];success=False;last_wait=False
    attempted=0;detected_failed=0;wait_actions=0;model_calls=0;decisions_changed=0;trained_updates=0
    model=model_for(policy,training,rate)
    identity_before=None;identity_after_install=None;identity_after=None;native_cap=None
    try:
        obs,_=env.reset(seed=int(seed));native_cap=getattr(env.unwrapped,'max_steps',None)
        identity_before=audit_snapshot(env.unwrapped,Door)
        if regime=='valid_delayed_door':
            n=install_identity_preserving_delay(env,failures=2,door_cls=Door)
            if n<1:raise RuntimeError('No door found for delayed-door transfer')
        elif regime!='normal':raise ValueError('Invalid regime')
        identity_after_install=audit_snapshot(env.unwrapped,Door)
        if identity_after_install['n_verifier_doors_still_in_grid']!=identity_after_install['n_verifier_doors']:
            raise AssertionError('Verifier references broken BEFORE evaluation')
        agent=CoordinatorAgent('rgb',decoder=decoder)
        for step in range(max_steps):
            dec=agent.act(env,obs)
            planned=int(dec['action'])
            if str(dec['reason']).startswith('deadlock_') or dec['reason']=='goal_stance_without_environment_success':
                if trace:details.append({'step':step,'deadlock':str(dec['reason'])})
                break
            ctx=context_from_agent(agent) if planned==5 else None
            before=front_public(agent)
            act=planned;prob=None
            if ctx is not None and model is not None:
                prob=model.predict(ctx);model_calls+=1
                # bounded uncertainty action: at most one wait in succession;
                # it is not a privileged state query, and no expected advantage
                # is presumed. Compare against a zero-wait baseline.
                if allow_wait and prob<risk_threshold and not last_wait:
                    act=6 # MiniGrid done/no-op, validated in a live smoke test
                    wait_actions+=1;decisions_changed+=1
                    site,old_action,old_front,held,prior=agent.pending
                    agent.pending=(site,act,old_front,held,prior)
            newobs,reward,terminated,truncated,_=env.step(act)
            # The next visual frame is decoded strictly from RGB, as in the
            # deployed perception agent; no simulator symbolic observation.
            rgb=render_public_rgb(env,newobs)
            decoded=decoder.decode(rgb)
            after=tuple(int(x) for x in decoded.image[3,5,:])
            observed=infer_public_toggle_effect(before,after) if act==5 and ctx else None
            if act==5 and ctx is not None:
                attempted+=1
                if not observed:detected_failed+=1
                if model is not None:
                    model.update(ctx,observed)
                    trained_updates=model.updates
            agent.after_execution(act)
            if trace:
                details.append({'step':step,'planned_action':planned,'selected_action':act,
                        'reason':str(dec['reason']),'public_context':ctx,
                        'model_probability':prob,'perceptual_effect':observed,
                        'reward':float(reward),'wait_decision':int(act==6 and planned!=6)})
            last_wait=act==6
            obs=newobs
            if terminated or truncated:
                success=bool(terminated and float(reward)>0)
                break
        agent.finish(env,obs)
        identity_after=audit_snapshot(env.unwrapped,Door)
        missing=identity_after['n_verifier_doors']-identity_after['n_verifier_doors_still_in_grid']
        if missing!=0:raise AssertionError('Verifier identity broken after evaluation')
        row={'environment':env_id,'regime':regime,'seed':int(seed),'policy':policy,
             'success':int(success),'steps':int(env.unwrapped.step_count),
             'native_cap':native_cap,'runtime_seconds':round(time.monotonic()-start,5),
             'n_toggle_attempts':attempted,'n_public_failed_toggles':detected_failed,
             'n_extra_wait_actions':wait_actions,'n_model_queries':model_calls,
             'n_model_feedback_updates':trained_updates,'action_overrides':decisions_changed,
             'identity_missing':missing,'n_injected_failures_scoring_only':identity_after['n_injected_failures'],
             'n_parameters':model.n_parameters if model else None,
             'perception':'renderer-specific RGB decoder + action-history inventory',
             'shared_algorithm_retrained_domain_specific':True,'synthetic_model_weights_transferred':False,
             'vlm_decisions':False,'identified_scm':False}
        return row,details
    finally:env.close()


def training_from_public_babyai(decoder,train_seeds,max_steps):
    """Separate-seed BabyAI RGB-only behavior data; no hidden scene labels.

    Shared train rows are passed unchanged to each adaptation policy.
    """
    import gymnasium as gym
    import minigrid
    from causaveri_integrate010.pipeline import CoordinatorAgent
    from causaveri_nav006.integration import render_public_rgb
    rows=[]
    for env_id in TASKS:
        for seed in train_seeds:
            env=gym.make(env_id)
            try:
                obs,_=env.reset(seed=seed)
                agent=CoordinatorAgent('rgb',decoder=decoder)
                for _ in range(max_steps):
                    dec=agent.act(env,obs)
                    if str(dec['reason']).startswith('deadlock_') or dec['reason']=='goal_stance_without_environment_success':break
                    act=int(dec['action']);ctx=context_from_agent(agent) if act==5 else None
                    before=front_public(agent)
                    newobs,reward,terminated,truncated,_=env.step(act)
                    if ctx is not None:
                        rgb=render_public_rgb(env,newobs)
                        image=decoder.decode(rgb).image
                        after=tuple(int(x) for x in image[3,5,:])
                        rows.append((ctx,infer_public_toggle_effect(before,after)))
                    agent.after_execution(act)
                    obs=newobs
                    if terminated or truncated:break
                agent.finish(env,obs)
            finally:env.close()
    return rows


def smoke_done_is_noop():
    import gymnasium as gym
    import minigrid
    env=gym.make(TASKS[0])
    try:
        env.reset(seed=140)
        old_pos=tuple(env.unwrapped.agent_pos)
        _,r,done,trunc,_=env.step(6)
        if done or trunc or r>0 or tuple(env.unwrapped.agent_pos)!=old_pos:
            raise RuntimeError('Action 6 not a safe MiniGrid no-op under installed version')
    finally:env.close()


def run(args):
    if args.seeds<1 or args.train_seeds<1 or args.max_steps<30 or args.rgb_train_episodes<2 or not 0<args.rate<=1 or not 0<args.risk_threshold<1:
        raise ValueError('Invalid BabyAI arguments')
    if args.seed_start in range(args.train_seed_start,args.train_seed_start+args.train_seeds):
        raise ValueError('Train/eval seeds must not overlap')
    out=Path(args.output_dir);out.mkdir(parents=True,exist_ok=True)
    print('[014/BABYAI] Checking native action semantics and verifier identities...',flush=True)
    smoke_done_is_noop()
    from causaveri_nav007b.runner import fit_decoder
    print('[014/BABYAI] Training fixed-renderer decoder on separate public observation seeds...',flush=True)
    decoder=fit_decoder(TASKS,seed_start=2400000,episodes=args.rgb_train_episodes,steps=95)
    json_out(out/'RGB_DECODER014.json',decoder.details())
    training=training_from_public_babyai(decoder,range(args.train_seed_start,args.train_seed_start+args.train_seeds),args.max_steps)
    json_out(out/'BABYAI_TRAINING014.json',{'train_cases':len(training),
        'n_train_seeds':args.train_seeds,'seeds_start':args.train_seed_start,
        'pairs': [{'context':list(k),'outcome':v} for k,v in training[:200]],
        'source':'Public rendered RGB images and own executed actions, on separate seeds'})
    rows=[]
    for env_id in TASKS:
        for regime in REGIMES:
            for seed in range(args.seed_start,args.seed_start+args.seeds):
                for pol in POLICIES:
                    row,tr=run_episode(env_id,regime,seed,pol,decoder,training,args.max_steps,
                          args.rate,args.risk_threshold,trace=(seed-args.seed_start<args.traces_per_condition))
                    rows.append(row)
                    if tr:json_out(out/'traces'/f'{env_id}__{regime}__{seed}__{pol}.json',tr)
                print(f'[014/BABYAI] {env_id} {regime} seed {seed} done',flush=True)
    sums=[]
    for env_id in TASKS:
        for regime in REGIMES:
            for policy in POLICIES:
                sub=[r for r in rows if r['environment']==env_id and r['regime']==regime and r['policy']==policy]
                sums.append({'environment':env_id,'regime':regime,'policy':policy,'n':len(sub),
                             'success_rate':round(avg([r['success'] for r in sub]),6),
                             'mean_steps':round(avg([r['steps'] for r in sub]),3),
                             'mean_waits':round(avg([r['n_extra_wait_actions'] for r in sub]),3),
                             'mean_toggle_failures':round(avg([r['n_public_failed_toggles'] for r in sub]),3)})
    # Comparison is in matched (task, condition, seed) blocks, not 4 independent arms.
    matched=defaultdict(dict)
    for r in rows:matched[(r['environment'],r['regime'],r['seed'])][r['policy']]=r
    comp=[]
    for (env,regime,seed),v in matched.items():
        a,b=v['module_local_rgb'],v['capacity_matched_diffuse_rgb']
        comp.append({'environment':env,'regime':regime,'seed':seed,
                     'success_delta':a['success']-b['success'],
                     'steps_delta':a['steps']-b['steps'],
                     'action_override_delta':a['action_overrides']-b['action_overrides']})
    n_differences=sum(int(c['action_override_delta']!=0 or c['steps_delta']!=0 or c['success_delta']!=0) for c in comp)
    status={'patch':'014','actual_babyai_algorithm_transfer_completed':True,
            'same_synthetic_weights_used_in_babyai':False,
            'trained_on_independent_babyai_public_rgb_feedback':True,
            'n_training_records':len(training),'policy_episodes':len(rows),
            'unique_task_regime_seed_settings':len(comp),
            'n_policy_difference_blocks':n_differences,
            'identity_violations':sum(r['identity_missing']!=0 for r in rows),
            'ready_for_q1_submission':False,
            'warning':'Method transferred with BabyAI-specific training, not synthetic weights. Equal-capacity intervention locality tested; neither causal SCM discovery nor VLM image autonomy is established.'}
    csv_out(out/'BABYAI014_EPISODES.csv',rows);csv_out(out/'BABYAI014_SUMMARY.csv',sums)
    csv_out(out/'BABYAI014_PAIRED.csv',comp)
    json_out(out/'BABYAI014_STATUS.json',status)
    report=['# Patch 014 — Actual BabyAI intervention-adaptation integration','',
            '**The adaptation algorithm is implemented inside the RGB-driven BabyAI action loop; the synthetic-trained weights are NOT transferred.**','',
            f'- {len(training)} door-toggle outcome records from independent BabyAI training seeds, all derived from public RGB and action history.',
            f'- {len(rows)} policy episodes on {len(comp)} distinct task/regime/seed settings.',
            f'- Verifier identity violations: {status["identity_violations"]}.',
            f'- Matched settings with a steps/success/override-count difference: {n_differences}.','',
            '| Task | Regime | Policy | N | Success | Mean steps | Mean extra waits |',
            '|---|---|---|---:|---:|---:|---:|']
    for s in sums:
        report.append(f"| {s['environment']} | {s['regime']} | {s['policy']} | {s['n']} | {s['success_rate']:.1%} | {s['mean_steps']:.2f} | {s['mean_waits']:.2f} |")
    report+=['','## Causal and vision validity boundaries','',
             '- All decision inputs use RGB-decoded public visual tiles and agent action history; mission text is passed to the existing inventory planner.',
             '- Simulator door object identities are checked after episodes for scoring only; intervention is identity-preserving.',
             '- The optional `done` no-op is explicitly smoke-tested in MiniGrid before transfer.',
             '- The novel algorithm can choose extra waits (real BabyAI actions); waiting need not help against attempt-based jams.',
             '- This is not direct synthetic model parameter transfer, full causal discovery, or Qwen3-VL visual autonomy.',
             '- Task success must be compared with identical action caps, independent seeds, strong published baselines and sufficient statistical power.','']
    (out/'BABYAI014_REPORT.md').write_text('\n'.join(report),encoding='utf-8')
    return status


def parse(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--output-dir',required=True)
    p.add_argument('--seeds',type=int,default=4)
    p.add_argument('--train-seeds',type=int,default=5)
    p.add_argument('--seed-start',type=int,default=6400000)
    p.add_argument('--train-seed-start',type=int,default=5400000)
    p.add_argument('--max-steps',type=int,default=600)
    p.add_argument('--rgb-train-episodes',type=int,default=14)
    p.add_argument('--rate',type=float,default=.38)
    p.add_argument('--risk-threshold',type=float,default=.55)
    p.add_argument('--traces-per-condition',type=int,default=1)
    return p.parse_args(argv)

if __name__=='__main__':run(parse())
