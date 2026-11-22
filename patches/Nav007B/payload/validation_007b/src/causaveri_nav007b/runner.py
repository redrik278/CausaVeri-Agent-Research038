"""Patch 007B: held-out RGB decoding + navigation + paired VLM audit.

Policies are separated by observation input. No symbolic/privileged evaluation
labels enter the image-driven policy. Training uses PUBLIC symbolic labels from
separate MiniGrid training seeds to supervise RGB tile templates.
"""
from __future__ import annotations
import argparse,csv,json,time
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np

from causaveri_nav005.inventory import InventoryBeliefMap, InventoryPlanner
from causaveri_nav006.integration import render_public_rgb, FRONT_CLASSES
from causaveri_nav007.runner import (make_env, collect_audit_samples,
    run_grounding_audit, run_rgb_only, save_csv,save_json,experiment_summary)
from causaveri_nav007.vision import LocalVisionClient
from causaveri_nav007b.tiles import TileTemplateModel

DEFAULT_ENVS=['BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0','BabyAI-UnlockPickup-v0']


def fit_decoder(envs,seed_start,episodes,steps=95):
    m=TileTemplateModel()
    print('[TRAIN] Supervised RGB tile templates from disjoint PUBLIC train observations',flush=True)
    for env_id in envs:
        for seed in range(seed_start,seed_start+episodes):
            env=make_env(env_id)
            try:
                obs,_=env.reset(seed=seed)
                belief=InventoryBeliefMap();planner=InventoryPlanner()
                rng=np.random.default_rng(seed+71)
                for t in range(steps):
                    rgb=render_public_rgb(env,obs)
                    # Public symbolic labels allowed ONLY in training.
                    m.add_training_frame(rgb,obs['image'])
                    belief.observe(obs['image'],obs['direction'])
                    if t%4==0:
                        action=int(rng.choice([0,1,2,3,4,5]))
                    else:
                        action,reason=planner.act(belief,obs['mission'])
                        if str(reason).startswith('deadlock'):
                            action=int(rng.choice([0,1,2]))
                    obs,reward,term,trunc,_=env.step(int(action))
                    belief.on_action(action)
                    if term or trunc:break
            finally:env.close()
    return m.finalize()


def compare_rgb_decoder(m,envs,seed_start,seeds,steps,out):
    """Held-out reference is used only for offline scoring, never decisions."""
    records=[]
    for env_id in envs:
        for seed in range(seed_start,seed_start+seeds):
            env=make_env(env_id)
            try:
                obs,_=env.reset(seed=seed)
                belief=InventoryBeliefMap();planner=InventoryPlanner()
                for t in range(steps):
                    rgb=render_public_rgb(env,obs)
                    pred=m.decode(rgb)
                    ref=np.asarray(obs['image'])
                    matched=(pred.image==ref).all(axis=2)
                    # The reference array is not fed back into inference.
                    records.append({'environment':env_id,'seed':seed,'step':t,
                        'tile_exact_rate':round(float(matched.mean()),6),
                        'front_correct':int(bool(matched[3,5])),
                        'front_reference':FRONT_CLASSES.get(int(ref[3,5,0]),'unknown'),
                        'front_prediction':FRONT_CLASSES.get(int(pred.image[3,5,0]),'unknown'),
                        'front_seen_exact_in_training':int(pred.front_exact),
                        'front_matching_margin':round(pred.front_margin,5)})
                    belief.observe(obs['image'],obs['direction'])
                    action,reason=planner.act(belief,obs['mission'])
                    if str(reason).startswith('deadlock'):break
                    obs,rew,done,truncated,_=env.step(int(action));belief.on_action(action)
                    if done or truncated:break
            finally:env.close()
    save_csv(out/'rgb_tile_generalization.csv',records)
    return {'n_frames':len(records),'front_type_correct':sum(int(r['front_reference']==r['front_prediction']) for r in records),
            'front_full_triplet_correct':sum(r['front_correct'] for r in records),
            'mean_tile_triplet_accuracy':round(float(np.mean([r['tile_exact_rate'] for r in records])),5) if records else None}


def run_rgb_template(env_id,seed,m,output,max_steps):
    """Strict RGB-only navigation: no symbolic grid, pose or direction at test-time.

    Direction starts in an arbitrary local reference frame; its updates come
    exclusively from the agent's own issued turning actions.
    """
    env=make_env(env_id);out=Path(output);out.mkdir(parents=True,exist_ok=True)
    belief=InventoryBeliefMap();policy=InventoryPlanner()
    traces=[];start=time.monotonic();steps=0;success=0;done=False;trunc=False
    try:
        obs,_=env.reset(seed=seed)
        mission=str(obs.get('mission',''))
        for t in range(max_steps):
            rgb=render_public_rgb(env,obs)
            decoded=m.decode(rgb)
            # No obs['image'], obs['direction'], agent_pos or env.unwrapped fields
            # enter this decision branch. Those are reserved for post-hoc scoring.
            belief.observe(decoded.image,belief.direction)
            action,reason=policy.act(belief,mission)
            reason=str(reason)
            if reason.startswith('deadlock') or reason=='goal_stance_without_environment_success':
                traces.append({'step':t,'action':None,'reason':reason,'deadlock':True,
                               'front_exact':decoded.front_exact,'uncertain_tiles':decoded.uncertain_tiles})
                break
            old_pos=tuple(int(x) for x in env.unwrapped.agent_pos) # OFFLINE scoring only
            newobs,reward,done,trunc,_=env.step(int(action))
            new_pos=tuple(int(x) for x in env.unwrapped.agent_pos) # OFFLINE scoring only
            # IMPORTANT: position and reference are never passed into belief,
            # decoder, planner or policy. Diagnostic trace only.
            traces.append({'step':t,'action':int(action),'reason':reason,
                           'front_exact':decoded.front_exact,
                           'front_matching_margin':decoded.front_margin,
                           'uncertain_tiles':decoded.uncertain_tiles,
                           'blocked_forward_scoring_only':bool(action==2 and old_pos==new_pos),
                           'reward':float(reward)})
            belief.on_action(action)
            obs=newobs;steps+=1
            if done or trunc:
                success=int(bool(done and float(reward)>0));break
        summary={'environment':env_id,'seed':seed,'policy':'trained_rgb_tile_planner',
                 'success':success,'steps':steps,'truncated':int(trunc),'terminated':int(done),
                 'deadlock':int(any(r.get('deadlock') for r in traces)),
                 'blocked_forward':sum(int(t.get('blocked_forward_scoring_only',False)) for t in traces),
                 'vlm_calls':0,'runtime_seconds':round(time.monotonic()-start,3),
                 'observation_used_for_decision':'rendered RGB + mission + own action history',
                 'symbolic_input_at_test':False,'training_uses_public_symbolic_labels':True}
        save_json(out/'trace.json',{'summary':summary,'trajectory':traces})
        return summary
    finally:env.close()


def run_symbolic(env_id,seed,output,max_steps):
    env=make_env(env_id);out=Path(output);out.mkdir(parents=True,exist_ok=True)
    belief=InventoryBeliefMap();policy=InventoryPlanner();records=[]
    t0=time.monotonic();steps=0;success=0;trunc=False;done=False
    try:
        obs,_=env.reset(seed=seed)
        for t in range(max_steps):
            belief.observe(obs['image'],obs['direction'])
            act,reason=policy.act(belief,obs['mission'])
            if str(reason).startswith('deadlock') or reason=='goal_stance_without_environment_success':break
            obs,rew,done,trunc,_=env.step(int(act));belief.on_action(act);steps+=1
            records.append({'step':t,'action':int(act),'reason':str(reason)})
            if done or trunc:
                success=int(bool(done and float(rew)>0));break
        summ={'environment':env_id,'seed':seed,'policy':'symbolic_inventory_map',
              'success':success,'steps':steps,'vlm_calls':0,'truncated':int(trunc),
              'runtime_seconds':round(time.monotonic()-t0,3)}
        save_json(out/'trace.json',{'summary':summ,'trajectory':records})
        return summ
    finally:env.close()


def make_report(out,args,templates,decoding,grounding,summ):
    lines=['# CausaVeri-Agent — Patch 007B: Visual Decode and Stateful RGB Planning','',
      '**Engineering diagnostic. Not evidence of a novel causal algorithm or journal readiness.**','',
      '## RGB tile decoder','',
      'Supervised on public MiniGrid symbolic observations from **disjoint training seeds**. '
      'Test-time planning consumes only rendered RGB pixels, task text and its own executed actions. '
      'The decoder is renderer-specific and **is not an LLM or a trained causal graph**.','',
      f'- Training frames: {templates["training_frames"]}',
      f'- Unique sprite templates: {templates["unique_templates"]}',
      f'- Ambiguous sprite hashes: {templates["ambiguous_sprite_hashes"]}',
      f'- Held-out frames checked: {decoding["n_frames"]}',
      f'- Exact (type/color/state) front cell: {decoding["front_full_triplet_correct"]}/{decoding["n_frames"]}',
      f'- Matching front object class: {decoding["front_type_correct"]}/{decoding["n_frames"]}',
      f'- Mean per-frame tile-triplet accuracy: {decoding["mean_tile_triplet_accuracy"]}',
      '', '## Independent Qwen VLM visual-grounding audit','',
      '| Input | N | Correct | Exact agreement |','|---|---:|---:|---:|']
    for g in grounding:
        acc=g['accuracy_all_queries']
        lines.append(f'| {g["variant"]} | {g["n"]} | {g["correct"]} | {acc:.1%} |')
    lines+=['','## Paired policy pilot','',
       '| Environment | Policy | N | Success | Mean steps | VLM calls |',
       '|---|---|---:|---:|---:|---:|']
    for x in summ:
        lines.append(f'| {x["environment"]} | {x["policy"]} | {x["n"]} | '
                     f'{x["success_rate"]:.1%} | {x["mean_steps"]:.1f} | {x["total_vlm_calls"]} |')
    lines+=['','## Scientific restrictions','',
      '- The MiniGrid RGB renderer itself constructs pixels from public symbolic observations; the policy sees only pixels. This is not a natural-image vision benchmark.',
      '- The RGB decoder is supervised using **public symbolic training labels**, while the symbolic baseline uses public symbolic labels at test time. Do not conflate them.',
      '- The separate VLM classification audit is not the source of the RGB planner\'s state; it measures Qwen visual agreement.',
      '- Training and evaluation seeds are disjoint, but the small pilot is not sufficient for model-selection or publication claims.',
      '- RGB tile-template margins are uncalibrated diagnostic scores, not probabilities.',
      '- If test-time RGB contains an unseen sprite or illumination condition, classification may fail; failures are logged.',
      '- No identified structural causal model or interventional advantage is demonstrated.',
      '- The VLM-only action baseline from Patch 007 is not directly comparable because its budget/seed conditions differ.',
      '',f'Configuration: {json.dumps(vars(args),sort_keys=True)}','']
    (out/'NAV007B_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    save_json(out/'NAV007B_STATUS.json',{
      'status':'exploratory_rgb_training_and_planning','ready_for_submission':False,
      'rgb_only_policy_with_supervised_training_labels':True,
      'test_time_symbolic_to_rgb_policy':False,
      'vlm_grounding_audit':True,'vlm_action_planning_validated':False,
      'structural_causal_identification':False,'heldout_intervention_generalization':False,
      'published_baselines':False,'training':templates,'test_rgb_accuracy':decoding,
      'grounding':grounding,'policies':summ})


def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True)
    p.add_argument('--train-episodes',type=int,default=25)
    p.add_argument('--seeds',type=int,default=4)
    p.add_argument('--audit-seeds',type=int,default=3)
    p.add_argument('--audit-max',type=int,default=16)
    p.add_argument('--steps',type=int,default=120)
    p.add_argument('--seed-start',type=int,default=98000)
    p.add_argument('--train-seed-start',type=int,default=53000)
    p.add_argument('--server-url',default='http://127.0.0.1:18888/v1/chat/completions')
    p.add_argument('--env-ids',nargs='*',default=list(DEFAULT_ENVS))
    args=p.parse_args(argv)
    if min(args.train_episodes,args.seeds,args.audit_seeds,args.audit_max,args.steps)<1:p.error('Positive run sizes required')
    if args.seed_start+args.seeds+args.audit_seeds+100>99999:p.error('Seed ranges exceed supported pilot limit')
    if set(range(args.train_seed_start,args.train_seed_start+args.train_episodes)) & set(range(args.seed_start,args.seed_start+args.seeds+args.audit_seeds+200)):
        p.error('Train and test seeds overlap')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    client=LocalVisionClient(args.server_url)
    model=fit_decoder(args.env_ids,args.train_seed_start,args.train_episodes,args.steps)
    details=model.details();save_json(out/'training'/'template_diagnostics.json',details)
    print('[TRAIN] '+json.dumps(details),flush=True)
    # Episode-disjoint test of sprite generalization; labels only in post-hoc scorer.
    decode_score=compare_rgb_decoder(model,args.env_ids,args.seed_start+70,args.seeds,args.steps,out/'audit')
    print('[DECODE] '+json.dumps(decode_score),flush=True)
    # Qwen independent pairs on held-out samples, no prompt fine-tuning on these labels.
    audit_start=args.seed_start+args.seeds+100
    samples,source_count=collect_audit_samples(args.env_ids,args.audit_seeds,audit_start,args.steps,args.audit_max,out/'audit')
    grounding,gsum=run_grounding_audit(client,samples,out/'audit')
    rows=[]
    for eid in args.env_ids:
        for seed in range(args.seed_start,args.seed_start+args.seeds):
            sym=run_symbolic(eid,seed,out/'symbolic_traces'/f'{eid}_{seed}',args.steps)
            rgb=run_rgb_template(eid,seed,model,out/'rgb_decoded_traces'/f'{eid}_{seed}',args.steps)
            rows.extend((sym,rgb))
            print('[MATCHED] {} seed={} symbolic={}/{} RGB={}/{}'.format(eid,seed,
                  sym['success'],sym['steps'],rgb['success'],rgb['steps']),flush=True)
    summ=experiment_summary(rows)
    save_csv(out/'episodes.csv',rows);save_csv(out/'summary.csv',summ)
    make_report(out,args,details,decode_score,gsum,summ)
    print('[COMPLETE] '+str(out/'NAV007B_REPORT.md'),flush=True)
    print('[CAUTION] This is a renderer-specific RGB planner baseline, not causal identification.',flush=True)

if __name__=='__main__':main()
