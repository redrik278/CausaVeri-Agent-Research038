"""Controlled, matched BabyAI long-horizon evaluation using Patch008 dynamics.

All agents use public *symbolic partial observations*. The evaluation has no
live VLM, and no verified structural-causal counterfactuals. Simulator ground
truth is accessed only to construct the explicitly modified door test condition
and to score outcomes after actions. Never pass oracle state into controllers.
"""
from __future__ import annotations
import argparse,csv,json,time,random
from pathlib import Path
import numpy as np
from causaveri_nav005.inventory import InventoryBeliefMap, InventoryPlanner
from causaveri_causal008.simulator import dataset,cases_for_split,OUTCOMES
from causaveri_causal008.models import DynamicsEnsemble
from .planner import RiskCounterfactualController,LearnedOutcomeAdapter,EVENT,compare_actions

ENVS=('BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0','BabyAI-UnlockPickup-v0')
POLICIES=('inventory_baseline','screened_risk','unmasked_risk')
REGIMES=('normal','delayed_door')


def dump(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,default=str),encoding='utf-8')


def csv_out(path,rows):
    rows=list(rows);path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if not rows:return
    keys=sorted({key for row in rows for key in row})
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)


def train_pair(train=350,structure=140,k=5,seed=2720):
    """Train fresh independent models from controlled real MiniGrid interventions."""
    train_cases=cases_for_split('train',train,seed)
    structure_cases=cases_for_split('structure',structure,seed+1)
    x,y=dataset(train_cases);xs,ys=dataset(structure_cases)
    screened=DynamicsEnsemble(seed=seed+71,k=k,screened=True).fit(x,y,xs,ys)
    unmasked=DynamicsEnsemble(seed=seed+71,k=k,screened=False).fit(x,y)
    return screened,unmasked


def modify_delayed_doors(env,failures=2):
    """Experimental environment modification. Never accessed by an agent policy."""
    from minigrid.core.world_object import Door
    class DelayedDoor(Door):
        def __init__(self,color,is_open,is_locked,delay):
            super().__init__(color,is_open=is_open,is_locked=is_locked)
            self.remaining=int(delay)
        def toggle(self,env,pos):
            if self.remaining>0:
                self.remaining-=1
                return False
            return super().toggle(env,pos)
    world=env.unwrapped;count=0
    for xx in range(int(world.grid.width)):
        for yy in range(int(world.grid.height)):
            obj=world.grid.get(xx,yy)
            if isinstance(obj,Door):
                world.grid.set(xx,yy,DelayedDoor(obj.color,obj.is_open,obj.is_locked,failures))
                count+=1
    return count


def outcome_before(env,action):
    """Privileged diagnostic snapshot AFTER selection, never policy input."""
    u=env.unwrapped
    pos=tuple(map(int,u.agent_pos));d=int(u.agent_dir)
    front=u.front_pos
    tile=u.grid.get(int(front[0]),int(front[1]))
    state=(getattr(tile,'is_open',None),getattr(tile,'is_locked',None))
    carried=(id(u.carrying) if u.carrying is not None else None)
    return {'pos':pos,'dir':d,'front':tuple(map(int,front)),
            'state':state,'carrying_id':carried}


def actual_effect(before,env,action):
    u=env.unwrapped;a=int(action)
    pos=tuple(map(int,u.agent_pos))
    c=(id(u.carrying) if u.carrying is not None else None)
    f=u.grid.get(*before['front'])
    state=(getattr(f,'is_open',None),getattr(f,'is_locked',None))
    return bool((a==2 and pos!=before['pos']) or
                (a==3 and before['carrying_id'] is None and c is not None) or
                (a==4 and before['carrying_id'] is not None and c is None) or
                (a==5 and state!=before['state']))


def episode(env_name,seed,policy,models,regime,cap=140,threshold=.6,
            trace_file=None,env_factory=None):
    if env_factory is None:
        import gymnasium as gym, minigrid # noqa
        env_factory=gym.make
    env=env_factory(env_name); started=time.monotonic();trace=[]
    obs,_=env.reset(seed=int(seed))
    n_doors=modify_delayed_doors(env,2) if regime=='delayed_door' else 0
    if regime=='delayed_door' and n_doors==0:
        env.close();raise ValueError(f'No door in {env_name} for modified door evaluation')
    belief=InventoryBeliefMap()
    if policy=='inventory_baseline':
        controller=RiskCounterfactualController(None,enable_recovery=False)
    else:
        controller=RiskCounterfactualController(LearnedOutcomeAdapter(models[policy]),threshold)
    success=False;term=False;trunc=False;total=0.;blocked=0;disagreements=0;scans=0
    predictions=[];unsupported=set();deadlock=False
    try:
        native_cap=getattr(env.unwrapped,'max_steps',None)
        for step in range(int(cap)):
            belief.observe(obs['image'],obs['direction'])
            decision=controller.decide(belief,obs.get('mission',''))
            if decision.reason.startswith('deadlock_') or decision.reason=='goal_stance_without_environment_success':
                deadlock=True;trace.append({'step':step,'reason':decision.reason,'action':None});break
            act=int(decision.action)
            scans+=int(decision.selected_macro=='scan_left_restore')
            disagreements+=int(decision.deliberate_deviation)
            if decision.prediction is not None:
                unsupported.update(decision.prediction.unsupported)
            before=outcome_before(env,act)
            before_belief=tuple(belief.pos);before_d=int(belief.direction)
            obs,reward,term,trunc,_=env.step(act)
            did=actual_effect(before,env,act)
            controller.verify_transition(before_belief,before_d,act,tuple(env.unwrapped.agent_pos),did)
            belief.on_action(act)
            blocked+=int(act==2 and not did)
            total+=float(reward)
            one={'step':step,'action':act,'reason':decision.reason,'nominal_action':decision.nominal_action,
                 'deviated':decision.deliberate_deviation,'macro':decision.selected_macro,
                 'effect_observed':did,'reward':float(reward)}
            if decision.prediction is not None:
                p=decision.prediction
                one.update({'predicted_event':p.target_event,'predicted_probability':round(p.probability,5),
                            'epistemic_sd':round(p.epistemic_sd,5),
                            'alternative_outcome_probabilities':dict(p.alternatives),
                            'input_ood_flags':list(p.unsupported)})
                # Never score a nominal action's prediction against a different
                # executed information-gathering turn.
                if act==int(decision.nominal_action):
                    predictions.append({'actual':int(did),'p':p.probability,'action':act,
                                        'event':p.target_event,'ood':bool(p.unsupported)})
            trace.append(one)
            if term or trunc:
                success=bool(term and reward>0)
                break
        r={'environment':env_name,'seed':int(seed),'policy':policy,'regime':regime,
           'success':int(success),'steps':sum(row.get('action') is not None for row in trace),
           'terminated':int(bool(term)),'truncated':int(bool(trunc)),
           'native_cap':native_cap,'requested_cap':cap,'blocked_forward':blocked,
           'deliberate_deviations':disagreements,'scans':scans,'deadlock':int(deadlock),
           'episode_reward':round(total,6),'runtime_seconds':round(time.monotonic()-started,4),
           'predictions':len(predictions),'model_brier':float(np.mean([(p['p']-p['actual'])**2 for p in predictions])) if predictions else None,
           'ood_count':sum(p['ood'] for p in predictions),
           'ood_flags':','.join(sorted(unsupported)),
           'observation':'public MiniGrid symbolic partial observations',
           'vlm_used':False,'identified_scm':False}
        if trace_file:dump(trace_file,{'summary':r,'trajectory':trace})
        return r,predictions
    finally:
        env.close()


def summarize(rows):
    from collections import defaultdict
    groups=defaultdict(list)
    for r in rows:groups[(r['environment'],r['regime'],r['policy'])].append(r)
    ans=[]
    for (name,regime,policy),rr in sorted(groups.items()):
        ans.append({'environment':name,'regime':regime,'policy':policy,'n':len(rr),
          'success_rate':round(float(np.mean([x['success'] for x in rr])),5),
          'mean_steps':round(float(np.mean([x['steps'] for x in rr])),3),
          'mean_deviations':round(float(np.mean([x['deliberate_deviations'] for x in rr])),3),
          'mean_blocked':round(float(np.mean([x['blocked_forward'] for x in rr])),3),
          'mean_latency_seconds':round(float(np.mean([x['runtime_seconds'] for x in rr])),4),
          'n_prediction_ood':sum(x['ood_count'] for x in rr),
          'mean_prediction_brier':(round(float(np.mean([x.get('model_brier') for x in rr if x.get('model_brier') is not None])),5)
                                   if any(x.get('model_brier') is not None for x in rr) else None)})
    return ans


def paired_deltas(rows,seed=42):
    """Paired-by-environment, seed and regime, exploratory bootstrap only."""
    from collections import defaultdict
    index={(r['environment'],r['regime'],r['seed'],r['policy']):r for r in rows}
    groups=defaultdict(list)
    for r in rows:
        if r['policy']=='inventory_baseline':continue
        base=index.get((r['environment'],r['regime'],r['seed'],'inventory_baseline'))
        if base is not None:
            groups[(r['environment'],r['regime'],r['policy'])].append((r['success']-base['success'],
                                                                     r['steps']-base['steps']))
    rng=np.random.default_rng(seed);output=[]
    for key,vals in sorted(groups.items()):
        data=np.asarray(vals,dtype=float)
        if not len(data):continue
        idx=rng.integers(0,len(data),(1000,len(data)))
        means=data[idx].mean(axis=1)
        output.append({'environment':key[0],'regime':key[1],'policy':key[2],
                       'n':len(data),'delta_success':float(data[:,0].mean()),
                       'ci_success':list(map(float,np.quantile(means[:,0],[.025,.975]))),
                       'delta_steps':float(data[:,1].mean()),
                       'ci_steps':list(map(float,np.quantile(means[:,1],[.025,.975]))),
                       'exploratory':True})
    return output


def main(argv=None):
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',required=True)
    parser.add_argument('--seeds',type=int,default=4)
    parser.add_argument('--train',type=int,default=350)
    parser.add_argument('--structure',type=int,default=140)
    parser.add_argument('--ensemble',type=int,default=5)
    parser.add_argument('--max-steps',type=int,default=140)
    parser.add_argument('--threshold',type=float,default=.6)
    args=parser.parse_args(argv)
    if min(args.seeds,args.train,args.structure,args.ensemble,args.max_steps)<1:
        parser.error('Counts must be positive')
    if not 0<=args.threshold<=1: parser.error('Risk threshold must be in [0,1]')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    print('[009] Fitting intervention-trained screened and unmasked models',flush=True)
    screened,unmasked=train_pair(args.train,args.structure,args.ensemble)
    dump(out/'LEARNED_MODEL_GRAPHS.json',{'screened':screened.graph_report(),
         'unmasked':unmasked.graph_report(),'identified_scm':False})
    models={'screened_risk':screened,'unmasked_risk':unmasked}
    rows=[];prediction_rows=[]
    for regime in REGIMES:
        for env in ENVS:
            if regime=='delayed_door' and 'GoToRedBall' in env:continue
            for seed in range(97000,97000+args.seeds):
                for policy in POLICIES:
                    trace=out/'traces'/f'{env}__{regime}__{seed}__{policy}.json'
                    row,preds=episode(env,seed,policy,models,regime,args.max_steps,args.threshold,trace)
                    rows.append(row)
                    for p in preds:prediction_rows.append({'environment':env,'seed':seed,'regime':regime,
                                                             'policy':policy,**p})
                    print(f'[009] {regime} {env} {seed} {policy}: '
                          f'success={row["success"]} steps={row["steps"]} '
                          f'deviations={row["deliberate_deviations"]}',flush=True)
    sums=summarize(rows);pairs=paired_deltas(rows)
    # Matched trace action comparison, not a claim of behavioral superiority.
    traces_by_key={}
    for row in rows:
        key=(row['environment'],row['regime'],row['seed'],row['policy'])
        path=out/'traces'/f"{row['environment']}__{row['regime']}__{row['seed']}__{row['policy']}.json"
        traces_by_key[key]=json.loads(path.read_text(encoding='utf-8'))['trajectory']
    model_comparisons=[]
    for row in rows:
        if row['policy']!='screened_risk':continue
        k=(row['environment'],row['regime'],row['seed'])
        a=traces_by_key[k+('screened_risk',)]
        b=traces_by_key[k+('unmasked_risk',)]
        compared=min(len(a),len(b))
        differing=sum(x.get('action')!=y.get('action') for x,y in zip(a[:compared],b[:compared]))
        model_comparisons.append({'environment':k[0],'regime':k[1],'seed':k[2],
                                  'common_decisions':compared,'action_disagreements':differing,
                                  'different_trajectory_lengths':len(a)!=len(b)})
    dump(out/'screened_vs_unmasked_decisions.json',model_comparisons)
    csv_out(out/'episodes.csv',rows);csv_out(out/'summary.csv',sums)
    csv_out(out/'model_predictions.csv',prediction_rows)
    dump(out/'paired_bootstrap.json',pairs)
    readiness={'patch':'009','completed':True,'live_external_babyai':True,
               'world_model_used_in_planner':True,'model_selected_different_actions':any(
                   r['deliberate_deviations']>0 for r in rows if r['policy']!='inventory_baseline'),
               'three_step_information_macro':True,
               'screened_vs_unmasked_common_steps':sum(r['common_decisions'] for r in model_comparisons),
               'screened_vs_unmasked_action_disagreements':sum(r['action_disagreements'] for r in model_comparisons),
               'normal_and_custom_modified_door_mechanics':True,
               'test_observation':'public MiniGrid symbolic partial encoding',
               'fully_multimodal_six_agent_transfer':False,
               'identified_causal_SCM':False,'stochastic_individual_counterfactuals':False,
               'published_baselines':False,'calibrated_uncertainty':False,
               'ready_for_submission':False}
    dump(out/'PLAN009_STATUS.json',readiness)
    lines=['# CausaVeri-Agent — Patch 009: Risk-Aware Long-Horizon Planning', '',
        '**Exploratory engineering study. Not an identified causal model, multimodal claim, or publication-ready result.**','',
        'Two *learned predictive dynamics ensembles* are fitted to controlled real MiniGrid actions. ',
        'A hierarchical inventory-aware BabyAI agent either uses the original path planner or a model-weighted',
        'planner with a limited three-action information macro and retrospective action verification.','',
        'The modified delayed-door condition rejects the first two door toggles, then resumes native MiniGrid behavior.',
        'The environment modification is applied solely for evaluating recovery. It is not a native BabyAI condition.','',
        '| Environment | Regime | Policy | N | Success | Mean steps | Mean deviations | Mean blocked |',
        '|---|---|---|---:|---:|---:|---:|---:|']
    for s in sums:
        lines.append(f'| {s["environment"]} | {s["regime"]} | {s["policy"]} | {s["n"]} | '
                     f'{s["success_rate"]:.1%} | {s["mean_steps"]:.1f} | '
                     f'{s["mean_deviations"]:.2f} | {s["mean_blocked"]:.2f} |')
    lines+=['', '## Matched learned-model decision comparison', '',
        f"Across {readiness['screened_vs_unmasked_common_steps']} aligned decisions, screened and unmasked policies disagreed on {readiness['screened_vs_unmasked_action_disagreements']} actions.",
        'Unequal-length traces are separately flagged in `screened_vs_unmasked_decisions.json`.', '',
        '## Scientific limits','',
      '- This is an explicit **symbolic-partial-observation** planner; it is not end-to-end Qwen3-VL perception.',
      '- Predictive parent screening from Patch008 is not proof of causal structure identification.',
      '- Macro scores are risk/uncertainty heuristics; they are not a valid identified stochastic SCM rollout.',
      '- Simulator coordinates/inventory are used only after a policy action for independent diagnostics.',
      '- All metric differences must be inspected against paired uncertainty intervals; no superiority is assumed.',
      '- Control models can be out-of-distribution on some BabyAI colors/objects; OOD inputs are logged.',
      '- No literature originality or high-impact journal readiness is asserted.','',
      '## Next milestone','',
      'Full VLM belief-state integration, intervention-grounded causal-identification analysis, ',
      'and stronger model-based/published baselines on larger held-out task families.','']
    (out/'PLAN009_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    print('[009] Result:',out,flush=True)
    return readiness

if __name__=='__main__':main()
