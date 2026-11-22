"""Matched Patch 006 external BabyAI evaluation with a live local Qwen3-VL.

- public symbolic images for mapping/navigation in all arms;
- rendered public RGB for a real VLM verifier in hybrid arm;
- action-outcome ensemble trained on separate seeds (not an identified SCM);
- simulator pose permitted ONLY for post-action diagnostics;
- fixed seed matching, explicit model failures, native truncation preserved.
"""
from __future__ import annotations
import argparse, csv, json, time, os
from collections import Counter
from pathlib import Path
import numpy as np
from causaveri_nav.interventions import train_model
from causaveri_nav005.inventory import InventoryBeliefMap
from causaveri_nav006.integration import (
    CoordinatorAgent, LocalFrontVLM, OutcomeEnsemble, FRONT_CLASSES,
    render_public_rgb
)

ENVS=('BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0','BabyAI-UnlockPickup-v0')
POLICIES=('inventory_map','outcome_ensemble','outcome_ensemble_vlm')


def save_json(path,doc):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(doc,indent=2,default=str),encoding='utf-8')


def save_csv(path,rows):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if not rows:return
    headers=sorted(set().union(*(set(x) for x in rows)))
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=headers)
        writer.writeheader();writer.writerows(rows)


def train_outcome_ensemble(env_ids, train_episodes=25, members=3):
    """Independent training seed partitions; total episodes per env equals train_episodes."""
    episodes=int(train_episodes);members=int(members)
    if episodes<members:raise ValueError('Need train_episodes >= ensemble members')
    base=episodes//members;rem=episodes%members
    models=[];start=81000
    for k in range(members):
        n=base+(1 if k<rem else 0)
        models.append(train_model(env_ids,episodes_per_env=n,seed_start=start,step_budget=90))
        start+=n
    return OutcomeEnsemble(models)


def run_episode(env_id,seed,policy,model=None,vlm=None,step_cap=140,
                vlm_every=6,vlm_max_calls=10,trace_path=None,env_factory=None,
                rgb_renderer=None):
    if policy not in POLICIES:raise ValueError('Unknown policy '+str(policy))
    if policy!='inventory_map' and model is None:raise ValueError('Learned outcome model required')
    if policy=='outcome_ensemble_vlm' and vlm is None:raise ValueError('Live local VLM required')
    if env_factory is None:
        import gymnasium as gym
        import minigrid # noqa: F401
        env_factory=gym.make
    env=env_factory(env_id)
    belief=InventoryBeliefMap()
    controller=CoordinatorAgent(model if policy!='inventory_map' else None)
    observation,info=env.reset(seed=int(seed))
    success=0;terminated=False;truncated=False;deadlock=False
    blocked=0;calls=0;valid=0;errors=0;matched=0;evaluable=0;vetoes=0
    total_reward=0.;trace=[];started=time.monotonic()
    previous_image=None;unchanged=0
    max_calls=int(vlm_max_calls)
    try:
        native_cap=getattr(env.unwrapped,'max_steps',None)
        for t in range(int(step_cap)):
            current=np.asarray(observation['image'])
            im_hash=current.tobytes()
            if previous_image is not None and previous_image==im_hash: unchanged+=1
            belief.observe(current,observation['direction'])
            sample=None  # A VLM observation is valid ONLY for this step, never stale.
            mission=observation.get('mission','')
            # Determine potential interaction before optional fresh VLM call.
            proposed,proposed_reason=controller.planner.propose(belief,mission)
            need_vlm=(policy=='outcome_ensemble_vlm' and calls<max_calls
                and (t==0 or t%max(1,int(vlm_every))==0 or proposed in (3,4,5)))
            if need_vlm:
                if rgb_renderer is None:
                    rgb=render_public_rgb(env,observation)
                else:rgb=rgb_renderer(env,observation)
                try:
                    sample=vlm.recognize_front(rgb,mission)
                except Exception as exc:
                    # Server/transport error is reported, but no artificial
                    # successful VLM prediction is substituted.
                    sample={'front_type':'unknown','valid':False,'error':str(exc),'latency_seconds':None}
                    errors+=1
                calls+=1
                valid+=int(bool(sample.get('valid')))
                if sample.get('valid') and sample.get('front_type')!='unknown':
                    evaluable+=1
                    matched+=int(sample['front_type']==FRONT_CLASSES.get(belief.front().typ,'unknown'))
            decision=controller.act(belief,mission,sample if policy=='outcome_ensemble_vlm' else None)
            if decision.vetoed:vetoes+=1
            reason=decision.reason
            if reason.startswith('deadlock_') or reason=='goal_stance_without_environment_success':
                deadlock=True
                trace.append({'step':t,'reason':reason,'action':None})
                break
            # Inspect privileged state only before/after step to score blocked
            # transitions. No oracle fields enter the controller or proposal.
            old_pos=tuple(int(x) for x in env.unwrapped.agent_pos)
            observation,reward,terminated,truncated,info=env.step(decision.action)
            new_pos=tuple(int(x) for x in env.unwrapped.agent_pos)
            was_blocked=decision.action==2 and old_pos==new_pos
            blocked+=int(was_blocked)
            total_reward+=float(reward)
            belief.on_action(decision.action)
            trace.append({'step':t,'action':decision.action,'planned_action':decision.planned_action,
                'reason':reason,'vetoed':decision.vetoed,
                'model_forward_prob':decision.predicted_forward_prob,
                'model_disagreement':decision.outcome_uncertainty,
                'vlm_front':decision.vlm_front,'vlm_valid':decision.vlm_valid,
                'vlm_matches_symbolic':decision.vlm_correct,
                'blocked_forward':bool(was_blocked),'reward':float(reward),
                'oracle_pos_before_for_scoring_only':old_pos,
                'oracle_pos_after_for_scoring_only':new_pos})
            previous_image=im_hash
            if terminated or truncated:
                success=int(bool(terminated and float(reward)>0))
                break
        result={'environment':env_id,'seed':int(seed),'policy':policy,
            'success':success,'steps':sum(x.get('action') is not None for x in trace),
            'deadlock':int(deadlock),'truncated':int(bool(truncated)),
            'terminated':int(bool(terminated)),
            'blocked_forward':blocked,'unchanged_views':unchanged,
            'reward':float(total_reward),'vlm_calls':calls,'vlm_valid':valid,
            'vlm_transport_errors':errors,'vlm_evaluable':evaluable,
            'vlm_front_matches_symbolic':matched,'vlm_action_vetoes':vetoes,
            'native_step_cap':native_cap,'runtime_seconds':round(time.monotonic()-started,3),
            'public_symbolic_map':True,'real_local_vlm_in_policy':policy=='outcome_ensemble_vlm',
            'learned_outcome_model':policy!='inventory_map',
            'identified_structural_causal_model':False}
        if trace_path:save_json(trace_path,{'summary':result,'trajectory':trace})
        return result
    finally:
        env.close()


def summarise(rows):
    groups={}
    for r in rows:groups.setdefault((r['environment'],r['policy']),[]).append(r)
    out=[]
    for (env,policy),records in sorted(groups.items()):
        n=len(records)
        out.append({'environment':env,'policy':policy,'n':n,
                    'success_rate':round(sum(x['success'] for x in records)/n,5),
                    'mean_steps':round(sum(x['steps'] for x in records)/n,3),
                    'mean_runtime_seconds':round(sum(x['runtime_seconds'] for x in records)/n,3),
                    'blocked_forwards':sum(x['blocked_forward'] for x in records),
                    'vlm_calls':sum(x['vlm_calls'] for x in records),
                    'vlm_evaluable':sum(x['vlm_evaluable'] for x in records),
                    'vlm_front_matches_symbolic':sum(x['vlm_front_matches_symbolic'] for x in records)})
    return out


def report(out,rows,summary,args):
    lines=['# CausaVeri-Agent — Patch 006 Integration Diagnostic','',
        '**Not a publication-ready or verified causal-identification result.**','',
        'All policies use MiniGrid public partial **symbolic** observations for navigation. '
        'The hybrid arm also sends rendered public local RGB to Qwen3-VL, whose '
        'front-tile prediction is logged and may veto certain interactions.','',
        '| Environment | Policy | N | Success | Mean steps | VLM calls |',
        '|---|---|---:|---:|---:|---:|']
    for x in summary:
        lines.append(f'| {x["environment"]} | {x["policy"]} | {x["n"]} | '
                     f'{x["success_rate"]:.1%} | {x["mean_steps"]:.1f} | {x["vlm_calls"]} |')
    lines.extend(['','## Experimental limitations','',
        '- This action-outcome ensemble is not an independently identified causal graph or SCM.',
        '- The six functional agent roles are connected, but only the verifier calls a VLM; '
          'the navigation planner still relies on public symbolic observation encoding.',
        '- The RGB classification is a model-assisted diagnostic and its accuracy is '
          'evaluated against a symbolic reference, not a proof of raw-image autonomous planning.',
        '- Normal simulator mechanics are tested; held-out mechanism shifts, strong published '
          'baselines, valid epistemic uncertainty calibration, and literature novelty review remain open.',
        '- Evaluate success on episode-disjoint seeds with a larger sample before inference.',''])
    (out/'NAV006_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    save_json(out/'NAV006_STATUS.json',{
        'status':'initial_external_hybrid_integration_diagnostic',
        'ready_for_submission':False,'external_benchmark':True,
        'live_vlm_attempted':True,'full_image_only_state_perception':False,
        'six_functional_agent_roles_wired':True,
        'structural_causal_identification':False,'full_counterfactual_SCM':False,
        'strong_published_baselines':False,'heldout_mechanism_shift':False,
        'seed_start':int(args.seed_start),'training_seed_start':81000,
        'perception':'public symbolic mapping + local RGB VLM verifier',
        'summary':summary})


def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True)
    p.add_argument('--seeds',type=int,default=3)
    p.add_argument('--train-episodes',type=int,default=30)
    p.add_argument('--steps',type=int,default=140)
    p.add_argument('--vlm-every',type=int,default=6)
    p.add_argument('--vlm-max-calls',type=int,default=10)
    p.add_argument('--seed-start',type=int,default=95000)
    p.add_argument('--server-url',default='http://127.0.0.1:18888/v1/chat/completions')
    p.add_argument('--env-ids',nargs='*',default=list(ENVS))
    a=p.parse_args(argv)
    if a.seeds<1 or a.train_episodes<3 or a.steps<5 or a.vlm_max_calls<1:
        p.error('Invalid experiment sizes')
    if a.seed_start < 90000 or a.seed_start+a.seeds > 99999:
        p.error('Test seed range must not overlap training 81000..81000+TrainEpisodes')
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    print('[MODEL] Training ensemble on disjoint training seeds ...',flush=True)
    model=train_outcome_ensemble(a.env_ids,a.train_episodes,members=3)
    save_json(out/'trained_outcome_ensemble.json',{
        'members':[m.to_json() for m in model.models],
        'identified_causal_model':False,
        'training_seed_start':81000,
        'notes':'Empirical forward model with semantic priors; not intervention-identifiable DAG'})
    print('[VLM] Connecting to the pre-existing local RGB model ...',flush=True)
    vlm=LocalFrontVLM(a.server_url)
    rows=[]
    for env_id in a.env_ids:
        for seed in range(a.seed_start,a.seed_start+a.seeds):
            for policy in POLICIES:
                path=out/'traces'/f'{env_id}__{seed}__{policy}.json'
                row=run_episode(env_id,seed,policy,model,vlm if policy=='outcome_ensemble_vlm' else None,
                    a.steps,a.vlm_every,a.vlm_max_calls,path)
                rows.append(row)
                print(f'[NAV006] {env_id} {seed} {policy} success={row["success"]} '
                    f'steps={row["steps"]} calls={row["vlm_calls"]} '
                    f'vetoes={row["vlm_action_vetoes"]}',flush=True)
    summary=summarise(rows)
    save_csv(out/'episodes.csv',rows);save_csv(out/'summary.csv',summary)
    report(out,rows,summary,a)
    if sum(x['vlm_valid'] for x in rows)==0:
        raise RuntimeError('No valid live VLM replies; report preserved at '+str(out))
    print('[COMPLETE] '+str(out),flush=True)
    print('[WARNING] Hybrid diagnostic, not image-only and not an identified causal SCM.',flush=True)
    return summary

if __name__=='__main__':main()
