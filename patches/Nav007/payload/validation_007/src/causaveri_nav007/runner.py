"""Patch 007 external RGB-grounding and image-only action-policy evaluation.

Policies:
  1. inventory_map: established symbolic baseline (public symbolic observations)
  2. rgb_only_vlm: RGB pixels + language mission + own action history ONLY
  3. hybrid_reference: prior Patch006 RGB verifier + symbolic map (optional)

Grounding audit compares two fresh VLM predictions (full annotated RGB and
front-cell crop). Symbolic labels are NEVER passed to those predictions; they
are used solely to score accuracy after the replies are saved.
"""
from __future__ import annotations
import argparse,csv,json,math,time
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np

from causaveri_nav005.inventory import InventoryBeliefMap, InventoryPlanner
from causaveri_nav006.integration import FRONT_CLASSES, render_public_rgb
from causaveri_nav006.runner import (run_episode as run_patch006_episode,
    train_outcome_ensemble)
from causaveri_nav007.vision import (
    LocalVisionClient, annotated_rgb, front_image, combined_image, image_hash, ACTION_NAMES
)

ENVS=('BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0','BabyAI-UnlockPickup-v0')


def save_json(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,default=str),encoding='utf-8')


def save_csv(path,rows):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if not rows: return
    fields=sorted(set().union(*(set(r) for r in rows)))
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)


def make_env(env_id):
    import gymnasium as gym
    import minigrid # noqa: F401 (environment registration)
    return gym.make(env_id)


def symbolic_front_label(obs):
    a=np.asarray(obs['image']);n=a.shape[0]
    return FRONT_CLASSES.get(int(a[n//2,n-2,0]),'unknown')


def collect_audit_samples(env_ids,seeds,start,steps,max_images,output,env_factory=make_env,rgb_fn=render_public_rgb):
    """Collect public RGB using a successful symbolic planner, before any VLM calls.

    No VLM predictions are used to choose frames. Candidate selection is
    deterministic, capped per class and done before inference.
    """
    pool=[];candidate_count=Counter()
    for eid in env_ids:
        for seed in range(start,start+seeds):
            env=env_factory(eid)
            try:
                obs,_=env.reset(seed=seed)
                belief=InventoryBeliefMap();policy=InventoryPlanner()
                for t in range(steps):
                    belief.observe(obs['image'],obs['direction'])
                    label=symbolic_front_label(obs)
                    rgb=np.asarray(rgb_fn(env,obs),dtype=np.uint8)
                    candidate_count[label]+=1
                    pool.append({'environment':eid,'seed':seed,'step':t,
                                 'mission':str(obs.get('mission','')),
                                 'reference':label,'rgb':rgb.copy()})
                    action,reason=policy.act(belief,obs.get('mission',''))
                    if reason.startswith('deadlock') or reason=='goal_stance_without_environment_success':break
                    obs,reward,term,trunc,_=env.step(int(action));belief.on_action(action)
                    if term or trunc:break
            finally:env.close()
    # Balanced round-robin on labels, in deterministic input order.
    categories=sorted({r['reference'] for r in pool})
    groups={c:[r for r in pool if r['reference']==c] for c in categories}
    selected=[];idx=0
    while len(selected)<max_images and any(groups.values()):
        key=categories[idx%len(categories)];idx+=1
        if groups[key]:selected.append(groups[key].pop(0))
    return selected,dict(candidate_count)


def run_grounding_audit(client,samples,out):
    rows=[];out=Path(out);out.mkdir(parents=True,exist_ok=True)
    raw=out/'images';raw.mkdir(exist_ok=True)
    for i,s in enumerate(samples):
        name=f'{i:03d}_{s["environment"]}_{s["seed"]}_{s["step"]}'
        rgb=s['rgb']
        annotated_rgb(rgb).save(raw/(name+'_full.png'))
        front_image(rgb).save(raw/(name+'_front.png'))
        combined_image(rgb).save(raw/(name+'_composite.png'))
        entries=[]
        for variant in ('full','crop'):
            res=client.classify_front(rgb,s['mission'],variant)
            row={'case':i,'environment':s['environment'],'seed':s['seed'],
                'step':s['step'],'front_reference':s['reference'],
                'variant':variant,'prediction':res['front_type'],
                'valid':int(bool(res['valid'])),
                'match':int(res['valid'] and res['front_type']==s['reference']),
                'latency_seconds':res['latency_seconds'],
                'transport_error':res.get('transport_error'),
                'parse_error':res.get('parse_error'),
                'image_base':name}
            rows.append(row)
            entries.append({'variant':variant,'raw_response':res.get('raw'),
                'transport_error':res.get('transport_error'),
                'parse_error':res.get('parse_error')})
        save_json(out/'responses'/f'{name}.json',{'reference':s['reference'],
                  'model_responses':entries})
        print('[GROUND] case={} ref={} full={} crop={}'.format(i,s['reference'],
              rows[-2]['prediction'],rows[-1]['prediction']),flush=True)
    save_csv(out/'grounding.csv',rows)
    metrics=[]
    for variant in ('full','crop'):
        subset=[r for r in rows if r['variant']==variant]
        metrics.append({'variant':variant,'n':len(subset),'valid':sum(x['valid'] for x in subset),
                        'correct':sum(x['match'] for x in subset),
                        'accuracy_all_queries':sum(x['match'] for x in subset)/len(subset) if subset else None})
    save_json(out/'grounding_summary.json',metrics)
    per_class=[]
    for variant in ('full','crop'):
        for reference in sorted({r['front_reference'] for r in rows}):
            subset=[r for r in rows if r['variant']==variant and r['front_reference']==reference]
            per_class.append({'variant':variant,'reference':reference,'n':len(subset),
               'correct':sum(r['match'] for r in subset),
               'accuracy':sum(r['match'] for r in subset)/len(subset) if subset else None})
    save_csv(out/'per_class_accuracy.csv',per_class)
    paired=[]
    cases=sorted({r['case'] for r in rows})
    for case in cases:
        entries={r['variant']:r for r in rows if r['case']==case}
        if set(entries)=={'full','crop'}:
            paired.append({'case':case,'reference':entries['full']['front_reference'],
               'full_correct':entries['full']['match'],'crop_correct':entries['crop']['match'],
               'crop_minus_full':entries['crop']['match']-entries['full']['match']})
    save_csv(out/'paired_grounding.csv',paired)
    return rows,metrics


def run_rgb_only(env_id,seed,client,out,step_cap=90,max_calls=35,
                 env_factory=make_env,rgb_fn=render_public_rgb):
    """Strict observation firewall: NO symbolic grid, pose or direction in policy.

    env.step and public renderer naturally operate on the game's observation;
    only rendered RGB and the text mission enter decide_action(). Privileged
    agent positions are consulted *after* action selection for evaluator only.
    """
    env=env_factory(env_id)
    trace=[];history=[];prev_hash=None;stale=0;total=0.0
    started=time.monotonic();success=0;terminated=False;truncated=False;budget=False
    invalid=0;transport=0;blocked=0;calls=0;fallback_turns=0;no_visual=False
    try:
        obs,_=env.reset(seed=int(seed))
        native_cap=getattr(env.unwrapped,'max_steps',None)
        out=Path(out);(out/'images').mkdir(parents=True,exist_ok=True)
        for t in range(int(step_cap)):
            if calls>=max_calls:
                budget=True;break
            rgb=np.asarray(rgb_fn(env,obs),dtype=np.uint8)
            vhash=image_hash(rgb)
            unchanged=prev_hash==vhash if prev_hash is not None else False
            stale=stale+1 if unchanged else 0
            # Input firewall. Only RGB, mission, and own action history.
            result=client.decide_action(rgb,str(obs.get('mission','')),history)
            calls+=1
            if result['transport_error']:transport+=1
            if not result.get('valid'):invalid+=1
            action=result['action'] if result.get('valid') else 0
            reason=result.get('reason') or ('unparseable_rotate_left' if not result.get('valid') else '')
            rescue=False
            if stale>=3 and action==2:
                # Recovery depends on RGB pixel equality and own history only.
                action=1 if (fallback_turns%2) else 0
                fallback_turns+=1;rescue=True
            old_pos=tuple(int(v) for v in env.unwrapped.agent_pos) # scoring ONLY
            new_obs,reward,terminated,truncated,_=env.step(int(action))
            new_pos=tuple(int(v) for v in env.unwrapped.agent_pos) # scoring ONLY
            is_blocked=action==2 and old_pos==new_pos
            blocked+=int(is_blocked);total+=float(reward)
            if t<6 or t%10==0:
                combined_image(rgb).save(out/'images'/f'step_{t:03d}.png')
            trace.append({'step':t,'action':int(action),'action_name':ACTION_NAMES[int(action)],
              'model_action':result.get('action'),'reason':reason,
              'raw_response':result.get('raw'),'response_valid':bool(result.get('valid')),
              'parse_error':result.get('parse_error'),'transport_error':result.get('transport_error'),
              'visual_hash':vhash,'visual_unchanged':unchanged,'rescue_turn':rescue,
              'scoring_only_old_pos':old_pos,'scoring_only_new_pos':new_pos,
              'blocked_forward':bool(is_blocked),'reward':float(reward)})
            history.append({'action':ACTION_NAMES[int(action)],
                 'visual_changed_since_last':not unchanged,
                 'last_forward_blocked_from_pixels':'unknown'})
            history=history[-10:]
            prev_hash=vhash;obs=new_obs
            if terminated or truncated:
                success=int(bool(terminated and float(reward)>0));break
        summary={'environment':env_id,'seed':int(seed),'policy':'rgb_only_vlm',
          'success':success,'steps':len(trace),'reward':total,
          'vlm_calls':calls,'vlm_invalid':invalid,'vlm_transport_errors':transport,
          'blocked_forward':blocked,'rescue_turns':fallback_turns,
          'native_step_cap':native_cap,'truncated':bool(truncated),
          'terminated':bool(terminated),'call_budget_exhausted':budget,
          'runtime_seconds':round(time.monotonic()-started,3),
          'observation_used_for_decision':'rendered_public_RGB + mission + own action history',
          'symbolic_input_to_decision':False,'privileged_pose_input_to_decision':False}
        save_json(out/'trace.json',{'summary':summary,'trajectory':trace})
        return summary
    finally:
        env.close()


class HybridFrontAdapter:
    """Use improved cropped RGB classifier in old hybrid controller."""
    def __init__(self,client):self.client=client
    def recognize_front(self,rgb,mission):
        return self.client.classify_front(rgb,mission,'crop')


def experiment_summary(rows):
    groups=defaultdict(list)
    for r in rows:groups[(r['environment'],r['policy'])].append(r)
    output=[]
    for (env,policy),records in sorted(groups.items()):
        n=len(records)
        output.append({'environment':env,'policy':policy,'n':n,
            'success_rate':round(sum(int(r['success']) for r in records)/n,5),
            'mean_steps':round(sum(float(r['steps']) for r in records)/n,3),
            'mean_runtime_seconds':round(sum(float(r.get('runtime_seconds',0)) for r in records)/n,3),
            'total_vlm_calls':sum(int(r.get('vlm_calls',0)) for r in records)})
    return output


def write_report(out,grounding,summary,rows,source_count,args):
    lines=['# CausaVeri-Agent — Patch 007 Visual Grounding and RGB Decision Diagnostic','',
      '**Exploratory engineering evaluation only. Not submission-ready.**','',
      '## Grounding accuracy (a fresh full-image and front-crop query per selected image)','',
      '| Input | N | Parsed | Correct | Exact agreement (all queries) |',
      '|---|---:|---:|---:|---:|']
    for g in grounding:
        acc=f'{g["accuracy_all_queries"]:.1%}' if g['accuracy_all_queries'] is not None else 'N/A'
        lines.append(f'| {g["variant"]} | {g["n"]} | {g["valid"]} | {g["correct"]} | {acc} |')
    lines+=['','Sampling candidate counts (before VLM inference): '+json.dumps(source_count,sort_keys=True),
      '', '## Matched external policy pilot','',
      '| Environment | Policy | N | Success | Mean steps | VLM calls |',
      '|---|---|---:|---:|---:|---:|']
    for item in summary:
        lines.append(f'| {item["environment"]} | {item["policy"]} | {item["n"]} | '
          f'{item["success_rate"]:.1%} | {item["mean_steps"]:.1f} | {item["total_vlm_calls"]} |')
    lines+=['','## Interpretation and limitations','',
      '- **inventory_map** is a structured-observation navigation control, not an image-based AI.',
      '- **hybrid_symbolic_plus_rgb_verifier** uses a public symbolic planner and cropped-RGB VLM verifier; it is not image-only.',
      '- **rgb_only_vlm** receives only public rendered RGB, mission and its own action history. '
        'It includes an explicit pixel-repetition recovery heuristic, which is logged; it is not a pure VLM policy.',
      '- The full/crop comparison uses the same underlying RGB view, and symbolic ground truth only for offline scoring. '
        'The front-cell crop assumes the documented standard MiniGrid egocentric orientation and must be checked using saved PNGs.',
      '- The selected grounding cases are deterministic round-robin by reference class, not a natural test distribution. '
        'Report class-conditional results and an unbalanced evaluation before publication.',
      '- MiniGrid RGB was rendered from public symbolic partial observations by the environment adapter; '
        'this is an RGB input experiment, not a real-camera benchmark.',
      '- No causal graph identification, intervention shift, calibrated epistemic uncertainty, '
        'or strong published-model baseline is demonstrated in Patch 007.',
      '- Do not infer a research performance advantage from the small diagnostic sample.','',
      f'Run configuration: {json.dumps(vars(args),sort_keys=True)}','']
    (out/'NAV007_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    save_json(out/'NAV007_STATUS.json',{
      'software_patch_executed':True,'ready_for_submission':False,
      'grounding_pair_tested':True,'rgb_only_action_arm_attempted':True,
      'symbolic_in_rgb_decision':False,
      'structural_causal_identification':False,'heldout_mechanism_shift':False,
      'hybrid_symbolic_verifier_attempted':not args.skip_hybrid,
      'published_baseline_comparisons':False,'n_grounding_pairs':grounding[0]['n'] if grounding else 0,
      'grounding':grounding,'policies':summary,
      'warning':'Pilot, not evidence of a causal effect or Q1 readiness.'})


def main(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',required=True)
    ap.add_argument('--seeds',type=int,default=1)
    ap.add_argument('--audit-seeds',type=int,default=2)
    ap.add_argument('--train-episodes',type=int,default=12)
    ap.add_argument('--hybrid-vlm-max-calls',type=int,default=7)
    ap.add_argument('--vlm-every',type=int,default=6)
    ap.add_argument('--skip-hybrid',action='store_true')
    ap.add_argument('--audit-max',type=int,default=12)
    ap.add_argument('--steps',type=int,default=100)
    ap.add_argument('--vlm-max-calls',type=int,default=25)
    ap.add_argument('--seed-start',type=int,default=97000)
    ap.add_argument('--server-url',default='http://127.0.0.1:18888/v1/chat/completions')
    ap.add_argument('--skip-image-policy',action='store_true',help='Only run grounding audit and symbolic control')
    ap.add_argument('--env-ids',nargs='*',default=list(ENVS))
    args=ap.parse_args(argv)
    if min(args.seeds,args.audit_seeds,args.audit_max,args.steps,args.vlm_max_calls,
           args.train_episodes,args.hybrid_vlm_max_calls,args.vlm_every)<1:
        ap.error('Positive experiment sizes required')
    if not(96000<=args.seed_start<=99800) or args.seed_start+args.seeds+args.audit_seeds>99999:
        ap.error('Use a held-out evaluation seed start in 96000..99900')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    vlm=LocalVisionClient(args.server_url)
    print(f'[VLM] {vlm.model}',flush=True)
    # Audit collection uses different held-out seeds than live policy evaluation.
    audit_start=args.seed_start+args.seeds+100
    samples,source_count=collect_audit_samples(args.env_ids,args.audit_seeds,
         audit_start,args.steps,args.audit_max,out/'audit')
    if not samples:raise RuntimeError('No RGB audit samples collected')
    print(f'[AUDIT] Selected {len(samples)} cases, observed classes={source_count}',flush=True)
    grounding,groundsummary=run_grounding_audit(vlm,samples,out/'audit')
    rows=[]
    hybrid_model=None
    if not args.skip_hybrid:
        print('[HYBRID] Training action-outcome ensemble with separate seeds ...',flush=True)
        hybrid_model=train_outcome_ensemble(args.env_ids,max(3,args.train_episodes),members=3)
    for eid in args.env_ids:
        for seed in range(args.seed_start,args.seed_start+args.seeds):
            symtrace=out/'symbolic_traces'/f'{eid}_{seed}.json'
            base=run_patch006_episode(eid,seed,'inventory_map',model=None,
                     vlm=None,step_cap=args.steps,trace_path=symtrace)
            rows.append(base)
            if hybrid_model is not None:
                ht=out/'hybrid_traces'/f'{eid}_{seed}.json'
                hybrid=run_patch006_episode(eid,seed,'outcome_ensemble_vlm',
                      model=hybrid_model,vlm=HybridFrontAdapter(vlm),
                      step_cap=args.steps,vlm_every=args.vlm_every,
                      vlm_max_calls=args.hybrid_vlm_max_calls,trace_path=ht)
                hybrid['policy']='hybrid_symbolic_plus_rgb_verifier'
                rows.append(hybrid)
                print(f'[HYBRID] {eid} seed={seed} success={hybrid["success"]} '
                      f'steps={hybrid["steps"]} calls={hybrid["vlm_calls"]}',flush=True)
            print(f'[SYMBOLIC] {eid} seed={seed} success={base["success"]} steps={base["steps"]}',flush=True)
            if not args.skip_image_policy:
                image_out=out/'rgb_only'/f'{eid}_{seed}'
                rgb=run_rgb_only(eid,seed,vlm,image_out,args.steps,args.vlm_max_calls)
                rows.append(rgb)
                print(f'[RGB-ONLY] {eid} seed={seed} success={rgb["success"]} '
                      f'steps={rgb["steps"]} calls={rgb["vlm_calls"]}',flush=True)
    summ=experiment_summary(rows)
    save_csv(out/'episodes.csv',rows);save_csv(out/'summary.csv',summ)
    write_report(out,groundsummary,summ,rows,source_count,args)
    if not any(x.get('valid') for x in grounding):
        raise RuntimeError('No valid VLM grounding answers; logs preserved; do not claim passing validation')
    print('[DONE] '+str(out/'NAV007_REPORT.md'),flush=True)
    print('[LIMITATION] This does not validate causal identification or publication readiness.',flush=True)

if __name__=='__main__':main()
