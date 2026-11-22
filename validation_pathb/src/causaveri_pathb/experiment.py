"""Native MiniGrid + modified BabyAI mechanism-adaptation experiments.

Substantive design constraints:
- Train models on one scripted sequence of REAL interventions per episode.
- Observations/feedback equal for the matched structured/logistic models.
- Separate training vs evaluation seeds and held-out mechanisms/layouts.
- Same native environment and intervention potentials for all policies.
- No hidden mechanism label or simulator time supplied to models; elapsed time
  is inferred from the agent's own public action count.
- Evaluation has a public, fixed map and known starting pose; not fully
  autonomous vision or an identified structural causal model.
- Native mission reward/verifier used for successful BabyAI episodes.
"""
from __future__ import annotations
import copy,csv,json,random
from collections import defaultdict
from pathlib import Path
from statistics import mean
from .mechanism import MechanismPosterior, LogisticControl, select_gate, GATES
from .stats import paired_blocks,cluster_interval

POLICIES=('structured','generic','frozen','heuristic')


def _world():
    from causaveri_finalval import world
    from causaveri_finalval.agents import odometry, opened_by_observation
    return world,odometry,opened_by_observation


def save_csv(path,records):
    if not records:return
    with Path(path).open('w',newline='',encoding='utf8') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(records[0]))
        writer.writeheader();writer.writerows(records)


def _move_to(w,geom,pos,stance,opened,odometry):
    try:actions=geom.path(pos,stance,opened)
    except RuntimeError:return pos,False
    for action in actions:
        if w.done:return pos,False
        w.step(action)
        pos=odometry(pos,action,geom,opened)
    return pos,not w.done


def train_one(world,odometry,recognize,engine,seed,geometry,profile,budget,models):
    w=world.make_world(engine,seed,geometry,profile,budget,False)
    pos=geometry.start;opened=set();n=defaultdict(int);first={g:None for g in GATES};last={g:None for g in GATES}
    records=[]
    try:
        gate=GATES[seed%2]
        pos,ok=_move_to(w,geometry,pos,geometry.stance[gate],opened,odometry)
        if not ok:return records
        for i in range(10):
            if w.done or opened:break
            # These waits are part of an identical public intervention policy,
            # *not* actions chosen by either learned model.
            if i>0:
                for _ in range((i%4)*2):
                    if w.done:break
                    w.step(6)
            if w.done:break
            before=w.public_front();t=w.steps
            at=n[gate];elapsed=None if first[gate] is None else t-first[gate]
            gap=None if last[gate] is None else t-last[gate]
            after=w.step(5)
            opened_now=int(recognize(before,after))
            if first[gate] is None:first[gate]=t
            last[gate]=t;n[gate]+=1
            for model in models.values():model.update(gate,at,elapsed,gap,opened_now)
            records.append({'seed':seed,'gate':gate,'attempt':at,
                            'elapsed':-1 if elapsed is None else elapsed,
                            'gap':-1 if gap is None else gap,'outcome':opened_now})
            if opened_now:opened.add(gate)
        return records
    finally:w.close()


def init_models(rep,train_episodes,engine,budget,rate):
    world,odometry,recognize=_world()
    models={'structured':MechanismPosterior(rate),'generic':LogisticControl(rate)}
    records=[]
    for j in range(train_episodes):
        seed=42500000+rep*100000+j*37
        geom=world.layout(seed,heldout=False)
        phys=world.training_profile(seed)
        obs=train_one(world,odometry,recognize,engine,seed,geom,phys,budget,models)
        for r in obs:records.append({'repeat':rep,**r})
    return models,records


def _predict_route(geom,pos,opened,w,policy,model,attempts,first,last):
    routes={}
    for g in GATES:
        try:
            nav=len(geom.path(pos,geom.stance[g],opened))
            finish=len(geom.finish_path(geom.stance[g],opened | {g},w.babyai))
            routes[g]=nav+finish
        except RuntimeError:routes[g]=float('inf')
    if policy=='heuristic':
        # Fixed, preregistered route heuristic independent of model predictions.
        scores={g:routes[g]+(0 if attempts[g] < (3 if g=='short' else 2) else 15)
                for g in GATES}
        chosen=min(GATES,key=lambda g:(scores[g],g!='short'))
        return chosen,'toggle',scores[chosen]
    choice=select_gate(model,routes,attempts,first,last,w.steps)
    return choice.gate,choice.action,choice.expected_cost


def evaluate_one(engine,seed,geom,phys,budget,policy,pretrained,babyai=False,paint=False):
    world,odometry,recognize=_world()
    w=world.make_world(engine,seed,geom,phys,budget,babyai,paint)
    model=copy.deepcopy(pretrained['structured' if policy in ('structured','frozen') else 'generic']) if policy!='heuristic' else None
    if policy=='frozen':model.frozen=True
    pos=geom.start;opened=set();attempts={g:0 for g in GATES};first={g:None for g in GATES};last={g:None for g in GATES}
    trace=[];probes=0;switches=0;prev=None;prediction_rows=[]
    try:
        for iteration in range(budget):
            if w.done:break
            if opened:
                for action in geom.finish_path(pos,opened,babyai):
                    if w.done:break
                    w.step(action);pos=odometry(pos,action,geom,opened)
                break
            gate,requested,score=_predict_route(geom,pos,opened,w,policy,model,attempts,first,last)
            if gate!=prev and prev is not None:switches+=1
            prev=gate
            if pos!=geom.stance[gate]:
                new,ok=_move_to(w,geom,pos,geom.stance[gate],opened,odometry)
                pos=new
                if not ok:break
            if w.done:break
            if requested=='wait' and policy=='structured':
                w.step(6);probes+=1
                trace.append({'step':w.steps,'gate':gate,'action':'wait'})
                continue
            old=w.public_front();t=w.steps
            at=attempts[gate]
            elapsed=None if first[gate] is None else t-first[gate]
            gap=None if last[gate] is None else t-last[gate]
            p=None if model is None else model.predict(gate,at,elapsed,gap)
            after=w.step(5)
            observed=int(recognize(old,after))
            if first[gate] is None:first[gate]=t
            last[gate]=t;attempts[gate]+=1
            if model is not None:model.update(gate,at,elapsed,gap,observed)
            if observed:opened.add(gate)
            if p is not None:
                prediction_rows.append({'gate':gate,'before':at,'elapsed':-1 if elapsed is None else elapsed,
                                        'gap':-1 if gap is None else gap,'p':p,'outcome':observed,
                                        'brier':(p-observed)**2})
            trace.append({'step':w.steps,'gate':gate,'action':'toggle',
                          'result':observed,'estimated_p':p})
        if not w.verify():raise RuntimeError('verifier/door identity failure')
        if hasattr(w,'env'):
            native=tuple(int(v) for v in w.env.unwrapped.agent_pos)
            if native!=pos[:2]:raise RuntimeError('odometry mismatch (privileged scoring check)')
        return {'policy':policy,'steps':w.steps,'success':int(w.success),
                'waits':probes,'route_switches':switches,'toggles':sum(attempts.values()),
                'online_updates':getattr(model,'updates',0)-getattr(pretrained.get('structured') if policy in ('structured','frozen') else pretrained.get('generic'),'updates',0) if model else 0,
                'n_predictions':len(prediction_rows),
                'mean_policy_brier':round(mean(x['brier'] for x in prediction_rows),6) if prediction_rows else None,
                'verifier_violations':w.identity_violations,
                'native_engine':w.engine_name,'trace':trace}
    finally:w.close()


def summarize(rows,paired,draws, primary):
    policy_by_family=defaultdict(list)
    for r in rows:policy_by_family[(r['family'],r['policy'])].append(r)
    families=[]
    for (family,policy),v in sorted(policy_by_family.items()):
        families.append({'family':family,'policy':policy,'episodes':len(v),
                         'success_rate':round(mean(x['success'] for x in v),4),
                         'mean_steps':round(mean(x['steps'] for x in v),4),
                         'mean_waits':round(mean(x['waits'] for x in v),4)})
    selected=[x for x in paired if x['family'] in primary]
    comparisons={}
    for field in ('cost_delta_generic','cost_delta_frozen','cost_delta_heuristic',
                  'success_delta_generic','success_delta_frozen'):
        comparisons[field]={'mean':round(mean(x[field] for x in selected),5),
                            'repeat_ci95':cluster_interval(selected,field,draws)}
    return {'paired_settings':len(selected),'comparisons':comparisons,'family':families,
            'scientific_scope':'fixed public map, known initial pose, native physics if minigrid'}


def experiment(out,engine='minigrid',repeats=5,seeds=12,train_episodes=35,budget=110,rate=.55,draws=700,babyai_seeds=3):
    world,_,_=_world()
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if min(repeats,seeds,train_episodes,budget,babyai_seeds)<1 or repeats<3:raise ValueError('insufficient experimental power')
    primary=tuple(world.PRIMARY)
    families=tuple(world.FAMILIES)
    proto={'engine':engine,'repeats':repeats,'seeds_per_repeat':seeds,'train_episodes_per_repeat':train_episodes,
           'budget':budget,'rate':rate,'families':families,'primary_families':primary,
           'policies':POLICIES,'model_parameters_each':8,
           'heldout_independent_seed_space':True,'native_minigrid_physics':engine=='minigrid',
           'access':'known route map and start pose + public observations and action history',
           'no_hidden_mechanism_labels_to_policy':True,
           'mechanism_identification':'explicit 4-hypothesis model comparison; not verified SCM identification',
           'normalization':'failures cost steps + 2*budget',
           'clustering':'repeat-only exploratory bootstrap',
           'strong_published_neural_baseline':'not included in THIS mechanism arm'}
    (out/'PROTOCOL025.json').write_text(json.dumps(proto,indent=2)+'\n')
    rows=[];train_rows=[];baby=[];traces={}
    for rep in range(repeats):
        pretrained,train_observations=init_models(rep,train_episodes,engine,budget,rate)
        train_rows+=train_observations
        for family in families:
            for i in range(seeds):
                # Same seed for paired paint controls: physics remains fixed.
                seed=58100000+rep*100000+i*101 + (0 if family.startswith('paint_') else 10000*families.index(family))
                geom=world.layout(seed,heldout=True)
                phys=world.profile(seed,family)
                for policy in POLICIES:
                    result=evaluate_one(engine,seed,geom,phys,budget,policy,pretrained,
                                        babyai=False,paint=family=='paint_flip')
                    trace=result.pop('trace')
                    result.update({'repeat':rep,'seed':seed,'family':family,'environment':'MiniGrid'})
                    rows.append(result)
                    if rep==0 and i==0:traces[f'{family}/{policy}']=trace
        for i in range(babyai_seeds):
            seed=69100000+rep*100000+i*131
            family=primary[i%len(primary)]
            geom=world.layout(seed,heldout=True)
            phys=world.profile(seed,family)
            for policy in POLICIES:
                res=evaluate_one(engine,seed,geom,phys,budget,policy,pretrained,True)
                res.pop('trace');res.update({'repeat':rep,'family':family,'seed':seed,'environment':'BabyAI-modified'})
                baby.append(res)
        print(f'[PATHB/MECHANISMS] training repeat {rep+1}/{repeats} completed',flush=True)
    paired=paired_blocks(rows,POLICIES,budget)
    bp=paired_blocks(baby,POLICIES,budget)
    mini=summarize(rows,paired,draws,primary)
    bay=summarize(baby,bp,draws,primary)
    pair_paint=defaultdict(dict)
    for r in rows:
        if r['family'].startswith('paint_'):
            pair_paint[(r['repeat'],r['seed'],r['policy'])][r['family']]=r
    nuisance_ok=all({k:(v[k]['success'],v[k]['steps']) for k in ('paint_original','paint_flip')}
                    and v['paint_original']['success']==v['paint_flip']['success']
                    and v['paint_original']['steps']==v['paint_flip']['steps']
                    for v in pair_paint.values())
    # Required, not assumed: all matched paint controls present.
    nuisance_ok=bool(pair_paint) and nuisance_ok and all(len(v)==2 for v in pair_paint.values())
    save_csv(out/'MINIGRID025_EPISODES.csv',rows);save_csv(out/'BABYAI025_EPISODES.csv',baby)
    save_csv(out/'TRAINING025.csv',train_rows)
    save_csv(out/'PAIRED_MINIGRID025.csv',paired);save_csv(out/'PAIRED_BABYAI025.csv',bp)
    (out/'TRACE_SAMPLES025.json').write_text(json.dumps(traces,indent=2)+'\n')
    status={'completed':True,'engine':engine,'n_minigrid':len(rows),'n_babyai':len(baby),
            'n_repeat_clusters':repeats,'paint_control_preserved':nuisance_ok,
            'equal_parameter_counts':True,'identical_training_feedback':True,
            'identified_causal_graph':False,'rgb_autonomy_tested_in_this_arm':False,
            'statistical_ci_exploratory':True,'mini':mini,'babyai':bay}
    (out/'MECHANISM025_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
    def table(s):
        res=['| Family | Policy | Success | Mean actions |','|---|---|---:|---:|']
        for v in s['family']:
            res.append(f'| {v["family"]} | {v["policy"]} | {v["success_rate"]:.1%} | {v["mean_steps"]:.2f} |')
        return '\n'.join(res)
    def comp(s):
        return '\n'.join(f'- {name}: mean {entry["mean"]:+.3f}, repeat-cluster 95% interval {entry["repeat_ci95"]}' for name,entry in s['comparisons'].items())
    report=['# Path B — Mechanism-adaptation evaluation (Stage 025)','',
            f'- Engine: `{engine}`; native evidence: **{engine=="minigrid"}**.',
            f'- MiniGrid policy episodes: **{len(rows)}**; BabyAI modified policy episodes: **{len(baby)}**.',
            '- Both models have eight active scalars, identical original public action/outcome training records.',
            '- Different structural inductive biases/representation; equal parameter count does NOT establish fully equal capacity.',
            '- The alternative frozen model starts from the same pretrained structured weights and stops learning.',
            '- The painter-color negative control was '+('unchanged.' if nuisance_ok else '**VIOLATED or incomplete**.'),
            '- The world geometry and initial location remain known to the controller; policy uses public gate outcomes, not vision.',
            '', '## Held-out MiniGrid mechanism results','',table(mini),'', '## Paired comparison, primary families','',comp(mini),
            '', '## Direct application of same pretrained weights in modified native BabyAI','',table(bay),'',comp(bay),
            '', '## Limits','',
            '- No formal SCM identification or cross-domain state-identification claim.',
            '- Native BabyAI mission verifier is used if engine is minigrid; geometric modifications create an artificial detour benchmark.',
            '- Tests include held-out mechanism *families* but share a simulator and published layout geometry.',
            '- Training repeats, not thousands of correlated episode steps, are the uncertainty units.',
            '- Do not infer a positive effect when a confidence interval spans zero or when failure penalties drive a difference.','']
    (out/'MECHANISM025_REPORT.md').write_text('\n'.join(report),encoding='utf8')
    return status
