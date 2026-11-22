"""Native MiniGrid/BabyAI independent-seed evaluation; unchanged existing physics.

All planner arms share public start pose, fixed route map and navigation access.
Visual variants replace only front-door outcome recognition with RGB predictions,
not geometric localization, and never silently switch to privileged ground truth.
"""
from __future__ import annotations
import copy,json,math,random
from collections import defaultdict
from pathlib import Path
from statistics import mean
from .model import GATES
from .eval import train_models,paired_summary,aggregate_paired,dump_csv
from .vision import observe_front,resolve_rgb_outcome,decision_control

ARMS=('guarded','generic20','generic8','frozen','heuristic')
RGB_ARMS=('rgb_guarded','rgb_generic20','rgb_frozen','rgb_qwen_guarded')


def _deps():
    try:
        from causaveri_finalval import world
        from causaveri_finalval.agents import odometry,opened_by_observation
        from causaveri_pathb.mechanism import select_gate
    except ImportError as exc:
        raise RuntimeError('Existing validation_021 and validation_pathb source are required: '+str(exc)) from exc
    return world,odometry,opened_by_observation,select_gate


def _navigation(w,geom,pos,goal,opened,odometry):
    try:actions=geom.path(pos,goal,opened)
    except RuntimeError:return pos,False
    for action in actions:
        if w.done:return pos,False
        w.step(action);pos=odometry(pos,action,geom,opened)
    return pos,not w.done


def choose(model,geom,w,pos,opened,attempts,first,last,select_gate,heuristic=False):
    paths={}
    for gate in GATES:
        try:
            paths[gate]=len(geom.path(pos,geom.stance[gate],opened))+len(
                geom.finish_path(geom.stance[gate],opened|{gate},w.babyai))
        except RuntimeError:paths[gate]=math.inf
    if heuristic:
        scores={g:paths[g]+(0 if attempts[g]<(3 if g=='short' else 2) else 15) for g in GATES}
        g=min(GATES,key=lambda g:(scores[g],g!='short'))
        return g,'toggle'
    proposal=select_gate(model,paths,attempts,first,last,w.steps)
    return proposal.gate,proposal.action


def run_episode(engine,seed,geom,profile,budget,arm,pretrained,babyai=False,paint=False,
                decoder=None,variant='original',client=None,qwen_calls_limit=4):
    world,odometry,recognize,select_gate=_deps()
    source={'guarded':'guarded','generic20':'generic20','generic8':'generic8',
            'frozen':'guarded','rgb_guarded':'guarded','rgb_generic20':'generic20',
            'rgb_frozen':'guarded','rgb_qwen_guarded':'guarded'}
    model=copy.deepcopy(pretrained[source[arm]]) if arm in source else None
    if model is not None and arm in ('frozen','rgb_frozen'):model.frozen=True
    vision=arm.startswith('rgb_')
    if vision and decoder is None:raise ValueError('RGB integration requires real trained RGB decoder')
    if arm=='rgb_qwen_guarded' and client is None:raise ValueError('Qwen arm requires a real Qwen client')
    w=world.make_world(engine,seed,geom,profile,budget,babyai,paint)
    pos=geom.start;opened=set();attempts={g:0 for g in GATES}
    first={g:None for g in GATES};last={g:None for g in GATES};prev=None
    missed=0;incorrect=0;observed=0;qcalls=0;q_accepted=0;q_changed=0
    trace=[];waits=0;switches=0;decision_count=0
    try:
        for _ in range(budget):
            if w.done:break
            if opened:
                try:finish=geom.finish_path(pos,opened,babyai)
                except RuntimeError:break
                for act in finish:
                    if w.done:break
                    w.step(act);pos=odometry(pos,act,geom,opened)
                break
            gate,action=choose(model,geom,w,pos,opened,attempts,first,last,select_gate,arm=='heuristic')
            decision_count+=1
            if prev is not None and gate!=prev:switches+=1
            prev=gate
            if pos!=geom.stance[gate]:
                pos,ok=_navigation(w,geom,pos,geom.stance[gate],opened,odometry)
                if not ok:break
            if w.done:break
            before_visual=None;rgb=None
            if vision:before_visual,rgb,_=observe_front(w,decoder,variant)
            if arm=='rgb_qwen_guarded' and qcalls<qwen_calls_limit:
                mission=str(getattr(w.env.unwrapped,'mission','Open a door and reach the goal'))
                history=[{'action':t['action'],'result':t.get('feedback','not_available')} for t in trace[-8:]]
                try:
                    reply=client.decide_action(rgb,mission,history)
                    qcalls+=1
                    chosen,used=decision_control(reply,fallback=5 if action=='toggle' else 6)
                    if used:
                        q_accepted+=1
                        q_changed+=int(chosen!=(5 if action=='toggle' else 6))
                        action='toggle' if chosen==5 else 'wait'
                except Exception as exc:
                    qcalls+=1
                    trace.append({'qwen_error':f'{type(exc).__name__}: {exc}'[:240]})
            if action=='wait':
                w.step(6);waits+=1
                if len(trace)<80:trace.append({'step':w.steps,'gate':gate,'action':'wait'})
                continue
            # Score truth only for *post-hoc* accuracy, never substitute as feedback.
            before_native=w.public_front()
            at=attempts[gate];t=w.steps
            elapsed=None if first[gate] is None else t-first[gate]
            gap=None if last[gate] is None else t-last[gate]
            after_native=w.step(5)
            if first[gate] is None:first[gate]=t
            last[gate]=t;attempts[gate]+=1
            truth=bool(recognize(before_native,after_native))
            if vision:
                after_visual,_,_=observe_front(w,decoder,variant)
                feedback=resolve_rgb_outcome(before_visual,after_visual)
                if feedback is None:missed+=1
                else:
                    observed+=1
                    incorrect+=int(bool(feedback)!=truth)
            else:feedback=truth
            if feedback is not None:
                if model is not None:model.update(gate,at,elapsed,gap,int(feedback))
                if feedback:opened.add(gate)
            if len(trace)<80:trace.append({'step':w.steps,'gate':gate,'action':'toggle',
                'feedback':None if feedback is None else int(feedback),
                'truth_for_audit_only':int(truth)})
        if not w.verify():raise RuntimeError('native identity/verifier safety invariant failed')
        # Audit odometry after the episode; does not feed native pose to the policy.
        native_pos=tuple(int(v) for v in w.env.unwrapped.agent_pos)
        if native_pos!=pos[:2]:raise RuntimeError('public odometry diverged from native scored pose')
        return {'policy':arm,'steps':int(w.steps),'success':int(w.success),
                'waits':waits,'route_switches':switches,'toggles':sum(attempts.values()),
                'visual_confirmed_feedback':observed,'visual_missing_feedback':missed,
                'visual_wrong_feedback':incorrect,'qwen_calls':qcalls,
                'qwen_accepted_gate_actions':q_accepted,'qwen_changed_gate_actions':q_changed,
                'decision_count':decision_count,'native_verifier_violations':w.identity_violations,
                'trace':trace}
    finally:w.close()


def native_evaluation(out,training,repeats=5,seeds=10,budget=110,bootstrap=900,babyai_seeds=3):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    world,_,_,_=_deps()
    all_families=tuple(world.FAMILIES)
    primary=tuple(world.PRIMARY)
    if not set(primary).issubset(set(all_families)):raise RuntimeError('world family protocol changed')
    pretrained={r:train_models(training,r)[0] for r in range(repeats)}
    status={'completed':False,'native_engine':'minigrid','training_feedback_replayed_from_previous_phase':True,
        'fresh_test_seed_prefix':98200000,'same_public_map_and_pose_for_all_policies':True,
        'new_mechanism_families_tested':False,'policies':ARMS,
        'strict_model_class_capacity_equivalence':False,
        'same_maintained_scalar_count_guarded_vs_generic20':True,
        'native_world_physics_unmodified':True,'source':'validation_021+validation_pathb',
        'episodes':0,'matched_settings':0}
    (out/'NATIVE034_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
    rows=[];baby=[];traces={}
    for rep in range(repeats):
        for family in all_families:
            fam_ix=all_families.index(family)
            if family.startswith('paint_'):fam_ix=50
            for i in range(seeds):
                seed=98200000+rep*300000+fam_ix*3000+i*127
                geom=world.layout(seed,heldout=True)
                phys=world.profile(seed,family)
                for arm in ARMS:
                    r=run_episode('minigrid',seed,geom,phys,budget,arm,pretrained[rep],
                                  paint=family=='paint_flip')
                    trace=r.pop('trace');r.update({'repeat':rep,'family':family,'seed':seed,
                                                  'domain':'MiniGrid-native'})
                    rows.append(r)
                    if rep==0 and i==0:traces[family+'/'+arm]=trace
        for i in range(babyai_seeds):
            seed=99200000+rep*300000+i*131
            family=primary[i%len(primary)]
            geom=world.layout(seed,heldout=True);phys=world.profile(seed,family)
            for arm in ARMS:
                r=run_episode('minigrid',seed,geom,phys,budget,arm,pretrained[rep],babyai=True)
                r.pop('trace');r.update({'repeat':rep,'family':family,'seed':seed,
                                        'domain':'BabyAI-modified-native'})
                baby.append(r)
        print(f'[034/NATIVE] Repeat {rep+1}/{repeats} completed',flush=True)
    paired=paired_summary(rows,ARMS,budget)
    paired_baby=paired_summary(baby,ARMS,budget)
    stats=aggregate_paired(paired,primary,ARMS,bootstrap)
    stats_baby=aggregate_paired(paired_baby,primary,ARMS,bootstrap)
    paint=defaultdict(dict)
    for r in rows:
        if r['family'].startswith('paint_'):
            paint[(r['repeat'],r['seed'],r['policy'])][r['family']]=(r['success'],r['steps'])
    paint_valid=bool(paint) and all(set(p)=={'paint_original','paint_flip'} and
                  p['paint_original']==p['paint_flip'] for p in paint.values())
    dump_csv(out/'NATIVE034_EPISODES.csv',rows)
    dump_csv(out/'BABYAI034_EPISODES.csv',baby)
    dump_csv(out/'PAIRED_NATIVE034.csv',paired)
    dump_csv(out/'PAIRED_BABYAI034.csv',paired_baby)
    (out/'TRACE034_SAMPLE.json').write_text(json.dumps(traces,indent=2)+'\n',encoding='utf8')
    status.update({'completed':True,'episodes':len(rows),'babyai_episodes':len(baby),
                   'matched_settings':len(paired),'paint_control_preserved':paint_valid,
                   'mini':stats,'babyai':stats_baby})
    (out/'NATIVE034_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
    lines=['# Stage 034 — Native mechanism-and-fairness tests','',
           f'- MiniGrid native episodes: {len(rows)}; modified BabyAI episodes: {len(baby)}.',
           '- Models have 20 matched trainable float states per two-route policy, not identical function classes.',
           '- The third 8-parameter logistic control is a stronger continuity reference.',
           '- A frozen copy of the guarded model isolates online updating under the same planner.',
           f'- Paint-only negative-control invariant: **{paint_valid}**.',
           '- Training consists of immutable prior Phase2 public intervention records. Test seeds are new.',
           '- Prior development already exposed these mechanism families; DO NOT claim novel held-out families.',
           '','## Primary new held-out-instance comparisons','',
           '| Guarded minus comparator | Cost (negative better) | 95% exploratory repeat interval | Success difference |',
           '|---|---:|---|---:|']
    for arm,item in stats['comparisons'].items():
        cost=item['cost_delta'];succ=item['success_delta']
        lines.append(f'| {arm} | {cost["mean"]:+.3f} | {cost["repeat_cluster_ci95"]} | {succ["mean"]:+.3f} |')
    lines+=['','## Validity warnings','',
        '- Both planners have access to known public layout and initial pose; PPO is not matched here.',
        '- Use a new simulator and held-out mechanism definitions for independent generalization evidence.',
        '- Statistical intervals resample five repeat clusters, not every correlated episode independently.',
        '- No claim of identified SCM or fully autonomous multimodal intelligence.','']
    (out/'NATIVE034_REPORT.md').write_text('\n'.join(lines),encoding='utf8')
    return status,pretrained
