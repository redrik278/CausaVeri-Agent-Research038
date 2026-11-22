"""Patch 013 controlled mechanism-choice experiment and auditable pilot report.

This intentionally does NOT claim BabyAI transfer or causal identifiability.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,random,statistics,sys,time
from collections import defaultdict
from pathlib import Path
from .mechanisms import RouteWorld,FAMILIES
from .models import training_data,intervention_parent_screen,make_models,OutcomeModel,FEATURES
from .policies import ARMS,greedy_action,choose_heuristic,choose_oracle


def write_json(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,sort_keys=True),encoding='utf-8')


def write_csv(path,rows):
    rows=list(rows)
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if not rows:return
    keys=list(rows[0].keys())
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(rows)


def evaluate_episode(seed,family,policy,training,parents,budget=40,save_trace=False):
    world=RouteWorld(seed,family,budget=budget)
    model=None
    if policy in ('screened','unmasked','random_size_mask','screened_frozen'):
        model=make_models(training,parents)[policy]
    trace=[];n_risky=0;n_failed=0;n_supported=0;n_pred=0;errors=[];initial=None
    for i in range(world.n_gates):
        obs=world.public_observation()
        if policy=='heuristic':
            action=choose_heuristic(obs);preds={}
        elif policy=='oracle':
            action=choose_oracle(world);preds={}
        else:
            action,preds,costs=greedy_action(obs,model)
        if i==0:initial=action
        info=world.step(action)
        n_risky+=int(action!='safe')
        n_failed+=int(action!='safe' and info['success']==0)
        if model is not None and action!='safe':
            prediction=preds[action]
            n_pred+=1;n_supported+=int(prediction['supported'])
            errors.append((prediction['p']-info['success'])**2)
            ctx={'route':action,'load':obs['load'],**obs[action]}
            model.update(ctx,info['success'])
        if save_trace:
            trace.append({'index':i,'public_observation':obs,'policy_action':action,
                          'public_outcome':info,'selected_prediction':preds.get(action),
                          # Offline ground truth for scientific scoring only:
                          'mechanism_offline_not_policy_input':world._mode(i),
                          'all_potential_outcomes_offline_not_policy_input':{
                              a:world.counterfactual(a,gate_index=i)
                              for a in ('short','long','safe')}})
    result=world.result()
    row={'seed':int(seed),'family':family,'policy':policy,
         'completed':result['completed'],'total_cost':result['total_cost'],
         'budget':budget,'gates':world.n_gates,'initial_action':initial,
         'risky_actions':n_risky,'failed_risky_actions':n_failed,
         'predictive_queries':model.n_queries if model else 0,
         'unsupported_queries':model.n_unsupported if model else 0,
         'feedback_updates':model.n_feedback if model else 0,
         'selected_action_prediction_n':n_pred,
         'selected_action_supported_n':n_supported,
         'selected_action_brier':round(statistics.mean(errors),6) if errors else None}
    return row,trace


def mean(values):return sum(values)/len(values) if values else float('nan')


def summarize(rows):
    groups=defaultdict(list)
    for r in rows:groups[(r['family'],r['policy'])].append(r)
    result=[]
    for (family,policy),group in sorted(groups.items()):
        result.append({'family':family,'policy':policy,'n':len(group),
          'success_rate':round(mean([r['completed'] for r in group]),6),
          'mean_cost':round(mean([r['total_cost'] for r in group]),4),
          'mean_failed_risky':round(mean([r['failed_risky_actions'] for r in group]),4),
          'mean_feedback_updates':round(mean([r['feedback_updates'] for r in group]),4),
          'mean_queries':round(mean([r['predictive_queries'] for r in group]),4),
          'unsupported_query_rate':round(sum(r['unsupported_queries'] for r in group)/
                                          max(1,sum(r['predictive_queries'] for r in group)),6)})
    return result


def paired_primary(rows, primary_families=('short_jam','long_jam','load_penalty'),bootstrap=1000):
    """Repeat-clustered paired bootstrap. With few training repeats it is exploratory."""
    keyed=defaultdict(dict)
    for row in rows:
        if row['family'] not in primary_families:continue
        # Seed includes the repeat namespace; repeated trained runs are clustered.
        keyed[(row['repeat'],row['family'],row['episode_seed'])][row['policy']]=row
    pairs=[]
    for (rep,family,episode_seed),d in keyed.items():
        if all(x in d for x in ('screened','unmasked','heuristic','random_size_mask','oracle')):
            pairs.append({'repeat':rep,'family':family,'episode_seed':episode_seed,
                          'success_delta':d['screened']['completed']-d['unmasked']['completed'],
                          'cost_delta':d['screened']['total_cost']-d['unmasked']['total_cost'],
                          'vs_heuristic':d['screened']['completed']-d['heuristic']['completed'],
                          'vs_random_mask':d['screened']['completed']-d['random_size_mask']['completed'],
                          'oracle_success':d['oracle']['completed']})
    if not pairs:raise ValueError('No matched primary pairs')
    by_rep=defaultdict(list)
    for p in pairs:by_rep[p['repeat']].append(p)
    reps=sorted(by_rep)
    # Sample independent training repeats first, then paired environment seeds
    # WITHIN each sampled repeat. This retains paired arms and seed blocks.
    rng=random.Random(1337013)
    boot=[];boot_cost=[]
    for _ in range(int(bootstrap)):
        chosen=[]
        for _ in reps:
            rep=rng.choice(reps)
            choices=by_rep[rep]
            chosen.extend(rng.choices(choices,k=len(choices)))
        boot.append(mean([p['success_delta'] for p in chosen]))
        boot_cost.append(mean([p['cost_delta'] for p in chosen]))
    def interval(samples):
        samples=sorted(samples)
        return [round(samples[int((len(samples)-1)*0.025)],6),
                round(samples[int((len(samples)-1)*0.975)],6)]
    return {'matched_episode_seed_blocks':len(pairs),
         'training_repeat_clusters':len(reps),
         'screened_minus_unmasked_success':round(mean([p['success_delta'] for p in pairs]),6),
         'success_diff_repeat_cluster_bootstrap_ci95_exploratory':interval(boot),
         'screened_minus_unmasked_cost':round(mean([p['cost_delta'] for p in pairs]),6),
         'cost_diff_repeat_cluster_bootstrap_ci95_exploratory':interval(boot_cost),
         'screened_minus_heuristic_success':round(mean([p['vs_heuristic'] for p in pairs]),6),
         'screened_minus_random_mask_success':round(mean([p['vs_random_mask'] for p in pairs]),6),
         'bootstrap_draws':int(bootstrap),
         'interpretation':'Exploratory: only a small number of independent training repeats; nested paired blocks, not independent policy runs.'}


def same_context_decisions(training,parents,seed,family):
    """Offline common-context action comparison, without updating either policy.

    This is NOT a comparison of online actions after histories diverge.
    """
    world=RouteWorld(seed,family)
    a=OutcomeModel(training,parents,online=False)
    b=OutcomeModel(training,FEATURES,online=False)
    out=[]
    for gate in world.gates:
        obs=gate.public()
        act_a,_,_=greedy_action(obs,a)
        act_b,_,_=greedy_action(obs,b)
        out.append({'seed':seed,'family':family,'index':gate.index,
                    'screened_frozen_action':act_a,'unmasked_frozen_action':act_b,
                    'different':int(act_a!=act_b)})
    return out


def source_hashes(src):
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(src).glob('*.py'))}


def run(args):
    start=time.monotonic()
    root=Path(args.output_dir)
    if root.exists():
        if any(root.iterdir()):raise RuntimeError('Refusing to overwrite a nonempty result folder')
    root.mkdir(parents=True,exist_ok=True)
    if int(args.repeats)<2 or int(args.seeds)<5:raise ValueError('Pilot requires >=2 training repeats, >=5 seeds')
    if int(args.train)<100:raise ValueError('Too few training records')
    prereg={'patch':'013','run_type':'exploratory_mechanism_route_pilot',
       'environment':'custom 8-gate synthetic route mechanism sandbox (NOT native BabyAI/MiniGrid)',
       'causal_hypothesis':'invariant screened parents improve online decisions under held-out shifts',
       'primary_families':['short_jam','long_jam','load_penalty'],
       'negative_control_family':'paint_flip_only',
       'primary_metric':'paired success rate screened minus unmasked on shift families',
       'secondary_metrics':['total cost','failed risky actions','support rate',
           'frozen common-context action disagreements','in-episode online updates'],
       'models':'same beta-Bernoulli tabular update and effective prior strength; input parent sets differ',
       'independent_training_repeats':int(args.repeats),'evaluation_seeds_per_family_per_repeat':int(args.seeds),
       'training_rows_per_repeat':int(args.train),
       'training_seed_base':int(args.train_seed_base),'evaluation_seed_base':int(args.eval_seed_base),
       'intervention_trials_per_feature_per_repeat':int(args.screen_trials),
       'budget':int(args.budget),'min_practical_success_gain_preregistered':0.05,
       'claim_gate':'For positive *pilot* signal: point estimate >=0.05 AND exploratory CI lower >0, with action differences; not a Q1 claim.',
       'randomization':'SHA-256 keyed independent exogenous outcomes by seed,gate,action',
       'test_time_privileged_info_for_operational_policies':False,
       'oracle_has_hidden_mechanism':True,
       'no_posthoc_family_selection':True}
    write_json(root/'PREREGISTRATION.json',prereg)
    write_json(root/'SOURCE_SHA256.json',source_hashes(Path(__file__).parent))
    all_rows=[];all_comp=[];screens=[];common=[]
    for rep in range(int(args.repeats)):
        train_seed=int(args.train_seed_base)+rep*197
        train=training_data(args.train,train_seed)
        screen=intervention_parent_screen(train_seed+991,int(args.screen_trials))
        screens.append({'repeat':rep,'training_seed':train_seed,**screen})
        parents=screen['selected_parents']
        # Do not silently override failed feature discovery.
        if 'material' not in parents or 'load' not in parents or 'paint' in parents:
            raise RuntimeError('Parent intervention screen failed specified positive/negative controls; no test evaluation')
        for family_idx,family in enumerate(FAMILIES):
            for j in range(int(args.seeds)):
                seed=int(args.eval_seed_base)+rep*100000+family_idx*10000+j
                for policy in ARMS:
                    row,trace=evaluate_episode(seed,family,policy,train,parents,
                                               budget=args.budget,save_trace=j<args.traces_per_family)
                    row['repeat']=rep;row['episode_seed']=j
                    all_rows.append(row)
                    if trace:
                        write_json(root/'traces'/f'rep{rep}_{family}_{j}_{policy}.json',
                                   {'summary':row,'trajectory':trace,
                                    'nonoracle_agent_has_hidden_mode':False,
                                    'offline_counterfactuals_are_simulator_truth':True})
                common.extend({'repeat':rep,**r} for r in same_context_decisions(train,parents,seed,family))
        print(f'[013] Trained repeat {rep+1}/{args.repeats}: parents={parents} '
              f'screen effects={screen["effects"]}',flush=True)
    write_csv(root/'episodes.csv',all_rows)
    write_csv(root/'COMMON_CONTEXT_DECISIONS.csv',common)
    write_json(root/'INTERVENTION_PARENT_SCREEN.json',screens)
    summary=summarize(all_rows)
    write_csv(root/'summary.csv',summary)
    primary=paired_primary(all_rows,bootstrap=args.bootstrap)
    decisions={
      'common_context_n':len(common),
      'common_context_differences':sum(r['different'] for r in common),
      'common_context_difference_rate':round(mean([r['different'] for r in common]),6),
      'first_decision_pair_n':0,'first_decision_differences':0}
    for (rep,family,j),pair in group_paired(all_rows).items():
        if 'screened' in pair and 'unmasked' in pair:
            decisions['first_decision_pair_n']+=1
            decisions['first_decision_differences']+=int(
                pair['screened']['initial_action']!=pair['unmasked']['initial_action'])
    write_json(root/'ACTION_DIFFERENCES.json',decisions)
    operational_pilot_signal=(primary['screened_minus_unmasked_success']>=0.05 and
                             primary['success_diff_repeat_cluster_bootstrap_ci95_exploratory'][0]>0 and
                             decisions['common_context_differences']>0)
    status={'patch':'013','completed':True,'validation_mode':'local synthetic decision-mechanism pilot',
            'total_policy_episodes':len(all_rows),
            'distinct_test_contexts':args.repeats*args.seeds*len(FAMILIES),
            'environment_families':list(FAMILIES),
            'screen_learned_from_paired_training_interventions':True,
            'primary':primary,'decision_differences':decisions,
            'positive_pilot_signal_under_preregistered_gate':operational_pilot_signal,
            'identified_structural_causal_model':False,'babyai_transfer_validated':False,
            'qwen_image_driven_policy_validated':False,'published_baselines_reproduced':False,
            'independent_train_repeat_clusters':args.repeats,
            'ready_for_q1_submission':False,
            'runtime_seconds':round(time.monotonic()-start,3)}
    write_json(root/'DECISION013_RESULTS.json',{'summary':summary,'primary':primary,'screening':screens,
                                                  'decision_differences':decisions})
    write_json(root/'DECISION013_STATUS.json',status)
    report=['# CausaVeri-Agent — Patch 013: Controlled causal-decision pilot','',
      '**Experimental result: NOT a BabyAI transfer test or journal-submission certificate.**','',
      '## Design and integrity','',
      '- Eight sequential route choices per episode; short, long and safe routes have distinct success and cost tradeoffs.',
      '- The hidden action mechanism can change mid-episode; policies receive only public material, load, paint, and action outcome.',
      '- Spurious paint correlations reverse at shift; the paint-only scenario is a negative-control condition.',
      '- Outcomes use exogenous SHA-256 keyed potential outcomes, shared across policies on matched environment seeds.',
      '- Screening uses paired training interventions; it is not recovery of an SCM from unknown latent data.',
      '- Screened and unmasked policy learners use identical train cases, Bayesian update rules, and per-episode feedback access, but different input feature sets.',
      '- Oracle sees the hidden mechanism and is an unattainable upper bound for **expected route cost**, not an operational baseline.',
      f'- Independent training repeats: {args.repeats}. Evaluation seeds per family per repeat: {args.seeds}.',
      f'- Total policy episodes: {len(all_rows)}, distinct generated task instances: {status["distinct_test_contexts"]}.','',
      '## Preregistered primary endpoint (3 mechanism-change families)','',
      f'- Screened minus unmasked success: **{primary["screened_minus_unmasked_success"]:+.4f}** (positive favors screened).',
      f'- Exploratory repeat-cluster bootstrap 95% interval: **{primary["success_diff_repeat_cluster_bootstrap_ci95_exploratory"]}**.',
      f'- Screened minus unmasked total cost: **{primary["screened_minus_unmasked_cost"]:+.3f}** (negative favors screened).',
      f'- Screened minus heuristic success: {primary["screened_minus_heuristic_success"]:+.4f}.',
      f'- Screened minus random-size-mask success: {primary["screened_minus_random_mask_success"]:+.4f}.','',
      '## Decision discrimination','',
      f'- Shared public-context frozen decisions differed **{decisions["common_context_differences"]} / {decisions["common_context_n"]}** times.',
      f'- Initial online decision differences: **{decisions["first_decision_differences"]} / {decisions["first_decision_pair_n"]}** paired instances.',
      '- Do not compare online action indices after policies have accumulated different feedback histories as if they shared the same state.','',
      '## Outcome by regime','',
      '| Mechanism family | Policy | N | Success | Mean cost | Unsupported query rate |',
      '|---|---|---:|---:|---:|---:|']
    for rec in summary:
        report.append(f'| {rec["family"]} | {rec["policy"]} | {rec["n"]} | '
                      f'{rec["success_rate"]:.1%} | {rec["mean_cost"]:.2f} | '
                      f'{rec["unsupported_query_rate"]:.1%} |')
    report+=['','## Prespecified pilot gate and limitations','',
       f'- Positive exploratory pilot signal: **{operational_pilot_signal}**. This is not a publication gate.',
       '- This task is a designed mechanism-route sandbox, not native MiniGrid, full BabyAI, or six-agent multimodal transfer.',
       '- The synthetic outcome mechanism is known to the simulator; parent-screen validity here is a positive control, not causal discovery in general environments.',
       '- The comparison uses same Bayesian learner class but feature counts and effective sample sizes differ, so model-capacity matching remains incomplete.',
       '- Limited independent training repeats produce wide/fragile intervals; these cannot establish robust significance or novel algorithmic superiority.',
       '- The selected-action Brier scores are policy-conditional and MUST NOT be compared as if evaluated on identical observations.',
       '- No external baseline reproduction, image generalization, Qwen3-VL autonomy, or Q1 journal verification was conducted.',
       '- Regardless of a positive pilot, next: transfer intervention protocol and decision-difference instrumentation into valid BabyAI tasks; scale independent repeats and published baselines.',
       '']
    (root/'DECISION013_REPORT.md').write_text('\n'.join(report),encoding='utf-8')
    print(f'[013/COMPLETE] {root / "DECISION013_REPORT.md"}',flush=True)
    print(f'[013/RESULT] screened-unmasked success diff={primary["screened_minus_unmasked_success"]:+.4f}, '
          f'common-context disagreements={decisions["common_context_differences"]}; '
          f'pilot_gate={operational_pilot_signal}',flush=True)
    print('[013/NOTICE] No causal discovery, native BabyAI transfer, or publication-readiness claim.',flush=True)
    return status


def group_paired(rows):
    data=defaultdict(dict)
    for row in rows:
        data[(row['repeat'],row['family'],row['episode_seed'])][row['policy']]=row
    return data


def parse(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument('--output-dir',required=True)
    ap.add_argument('--repeats',type=int,default=4)
    ap.add_argument('--seeds',type=int,default=60)
    ap.add_argument('--train',type=int,default=1500)
    ap.add_argument('--screen-trials',type=int,default=900)
    ap.add_argument('--budget',type=int,default=40)
    ap.add_argument('--train-seed-base',type=int,default=11013000)
    ap.add_argument('--eval-seed-base',type=int,default=41000000)
    ap.add_argument('--bootstrap',type=int,default=800)
    ap.add_argument('--traces-per-family',type=int,default=2)
    return ap.parse_args(argv)


if __name__=='__main__':
    run(parse())
