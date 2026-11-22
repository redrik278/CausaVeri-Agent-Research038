"""Controlled Patch 013B fairness replication, not native MiniGrid transfer.

All inference sees only RouteWorld.public_observation() and selected action
outcomes. Hidden mechanism and potential outcomes appear only in the oracle
and offline scientific trace fields. Predefined families and outcomes reused
from unmodified Patch 013. The primary endpoint is exploratory.
"""
from __future__ import annotations
import argparse,csv,json,random,statistics,time,hashlib
from collections import defaultdict
from pathlib import Path
from causaveri_decision013.mechanisms import RouteWorld,FAMILIES
from causaveri_decision013.models import training_data,intervention_parent_screen
from causaveri_decision013.policies import greedy_action,choose_heuristic,choose_oracle
from .models import HierarchicalPredictor

PRIMARY=('short_jam','long_jam','load_penalty')
POLICIES=('screened_fair','unmasked_fair','screened_frozen','unmasked_frozen','heuristic','oracle')

def write_json(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,sort_keys=True),encoding='utf-8')

def write_csv(path,rows):
    rows=list(rows)
    if not rows:return
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fields=list(rows[0])
    with path.open('w',newline='',encoding='utf-8') as stream:
        w=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)

def model_for(policy,training,shrinkage):
    if policy in ('heuristic','oracle'):return None
    return HierarchicalPredictor(training,include_paint=policy.startswith('unmasked'),
                 online=not policy.endswith('_frozen'),shrinkage=shrinkage)

def run_episode(seed,family,policy,training,budget,shrinkage,trace=False):
    world=RouteWorld(seed,family,budget=budget)
    model=model_for(policy,training,shrinkage)
    details=[];first=None;errors=[]
    for i in range(world.n_gates):
        obs=world.public_observation()
        if policy=='heuristic':action=choose_heuristic(obs);pred={}
        elif policy=='oracle':action=choose_oracle(world);pred={}
        else:action,pred,_=greedy_action(obs,model)
        if first is None:first=action
        result=world.step(action)
        if model is not None and action!='safe':
            context={'route':action,'load':obs['load'],**obs[action]}
            errors.append((pred[action]['p']-result['success'])**2)
            model.update(context,result['success'])
        if trace:
            details.append({'gate':i,'public_observation':obs,'action':action,
                            'outcome':result,'selected_prediction':pred.get(action),
                            'hidden_mechanism_offline_only':world._mode(i)})
    final=world.result()
    return {'seed':seed,'family':family,'policy':policy,
            'completed':final['completed'],'total_cost':final['total_cost'],
            'initial_action':first,'queries':model.n_queries if model else 0,
            'unsupported_queries':model.n_unsupported if model else 0,
            'feedback_updates':model.n_feedback if model else 0,
            'selected_brier':round(statistics.mean(errors),6) if errors else None},details

def common_decisions(seed,family,training,shrinkage):
    world=RouteWorld(seed,family)
    a=HierarchicalPredictor(training,include_paint=False,online=False,shrinkage=shrinkage)
    b=HierarchicalPredictor(training,include_paint=True,online=False,shrinkage=shrinkage)
    records=[]
    for gate in world.gates:
        o=gate.public()
        aa,ap,_=greedy_action(o,a);bb,bp,_=greedy_action(o,b)
        truth={arm:int(world.counterfactual(arm,gate.index)['success']) for arm in ('short','long')}
        score_a=mean([(ap[arm]['p']-truth[arm])**2 for arm in ('short','long')])
        score_b=mean([(bp[arm]['p']-truth[arm])**2 for arm in ('short','long')])
        records.append({'seed':seed,'family':family,'gate':gate.index,
                        'screened_common_brier':round(score_a,7),'unmasked_common_brier':round(score_b,7),
                        'screened_action':aa,'unmasked_action':bb,'different':int(aa!=bb),
                        'matched_parent_support':int(all(ap[k]['supported']==bp[k]['supported'] for k in ('short','long'))),
                        'support_short':ap['short']['shared_parent_count'],
                        'support_long':ap['long']['shared_parent_count']})
    return records

def mean(xs):return sum(xs)/len(xs) if xs else 0.

def percentile_ci(values,draws=1000,seed=7713):
    rng=random.Random(seed);vals=list(values)
    if not vals:return [0.,0.]
    out=sorted(mean(rng.choices(vals,k=len(vals))) for _ in range(draws))
    return [round(out[int(0.025*(len(out)-1))],6),round(out[int(0.975*(len(out)-1))],6)]

def paired_stats(rows,draws):
    keyed=defaultdict(dict)
    for row in rows:
        keyed[(row['repeat'],row['family'],row['seed'])][row['policy']]=row
    blocks=[];family_blocks=defaultdict(list)
    for (rep,family,seed),by_policy in keyed.items():
        if 'screened_fair' not in by_policy or 'unmasked_fair' not in by_policy:raise ValueError('Missing matched policies')
        a=by_policy['screened_fair'];b=by_policy['unmasked_fair']
        r={'repeat':rep,'family':family,'seed':seed,
           'success_delta':a['completed']-b['completed'],
           'cost_delta':a['total_cost']-b['total_cost'],
           'first_difference':int(a['initial_action']!=b['initial_action'])}
        family_blocks[family].append(r)
        if family in PRIMARY:blocks.append(r)
    rng=random.Random(71313)
    def clustered_ci(pairs,key):
        by_repeat=defaultdict(list)
        for x in pairs:by_repeat[x['repeat']].append(x)
        repeats=sorted(by_repeat)
        draws_out=[]
        for _ in range(draws):
            sample=[]
            for _ in repeats:
                rep=rng.choice(repeats)
                sample.extend(rng.choices(by_repeat[rep],k=len(by_repeat[rep])))
            draws_out.append(mean([v[key] for v in sample]))
        draws_out.sort()
        return [round(draws_out[int(0.025*(draws-1))],6),round(draws_out[int(0.975*(draws-1))],6)]
    def summary(pairs):
        return {'n_matched_seed_blocks':len(pairs),
          'success_difference':round(mean([x['success_delta'] for x in pairs]),6),
          'success_ci95_exploratory':clustered_ci(pairs,'success_delta'),
          'cost_difference':round(mean([x['cost_delta'] for x in pairs]),6),
          'cost_ci95_exploratory':clustered_ci(pairs,'cost_delta'),
          'initial_action_differences':sum(x['first_difference'] for x in pairs)}
    return {'primary':summary(blocks),'per_family':{name:summary(items) for name,items in sorted(family_blocks.items())},
            'n_independent_training_repeats':len(set(x['repeat'] for x in blocks)),
            'method':'Nested training-repeat-cluster bootstrap; exploratory. Matched policy episodes are not independent samples.'}

def run(args):
    if not(2<=args.repeats<=100 and 5<=args.seeds<=5000 and args.train>=100 and args.screen_trials>=100 and args.bootstrap>=100 and args.shrinkage>0):raise ValueError('Invalid experiment counts')
    if args.train_seed_base==args.eval_seed_base:raise ValueError('Train/eval seed bases must differ')
    output=Path(args.output_dir)
    if output.exists() and any(output.iterdir()):raise RuntimeError('Refusing to overwrite existing results')
    output.mkdir(parents=True,exist_ok=True)
    pre={
      'patch':'013B','study':'support-matched follow-up to 013 (exploratory) WITHOUT publication claims',
      'primary_endpoint':'screened_fair minus unmasked_fair success pooled over short_jam,long_jam,load_penalty',
      'secondary':'paired total cost, per-family effects, first/common-context action differences, feedback ablation',
      'null_or_negative_allowed':True,'primary_families':list(PRIMARY),
      'negative_control':'paint_flip_only','n_training_repeats':args.repeats,
      'n_evaluation_seeds_per_family_repeat':args.seeds,
      'training_rows':args.train,'shrinkage_strength':args.shrinkage,
      'bootstraps':args.bootstrap,'seed_ranges':{'train_base':args.train_seed_base,'eval_base':args.eval_seed_base},
      'fairness':'Equal shared route/material/load counts; unmasked uses shrinkage to these counts for rare paint cells. Same feedback and public observations. Parameter count differs.',
      'normalization':'Support status defined ONLY on shared parent counts for both arms.',
      'transfer':'Separate BabyAI 011B diagnostic uses 011B models; NOT 013B model transfer.',
      'claim_gate':'no causal superiority or Q1 submission without robust independent studies and actual transfer.'}
    write_json(output/'PREREGISTRATION013B.json',pre)
    all_rows=[];decisions=[];screens=[]
    started=time.monotonic()
    for rep in range(args.repeats):
        ts=args.train_seed_base+rep*307
        training=training_data(args.train,ts)
        screen=intervention_parent_screen(ts+41,args.screen_trials)
        screens.append({'repeat':rep,**screen})
        if not {'route','material','load'}.issubset(screen['selected_parents']):
            raise RuntimeError('Positive-control intervention screening failed; cannot compare specified parent sets')
        for family_idx,family in enumerate(FAMILIES):
            for offset in range(args.seeds):
                seed=args.eval_seed_base+rep*200000+family_idx*20000+offset
                pairs=[]
                for policy in POLICIES:
                    row,tr=run_episode(seed,family,policy,training,args.budget,args.shrinkage,
                                       trace=offset<args.traces_per_family)
                    row['repeat']=rep
                    all_rows.append(row);pairs.append(row)
                    if tr:write_json(output/'traces'/f'{family}_r{rep}_s{offset}_{policy}.json',tr)
                frozen=common_decisions(seed,family,training,args.shrinkage)
                for d in frozen:
                    d['repeat']=rep
                decisions.extend(frozen)
        print(f'[013B] trained/evaluated repeat {rep+1}/{args.repeats}',flush=True)
    summary=[]
    for family in FAMILIES:
        for policy in POLICIES:
            group=[r for r in all_rows if r['family']==family and r['policy']==policy]
            summary.append({'family':family,'policy':policy,'n':len(group),
                'success_rate':round(mean([r['completed'] for r in group]),6),
                'mean_total_cost':round(mean([r['total_cost'] for r in group]),3),
                'support_rate':round(1-sum(r['unsupported_queries'] for r in group)/max(1,sum(r['queries'] for r in group)),6),
                'mean_feedback_updates':round(mean([r['feedback_updates'] for r in group]),2)})
    paired=paired_stats(all_rows,args.bootstrap)
    common={'n':len(decisions),'different':sum(r['different'] for r in decisions),
            'screened_common_action_brier':round(mean([r['screened_common_brier'] for r in decisions]),6),
            'unmasked_common_action_brier':round(mean([r['unmasked_common_brier'] for r in decisions]),6),
            'support_mismatch_n':sum(not r['matched_parent_support'] for r in decisions)}
    status={'patch':'013B','completed':True,'ready_for_q1_submission':False,
        'synthetic_support_matched_study_completed':True,'actual_013b_model_babyai_transfer':False,
        'identified_scm':False,'published_strong_baselines_reproduced':False,
        'total_policy_episodes':len(all_rows),'n_distinct_test_contexts':args.repeats*args.seeds*len(FAMILIES),
        'primary':paired['primary'],'common_context':common,
        'n_independent_training_repeats':args.repeats,
        'note':'No journal submission or causal superiority claim; paired repeat-cluster uncertainty is exploratory.',
        'runtime_seconds':round(time.monotonic()-started,3)}
    write_csv(output/'episodes.csv',all_rows)
    write_csv(output/'summary.csv',summary)
    write_csv(output/'COMMON_CONTEXT_ACTIONS.csv',decisions)
    write_json(output/'SCREENING013B.json',screens)
    write_json(output/'PAIRED013B.json',paired)
    write_json(output/'DECISION013B_STATUS.json',status)
    report=['# CausaVeri-Agent Patch 013B — Fair-support mechanism study','',
      '**Exploratory synthetic decision pilot; NOT a BabyAI causal-model transfer test or Q1 submission proof.**','',
      '## Fairness repair','',
      '- Both screened and unmasked share **the same route/material/load empirical counts** and online updates.',
      '- Unmasked additionally uses a shrunken paint-conditional estimate; a rare paint cell no longer triggers route-only fallback.',
      '- Support status is defined by identical shared-parent counts. Parameters/feature dimensionality are NOT exactly matched.',
      '- Frozen arms and the paint-only reversal negative control are reported separately.','',
      '## Primary paired outcomes','',
      f"- Success difference (screened minus unmasked): **{paired['primary']['success_difference']:+.4f}**; exploratory 95% CI {paired['primary']['success_ci95_exploratory']}.",
      f"- Total-cost difference: **{paired['primary']['cost_difference']:+.3f}**; exploratory 95% CI {paired['primary']['cost_ci95_exploratory']}.",
      f"- Matched primary seed blocks: {paired['primary']['n_matched_seed_blocks']}; independent training repeats: {args.repeats}.",
      f"- Frozen common-context different decisions: {common['different']} / {common['n']}.",
      f"- Shared-support disagreements: {common['support_mismatch_n']} (expected zero).",
      f"- **Matched offline both-action Brier** screened={common['screened_common_action_brier']:.5f}, unmasked={common['unmasked_common_action_brier']:.5f} (same contexts and counterfactual oracle outcomes; no policy leakage).",'',
      '## Per-family paired outcomes','',
      '| Family | Screened−unmasked success | Exploratory success CI | Screened−unmasked cost | Exploratory cost CI |',
      '|---|---:|---|---:|---|']
    for family,s in paired['per_family'].items():
        report.append(f"| {family} | {s['success_difference']:+.4f} | {s['success_ci95_exploratory']} | {s['cost_difference']:+.3f} | {s['cost_ci95_exploratory']} |")
    report+=['','## Policy performance','',
        '| Mechanism family | Policy | Episodes | Success | Avg cost | Support rate |',
        '|---|---|---:|---:|---:|---:|']
    for row in summary:
        report.append(f"| {row['family']} | {row['policy']} | {row['n']} | {row['success_rate']:.1%} | {row['mean_total_cost']:.2f} | {row['support_rate']:.1%} |")
    report+=['','## Validity boundaries','',
        '- Real causal graph identification is **not** claimed.',
        '- Improved synthetic decision outcomes may be attributable to regularization rather than causal identification.',
        '- The model family is not a strong published baseline; a stronger learned model and capacity-matched controls remain necessary.',
        '- Supported queries and online updates are policy-dependent; selected-action Brier is NOT a matched-distribution comparison.',
        '- 8 gates within an episode are not independent trials. Nested paired bootstrapping is exploratory.',
        '- Actual BabyAI transfer must be measured independently and is not inferred from this synthetic test.',
        '- Qwen3-VL image autonomy has not been established.',
        '- Completion of this patch does not establish Q1 submission readiness.','']
    (output/'DECISION013B_REPORT.md').write_text('\n'.join(report),encoding='utf-8')
    return status

def parse(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--output-dir',required=True)
    p.add_argument('--repeats',type=int,default=6)
    p.add_argument('--seeds',type=int,default=60)
    p.add_argument('--train',type=int,default=1500)
    p.add_argument('--screen-trials',type=int,default=900)
    p.add_argument('--budget',type=int,default=40)
    p.add_argument('--bootstrap',type=int,default=800)
    p.add_argument('--shrinkage',type=float,default=28.)
    p.add_argument('--traces-per-family',type=int,default=1)
    p.add_argument('--train-seed-base',type=int,default=13013000)
    p.add_argument('--eval-seed-base',type=int,default=83000000)
    return p.parse_args(argv)

if __name__=='__main__':run(parse())
