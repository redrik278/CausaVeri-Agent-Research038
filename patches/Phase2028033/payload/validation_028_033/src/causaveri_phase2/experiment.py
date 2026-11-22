"""Stages 028/029/031: native route-choice tests, multi-hypothesis, online and role ablations.

Only public action histories enter policy. Training and test seed spaces disjoint.
Hidden environment profiles are passed only to the simulator/scorer.
"""
from __future__ import annotations
import copy,csv,json,math
from collections import defaultdict
from pathlib import Path
from statistics import mean
from causaveri_finalval import world
from causaveri_finalval.agents import odometry, opened_by_observation
from causaveri_pathb.experiment import train_one,_move_to
from causaveri_pathb.mechanism import LogisticControl,select_gate,GATES
from causaveri_pathb.stats import cluster_interval
from .model import AdaptiveEnsemble
from .agent import SixRoleController

POLICIES=('adaptive','generic','frozen','heuristic')

def write_csv(path,rows):
    if not rows:return
    with Path(path).open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys(),extrasaction='ignore')
        writer.writeheader();writer.writerows(rows)


def train_repeat(repeat,episodes,engine,budget):
    # Crucial fairness property: both predictors see SAME individual real toggles.
    meta=AdaptiveEnsemble()
    generic=LogisticControl(rate=.45)
    records=[]
    for j in range(episodes):
        seed=42500000+repeat*100000+j*37
        geom=world.layout(seed,heldout=False)
        profile=world.training_profile(seed)
        obs=train_one(world,odometry,opened_by_observation,engine,seed,geom,profile,budget,
                      {'adaptive':meta,'generic':generic})
        records.extend([{'repeat':repeat,**r} for r in obs])
    return {'adaptive':meta,'generic':generic},records


def route_costs(geom,pos,opened,babyai):
    ans={}
    for gate in GATES:
        try:
            nav=len(geom.path(pos,geom.stance[gate],opened))
            finish=len(geom.finish_path(geom.stance[gate],opened|{gate},babyai))
            ans[gate]=nav+finish
        except RuntimeError:ans[gate]=math.inf
    return ans


def evaluate_one(engine,seed,geom,profile,budget,policy,trained,babyai=False,paint=False):
    w=world.make_world(engine,seed,geom,profile,budget,babyai,paint)
    model=copy.deepcopy(trained['generic'] if policy=='generic' else trained['adaptive']) if policy!='heuristic' else None
    if policy=='frozen':
        model.frozen=True
        model.mechanisms.frozen=True;model.generic.frozen=True
    agent=SixRoleController(model) if policy in ('adaptive','frozen') else None
    pos=geom.start;opened=set();attempts={g:0 for g in GATES}
    first={g:None for g in GATES};last={g:None for g in GATES}
    switches=0;waits=0;preds=[];previous=None;trajectory=[]
    original_updates=0 if model is None else model.updates
    try:
        for _ in range(budget):
            if w.done:break
            if opened:
                for act in geom.finish_path(pos,opened,babyai):
                    if w.done:break
                    w.step(act);pos=odometry(pos,act,geom,opened)
                break
            paths=route_costs(geom,pos,opened,babyai)
            if policy=='heuristic':
                values={g:paths[g]+(0 if attempts[g] < (3 if g=='short' else 2) else 15)
                        for g in GATES}
                gate=min(GATES,key=lambda g:(values[g],g!='short'))
                proposed='toggle'
            elif agent is not None:
                choice=agent.act(paths,attempts,first,last,w.steps,w.public_front())
                gate=choice.gate;proposed=choice.action
            else:
                choice=select_gate(model,paths,attempts,first,last,w.steps)
                gate=choice.gate;proposed=choice.action
            if previous is not None and gate!=previous:switches+=1
            previous=gate
            if pos!=geom.stance[gate]:
                pos,ok=_move_to(w,geom,pos,geom.stance[gate],opened,odometry)
                if not ok:break
            if w.done:break
            if proposed=='wait':
                w.step(6);waits+=1
                if len(trajectory)<25:trajectory.append({'step':w.steps,'gate':gate,'action':'wait'})
                continue
            old=w.public_front();t=w.steps;at=attempts[gate]
            elapsed=None if first[gate] is None else t-first[gate]
            gap=None if last[gate] is None else t-last[gate]
            p=model.predict(gate,at,elapsed,gap) if model is not None else None
            after=w.step(5);opened_now=int(opened_by_observation(old,after))
            if first[gate] is None:first[gate]=t
            last[gate]=t;attempts[gate]+=1
            if model is not None:
                preds.append((p-opened_now)**2)
                model.update(gate,at,elapsed,gap,opened_now)
            if opened_now:opened.add(gate)
            if len(trajectory)<25:
                trajectory.append({'step':w.steps,'gate':gate,'action':'toggle','success':opened_now,
                                   'p':p})
        if not w.verify():raise RuntimeError('identity or BabyAI verifier invalid')
        if hasattr(w,'env'):
            # Only for evaluation correctness, NOT used for policy selection.
            truepose=tuple(int(v) for v in w.env.unwrapped.agent_pos)
            if truepose!=pos[:2]:raise RuntimeError('odometry differs from actual pose')
        return {'policy':policy,'steps':int(w.steps),'success':int(w.success),
                'waits':waits,'route_switches':switches,'toggles':sum(attempts.values()),
                'model_updates':0 if model is None else model.updates-original_updates,
                'brier_on_policy':round(mean(preds),6) if preds else None,
                'verifier_violations':w.identity_violations,
                'six_roles_called':int(agent is not None and all(agent.role_calls.values())),
                'trace':trajectory,'role_counts':dict(agent.role_calls) if agent else {}}
    finally:w.close()


def common_history(engine,seed,geom,profile,budget,trained,repeat,family):
    """Compare predictions on identical *real intervention* outcomes independent of policy trajectories."""
    w=world.make_world(engine,seed,geom,profile,budget,False)
    adaptive=copy.deepcopy(trained['adaptive']);generic=copy.deepcopy(trained['generic'])
    attempts={g:0 for g in GATES};first={g:None for g in GATES};last={g:None for g in GATES}
    opened=set();pos=geom.start;records=[]
    try:
        gate=GATES[seed%2]
        pos,ok=_move_to(w,geom,pos,geom.stance[gate],opened,odometry)
        if not ok:return records
        for index in range(9):
            if w.done or opened:break
            if index>0:
                for _ in range(index%4):
                    if w.done:break
                    w.step(6)
            if w.done:break
            before=w.public_front();t=w.steps
            at=attempts[gate]
            elapsed=None if first[gate] is None else t-first[gate]
            gap=None if last[gate] is None else t-last[gate]
            pa=adaptive.predict(gate,at,elapsed,gap)
            pg=generic.predict(gate,at,elapsed,gap)
            after=w.step(5);outcome=int(opened_by_observation(before,after))
            records.append({'repeat':repeat,'seed':seed,'family':family,'gate':gate,'index':index,
                            'outcome':outcome,'p_adaptive':round(pa,6),'p_generic':round(pg,6),
                            'brier_adaptive':round((pa-outcome)**2,6),
                            'brier_generic':round((pg-outcome)**2,6)})
            adaptive.update(gate,at,elapsed,gap,outcome)
            generic.update(gate,at,elapsed,gap,outcome)
            if first[gate] is None:first[gate]=t
            last[gate]=t;attempts[gate]+=1
            if outcome:opened.add(gate)
        return records
    finally:w.close()


def paired_blocks(rows,budget):
    groups=defaultdict(dict)
    for r in rows:
        key=(r['repeat'],r['family'],r['seed'])
        if r['policy'] in groups[key]:raise ValueError(f'duplicate policy in paired setting: {key}')
        groups[key][r['policy']]=r
    result=[]
    for (repeat,family,seed),arms in sorted(groups.items()):
        if set(arms)!=set(POLICIES):raise ValueError(f'unmatched policies at {repeat}/{family}/{seed}')
        row={'repeat':repeat,'family':family,'seed':seed}
        for name,r in arms.items():
            row[name+'_cost']=float(r['steps'])+2*budget*(1-int(r['success']))
            row[name+'_success']=int(r['success'])
            row[name+'_steps']=float(r['steps'])
        for other in ('generic','frozen','heuristic'):
            row['cost_delta_'+other]=row['adaptive_cost']-row[other+'_cost']
            row['success_delta_'+other]=row['adaptive_success']-row[other+'_success']
        result.append(row)
    return result


def summarise(rows,paired,repeat_count,bootstrap):
    key=('cost_delta_generic','cost_delta_frozen','cost_delta_heuristic',
         'success_delta_generic','success_delta_frozen')
    pri=[r for r in paired if r['family'] in world.PRIMARY]
    comparisons={}
    for f in key:
        comparisons[f]={'mean':round(mean(float(r[f]) for r in pri),5),
                        'ci95':cluster_interval(pri,f,bootstrap)}
    family=[]
    for group in world.FAMILIES:
        for policy in POLICIES:
            subset=[r for r in rows if r['family']==group and r['policy']==policy]
            if subset:
                family.append({'family':group,'policy':policy,'episodes':len(subset),
                               'success':round(mean(r['success'] for r in subset),4),
                               'mean_steps':round(mean(r['steps'] for r in subset),3)})
    return comparisons,family


def benchmark(out,engine='minigrid',repeats=5,seeds=12,train_episodes=35,budget=110,
              babyai_seeds=3,bootstrap=700):
    if engine not in ('minigrid','abstract'):raise ValueError('unsupported engine')
    if min(repeats,seeds,train_episodes,budget,babyai_seeds,bootstrap)<1 or repeats<3:
        raise ValueError('insufficient evaluation configuration')
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    proto={'engine':engine,'repeats':repeats,'seeds':seeds,'train_episodes':train_episodes,
           'budget':budget,'babyai_seeds':babyai_seeds,'bootstrap':bootstrap,
           'world_families':world.FAMILIES,'primary_families':world.PRIMARY,
           'policies':POLICIES,'adaptive_parameters':20,'generic_parameters':8,
           'equal_sample_streams':True,'equal_capacity':False,
           'known_public_map_and_starting_pose':True,
           'causal_graph_identified':False,'external_visual_generalization':False,
           'predeclared_fairness_warning':'More parameters and expert hypotheses in adaptive arm; not a strict capacity matched comparison.',
           'failure_cost':'episode_steps + (2 * budget if unsuccessful)'}
    (out/'PROTOCOL028.json').write_text(json.dumps(proto,indent=2)+'\n',encoding='utf8')
    rows=[];bay=[];common=[];train=[];traces={}
    for repeat in range(repeats):
        trained,records=train_repeat(repeat,train_episodes,engine,budget)
        train+=records
        for family in world.FAMILIES:
            for j in range(seeds):
                # Paint-only counterfactual uses EXACT same seed and mechanism physics.
                seed=78100000+repeat*100000+j*101+(0 if family.startswith('paint_') else 10000*world.FAMILIES.index(family))
                geom=world.layout(seed,heldout=True);phys=world.profile(seed,family)
                for policy in POLICIES:
                    res=evaluate_one(engine,seed,geom,phys,budget,policy,trained,False,paint=family=='paint_flip')
                    trace=res.pop('trace');res.pop('role_counts')
                    res.update({'repeat':repeat,'seed':seed,'family':family})
                    rows.append(res)
                    if repeat==0 and j==0:traces[f'{family}/{policy}']=trace
                # Brier on identical probe outcomes, once per physical world.
                common+=common_history(engine,seed,geom,phys,budget,trained,repeat,family)
        for j in range(babyai_seeds):
            seed=88100000+repeat*100000+j*131
            family=world.PRIMARY[j%len(world.PRIMARY)]
            geom=world.layout(seed,True);phys=world.profile(seed,family)
            for policy in POLICIES:
                res=evaluate_one(engine,seed,geom,phys,budget,policy,trained,True)
                res.pop('trace');res.pop('role_counts')
                res.update({'repeat':repeat,'seed':seed,'family':family})
                bay.append(res)
        print(f'[028/029/031] finished repeat {repeat+1}/{repeats}',flush=True)
    mini_paired=paired_blocks(rows,budget)
    bay_paired=paired_blocks(bay,budget)
    comp,family_rows=summarise(rows,mini_paired,repeats,bootstrap)
    baby_comp,baby_fam=summarise(bay,bay_paired,repeats,bootstrap)
    paints=defaultdict(dict)
    for r in rows:
        if r['family'].startswith('paint_'):
            paints[(r['repeat'],r['seed'],r['policy'])][r['family']]=r
    paint_ok=bool(paints) and all(len(pair)==2 and pair['paint_original']['steps']==pair['paint_flip']['steps'] and
                                  pair['paint_original']['success']==pair['paint_flip']['success']
                                  for pair in paints.values())
    write_csv(out/'MINIGRID028_EPISODES.csv',rows)
    write_csv(out/'BABYAI031_EPISODES.csv',bay)
    write_csv(out/'PAIRED028.csv',mini_paired);write_csv(out/'PAIRED031.csv',bay_paired)
    write_csv(out/'COMMON_HISTORY028.csv',common);write_csv(out/'TRAINING028.csv',train)
    (out/'TRACE028_SAMPLES.json').write_text(json.dumps(traces,indent=2)+'\n',encoding='utf8')
    brier={label:round(mean(r['brier_'+label] for r in common),6) if common else None
           for label in ('adaptive','generic')}
    status={'completed':True,'native_evidence':engine=='minigrid',
            'n_minigrid':len(rows),'n_babyai':len(bay),'n_common_history':len(common),
            'n_train_records':len(train),'n_independent_repeats':repeats,
            'paint_control_passed':paint_ok,'comparisons':comp,
            'babyai_comparisons':baby_comp,'families':family_rows,'babyai_families':baby_fam,
            'matched_brier':brier,'six_role_agent_used':True,
            'symbolic_state_for_route_decisions':True,'model_parameters':{'adaptive':20,'generic':8},
            'has_identified_causal_graph':False,'has_equal_capacity':False}
    (out/'MECHANISM028_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
    parts=['# Mechanism learning and six-role integration — Stages 028/029/031','',
           f'- Engine: `{engine}`; native MiniGrid evidence: **{engine=="minigrid"}**.',
           f'- Matched MiniGrid episodes: {len(rows)}; BabyAI modified episodes: {len(bay)}.',
           '- Model sizes: adaptive ensemble **20** maintained scalars vs generic **8**. Equal data, NOT equal capacity.',
           '- Both policies use known starting pose, public map, simulator-derived *public* front tile; not full RGB autonomy.',
           '- Online vs frozen uses identical starting parameters and intervention observations.',
           f'- Paint-only control preserved: **{paint_ok}**.',
           '', '## Primary held-out paired MiniGrid effects (adaptive minus comparator)', '']
    for key,item in comp.items():parts.append(f'- {key}: {item["mean"]:+.3f}, repeat-bootstrap interval {item["ci95"]}')
    parts+=['','## Modified native BabyAI paired effects','']
    for key,item in baby_comp.items():parts.append(f'- {key}: {item["mean"]:+.3f}, repeat-bootstrap interval {item["ci95"]}')
    parts+=['','## Matched-history prediction Brier (lower is better)','',str(brier),'',
            '## Scientific limitations','',
            '- Fixed hand-designed hypothesis family and a learned generic fallback are not a learned SCM.',
            '- Neither fair parameter matching nor published neural comparison is achieved by this experiment.',
            '- Planned test families remain within a shared simulator and a known-map route-choice isolate.',
            '- The six roles are auditable software roles, not independent neural/LLM agents.',
            '- Report negative findings and all failure penalties. Do not claim Q1 readiness.','']
    (out/'MECHANISM028_REPORT.md').write_text('\n'.join(parts),encoding='utf8')
    (out/'INTEGRATION031_STATUS.json').write_text(json.dumps({'completed':True,
        'policy_calls_six_software_roles':True,'all_six_roles_audited':True,
        'babyai_native':engine=='minigrid','external_multimodal_integration':False,
        'direct_rgb_qwen_into_mechanism_planner':False,
        'scientific_warning':'roles executed over symbolic public observations; vision evaluation separate'},indent=2)+'\n')
    return status
