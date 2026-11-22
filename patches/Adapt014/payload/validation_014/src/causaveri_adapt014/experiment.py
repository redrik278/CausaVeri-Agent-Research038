"""Patch 014 capacity-matched mechanism-adaptation pilot (synthetic arm).

No hidden mechanism passed to model. Outcome table is used only by simulation
and matched offline scoring after policies choose. New seed ranges never reuse
Patch 013/013B user experiments, and no design choice depends on held-out data.
"""
from __future__ import annotations
import argparse,csv,json,random,statistics,time,traceback,sys
from pathlib import Path
from collections import defaultdict
from .adapter import EqualCapacityAdapter,ROUTE_CELLS,route_key
from causaveri_decision013.mechanisms import RouteWorld,FAMILIES,mechanics_probability
from causaveri_decision013.models import training_data,intervention_parent_screen
from causaveri_decision013.policies import greedy_action,choose_heuristic,choose_oracle

PRIMARY=('short_jam','long_jam','load_penalty')
POLICIES=('module_local','capacity_matched_diffuse','module_frozen','diffuse_frozen','heuristic','oracle')


def json_out(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,indent=2,sort_keys=True,default=str),encoding='utf-8')


def csv_out(p,rows):
    if not rows:return
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',newline='',encoding='utf-8') as f:
        cols=sorted({k for row in rows for k in row})
        w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(rows)


def avg(rows):return sum(rows)/len(rows) if rows else 0.


def build_model(train,policy,rate):
    training=[(route_key(r),int(r['outcome'])) for r in train]
    return EqualCapacityAdapter(ROUTE_CELLS,training,
            kind='local' if policy.startswith('module') else 'diffuse',
            online=not policy.endswith('frozen'),rate=rate)


class RoutePredictor:
    def __init__(self,model):self.model=model
    def predict(self,context):return {'p':self.model.predict(route_key(context)),'supported':True}
    def update(self,context,y):self.model.update(route_key(context),int(y))


def run_episode(seed,family,policy,train,budget,rate,trace=False):
    world=RouteWorld(seed,family,budget=budget)
    pred=None if policy in ('heuristic','oracle') else RoutePredictor(build_model(train,policy,rate))
    actions=[];changed=0;first=None
    for gate in range(world.n_gates):
        obs=world.public_observation()
        if policy=='heuristic':action=choose_heuristic(obs)
        elif policy=='oracle':action=choose_oracle(world)
        else:action,_,_=greedy_action(obs,pred)
        if first is None:first=action
        outcome=world.step(action)
        if pred and action!='safe':
            ctx={'route':action,'load':obs['load'],**obs[action]}
            pred.update(ctx,outcome['success']);changed+=1
        if trace:actions.append({'gate':gate,'public_observation':obs,'selected_action':action,
                'observed_outcome':outcome})
    finish=world.result()
    return {'seed':seed,'family':family,'policy':policy,'success':finish['completed'],
            'cost':finish['total_cost'],'first_action':first,'feedback_updates':changed,
            'model_params':pred.model.n_parameters if pred else None},actions


def common_history(seed,family,train,budget,rate):
    """Feed identical actions and outcomes to each arm; score held-out decisions."""
    world=RouteWorld(seed,family,budget=budget)
    a=RoutePredictor(build_model(train,'module_local',rate))
    b=RoutePredictor(build_model(train,'capacity_matched_diffuse',rate))
    rows=[]
    for idx in range(world.n_gates):
        obs=world.public_observation()
        ac,pa,_=greedy_action(obs,a);bc,pb,_=greedy_action(obs,b)
        # The complete oracle intervention pairs are read ONLY for offline scoring
        # and are never used by the policy update or action selection.
        truth={arm:world.counterfactual(arm,idx)['success'] for arm in ('short','long')}
        v_a=avg([(pa[k]['p']-truth[k])**2 for k in ('short','long')])
        v_b=avg([(pb[k]['p']-truth[k])**2 for k in ('short','long')])
        oracle=choose_oracle(world)
        rows.append({'seed':seed,'family':family,'gate':idx,
                     'after_mechanism_shift':int(idx>=world.switch_at),
                     'module_action':ac,'diffuse_action':bc,'different':int(ac!=bc),
                     'module_brier':v_a,'diffuse_brier':v_b,
                     'oracle_action_offline_only':oracle})
        # Public predetermined exploration policy, identical for BOTH arms.
        action=('short','long')[idx%2]
        outcome=world.step(action)
        ctx={'route':action,'load':obs['load'],**obs[action]}
        a.update(ctx,outcome['success']);b.update(ctx,outcome['success'])
    return rows


def cluster_ci(blocks,key,bootstrap=600,seed=140140):
    """Cluster on independently trained model repeat, not 8 gates or policy rows."""
    by=defaultdict(list)
    for b in blocks:by[b['repeat']].append(b)
    repeats=sorted(by)
    rng=random.Random(seed)
    out=[]
    for _ in range(bootstrap):
        values=[]
        for _ in repeats:
            choice=rng.choice(repeats)
            values.extend(rng.choices(by[choice],k=len(by[choice])))
        out.append(avg([v[key] for v in values]))
    out.sort()
    return [round(out[int((bootstrap-1)*.025)],6),round(out[int((bootstrap-1)*.975)],6)]


def compute_pairs(rows,bootstrap):
    data=defaultdict(dict)
    for row in rows:data[(row['repeat'],row['family'],row['seed'])][row['policy']]=row
    paired=[]
    for (rep,fam,seed),d in data.items():
        if any(k not in d for k in ('module_local','capacity_matched_diffuse','module_frozen')):
            raise ValueError('A matched model comparison episode is missing')
        a,b,c=(d[k] for k in ('module_local','capacity_matched_diffuse','module_frozen'))
        paired.append({'repeat':rep,'family':fam,'seed':seed,
                       'success_delta':a['success']-b['success'],'cost_delta':a['cost']-b['cost'],
                       'adaptation_success_delta':a['success']-c['success'],
                       'first_action_difference':int(a['first_action']!=b['first_action'])})
    primary=[r for r in paired if r['family'] in PRIMARY]
    def stat(items):
        return {'matched_instances':len(items),
                'success_difference':round(avg([b['success_delta'] for b in items]),6),
                'success_ci95_exploratory':cluster_ci(items,'success_delta',bootstrap),
                'cost_difference':round(avg([b['cost_delta'] for b in items]),6),
                'cost_ci95_exploratory':cluster_ci(items,'cost_delta',bootstrap),
                'online_minus_frozen_success':round(avg([b['adaptation_success_delta'] for b in items]),6),
                'first_action_differences':sum(b['first_action_difference'] for b in items)}
    return {'primary':stat(primary),'per_family':{fam:stat([r for r in paired if r['family']==fam]) for fam in FAMILIES},
            'independent_train_repeats':len({r['repeat'] for r in primary}),
            'method':'Training-repeat-cluster paired bootstrap, exploratory only. Avoid gate-level pseudo-replication.'}


def run(args):
    if args.repeats<2 or args.seeds<5 or args.train<100 or args.screen_trials<100 or args.bootstrap<100 or args.budget<1 or not 0<args.rate<=1:
        raise ValueError('Invalid experiment parameters')
    if args.train_seed_base==args.eval_seed_base:raise ValueError('Train/eval seed bases overlap')
    out=Path(args.output_dir)
    if out.exists() and any(out.iterdir()):raise FileExistsError('Refuse to overwrite existing experiment')
    out.mkdir(parents=True,exist_ok=True)
    pre={'patch':'014','study':'capacity-matched adaptation-locality pilot',
         'primary':'module_local minus capacity_matched_diffuse completion under 3 mechanism-shift families',
         'secondary':'paired cost, frozen update ablation, common-history online action and prediction changes',
         'negative_control':'paint_flip_only',
         'n_train_repeats':args.repeats,'n_seeds_per_family_per_repeat':args.seeds,
         'train_cases':args.train,'screen_interventions':args.screen_trials,
         'rate':args.rate,'budget':args.budget,'bootstrap':args.bootstrap,
         'seed_ranges':{'training':args.train_seed_base,'evaluation':args.eval_seed_base},
         'fairness':'Both variants train on identical intervention records; same 12 active parameters, same priors, actions, feedback events, learning rate and initial predictions. Only update locality differs.',
         'not_identified_scm':True,'secondary_transfer':'Same update algorithm re-fit on independent BabyAI domain data, NOT cross-domain pretrained weights.',
         'claim_gate':'No journal-readiness, causal identification, or general BabyAI advantage implied by a pilot.'}
    json_out(out/'PREREGISTER014.json',pre)
    rows=[];comp=[];screens=[]
    t=time.monotonic()
    for rep in range(args.repeats):
        train_seed=args.train_seed_base+rep*701
        train=training_data(args.train,train_seed)
        screen=intervention_parent_screen(train_seed+11,args.screen_trials)
        screens.append({'repeat':rep,**screen})
        if not {'route','material','load'}.issubset(set(screen['selected_parents'])):
            raise RuntimeError('Positive-control training-screen failed')
        for ix,family in enumerate(FAMILIES):
            for n in range(args.seeds):
                seed=args.eval_seed_base+rep*200000+ix*20000+n
                for pol in POLICIES:
                    r,tr=run_episode(seed,family,pol,train,args.budget,args.rate,n<args.trace_per_family)
                    r['repeat']=rep;rows.append(r)
                    if tr:json_out(out/'traces'/f'{family}_r{rep}_s{n}_{pol}.json',tr)
                cs=common_history(seed,family,train,args.budget,args.rate)
                for c in cs:c['repeat']=rep
                comp.extend(cs)
        print(f'[014/SYNTH] repeat {rep+1}/{args.repeats} evaluated',flush=True)
    pairs=compute_pairs(rows,args.bootstrap)
    summary=[]
    for family in FAMILIES:
        for pol in POLICIES:
            group=[x for x in rows if x['family']==family and x['policy']==pol]
            summary.append({'family':family,'policy':pol,'n':len(group),
                            'success_rate':round(avg([r['success'] for r in group]),6),
                            'mean_cost':round(avg([r['cost'] for r in group]),4),
                            'mean_updates':round(avg([r['feedback_updates'] for r in group]),4)})
    common={'n':len(comp),'different':sum(r['different'] for r in comp),
            'post_shift_n':sum(r['after_mechanism_shift'] for r in comp),
            'post_shift_different':sum(r['different']*r['after_mechanism_shift'] for r in comp),
            'module_offline_brier':round(avg([r['module_brier'] for r in comp]),6),
            'diffuse_offline_brier':round(avg([r['diffuse_brier'] for r in comp]),6)}
    status={'patch':'014','synthetic_completed':True,'babyai_transfer_completed':False,
            'ready_for_q1_submission':False,'identified_scm':False,
            'capacity_matched_models':True,'module_parameter_count':12,'diffuse_parameter_count':12,
            'policy_episodes':len(rows),'distinct_synthetic_instances':args.repeats*args.seeds*len(FAMILIES),
            'paired':pairs,'common_history':common,
            'runtime_seconds':round(time.monotonic()-t,3)}
    csv_out(out/'episodes.csv',rows);csv_out(out/'summary.csv',summary)
    csv_out(out/'COMMON_HISTORY014.csv',comp)
    json_out(out/'SCREEN014.json',screens)
    json_out(out/'PAIRED014.json',pairs)
    json_out(out/'DECISION014_STATUS.json',status)
    report=['# CausaVeri-Agent — Patch 014 mechanism-adaptation study','',
            '**Exploratory, equal-capacity adaptation-locality comparison, not an identified SCM or Q1-ready result.**','',
            '## Experimental controls','',
            '- Identical training records, 12 active parameters, initial model predictions, feedback events, and learning-rate budgets.',
            '- The independent variable is **feedback update locality**: exact module cell versus diffuse same-action cells.',
            '- Same public observations and exogenous simulator noise; hidden mechanism and oracle outputs are never policy inputs.',
            '- Common-history test forces the same public probe actions and public feedback into both models before scoring both alternative actions.',
            '- Repeat-cluster bootstrap is exploratory; gates and six policy arms are not independent observations.','',
            '## Primary result (3 mechanism shifts)','',
            f"- Module minus diffuse success: **{pairs['primary']['success_difference']:+.4f}**, 95% exploratory interval {pairs['primary']['success_ci95_exploratory']}",
            f"- Module minus diffuse cost: **{pairs['primary']['cost_difference']:+.3f}**, interval {pairs['primary']['cost_ci95_exploratory']}",
            f"- Module online minus module frozen success: **{pairs['primary']['online_minus_frozen_success']:+.4f}**.",
            f"- Common feedback-history decisions differing: **{common['different']}/{common['n']}**; after shift: **{common['post_shift_different']}/{common['post_shift_n']}**.",
            f"- Common-history both-action Brier: module **{common['module_offline_brier']:.5f}**, diffuse **{common['diffuse_offline_brier']:.5f}**.",'',
            '## Per mechanism family','',
            '| Family | Module−diffuse success | Exploratory 95% interval | Module−diffuse cost |',
            '|---|---:|---|---:|']
    for fam,v in pairs['per_family'].items():
        report.append(f"| {fam} | {v['success_difference']:+.4f} | {v['success_ci95_exploratory']} | {v['cost_difference']:+.3f} |")
    report+=['','## All policy summaries','',
             '| Family | Policy | N | Success | Mean cost |','|---|---|---:|---:|---:|']
    for s in summary:report.append(f"| {s['family']} | {s['policy']} | {s['n']} | {s['success_rate']:.1%} | {s['mean_cost']:.2f} |")
    report+=['','## Research validity boundaries','',
             '- Exact intervention parents and module key structure are prespecified using a synthetic positive-control setting; this is not discovered causal structure.',
             '- The diffuse baseline is parameter/feedback matched but is not the strongest possible noncausal world model. A published baseline remains unreplicated.',
             '- Positive performance can result from an inductive bias or regularization, not causal identification.',
             '- The 013B fairness result remains a negative finding and is not overwritten by this study.',
             '- BabyAI transfer is evaluated separately with fresh domain-specific training, not synthetic weights.',
             '- Full multimodal VLM autonomy and broad held-out mechanism generalization remain unproven.','']
    (out/'DECISION014_REPORT.md').write_text('\n'.join(report),encoding='utf-8')
    return status


def parse(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--output-dir',required=True)
    p.add_argument('--repeats',type=int,default=6)
    p.add_argument('--seeds',type=int,default=60)
    p.add_argument('--train',type=int,default=1500)
    p.add_argument('--screen-trials',type=int,default=900)
    p.add_argument('--budget',type=int,default=40)
    p.add_argument('--bootstrap',type=int,default=700)
    p.add_argument('--rate',type=float,default=.38)
    p.add_argument('--trace-per-family',type=int,default=1)
    p.add_argument('--train-seed-base',type=int,default=14014000)
    p.add_argument('--eval-seed-base',type=int,default=94000000)
    return p.parse_args(argv)

if __name__=='__main__':run(parse())
