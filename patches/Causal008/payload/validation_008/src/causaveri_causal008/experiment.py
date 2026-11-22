"""Real MiniGrid intervention experiment: no simulated benchmark scores.

This patch evaluates component transition predictions and local action choices;
it does NOT transfer the full RGB+VLM+6-agent architecture to BabyAI tasks.
"""
from __future__ import annotations
import argparse,csv,json,random,time,platform
from pathlib import Path
from collections import defaultdict
import numpy as np
from .simulator import (ACTIONS,OUTCOMES,FEATURES,Case,execute,dataset,cases_for_split,
                         simulator_smoke_test,HOLDOUT_CONTEXTS)
from .models import DynamicsEnsemble,metrics,paired_bootstrap_delta


def write_json(path,obj):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_text(json.dumps(obj,indent=2,default=str),encoding='utf-8')


def write_csv(path,rows):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    rows=list(rows)
    if not rows:return
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def evaluate_set(cases,features,labels,screened,unmasked,split,repeat,out):
    ps,us=screened.predict(features),unmasked.predict(features)
    sp,sv=ps;up,uv=us
    rows=[]
    for idx,case in enumerate(cases):
        record={'repeat':repeat,'split':split,'id':idx,'seed':case.seed,
                'regime':case.regime,'action':case.action,'front':case.front,
                'door_state':case.door_state,'carrying':case.carrying,
                'door_color':case.door_color,'front_color':case.front_color}
        for j,target in enumerate(OUTCOMES):
            record[f'y_{target}']=int(labels[idx,j])
            record[f'screened_p_{target}']=round(float(sp[idx,j]),6)
            record[f'unmasked_p_{target}']=round(float(up[idx,j]),6)
            record[f'screened_epistemic_{target}']=round(float(sv[idx,j]),6)
        rows.append(record)
    write_csv(out/f'{split}_repeat{repeat:02d}.csv',rows)
    return {'split':split,'repeat':repeat,'n':len(cases),
            'screened':metrics(labels,sp),'unmasked':metrics(labels,up),
            'paired_brier':paired_bootstrap_delta(labels,sp,up,seed=1990+repeat)}


def counterfactual_eval(cases,screened,unmasked,out,repeat):
    """Two actions on identical deterministic initial state; a controlled potential-outcome pair.

    This is NOT abduction of unobserved exogenous noise from stochastic data.
    """
    rng=random.Random(9181+repeat)
    rows=[]
    for i,case in enumerate(cases):
        a,b=rng.sample(list(ACTIONS),2)
        ca,cb=case.with_action(a),case.with_action(b)
        ya=np.array([execute(ca)[k] for k in OUTCOMES],dtype=float)
        yb=np.array([execute(cb)[k] for k in OUTCOMES],dtype=float)
        x=np.array([ca.features(),cb.features()],dtype=int)
        sp,_=screened.predict(x);up,_=unmasked.predict(x)
        ds=sp[0]-sp[1];du=up[0]-up[1];truth=ya-yb
        rows.append({'repeat':repeat,'id':i,'seed':case.seed,'regime':case.regime,
                     'a':a,'b':b,'target':rng.choice(OUTCOMES),
                     'true_delta':json.dumps([round(v,4) for v in truth]),
                     'screened_delta':json.dumps([round(v,4) for v in ds]),
                     'unmasked_delta':json.dumps([round(v,4) for v in du]),
                     'screened_mae':round(float(np.mean(abs(truth-ds))),6),
                     'unmasked_mae':round(float(np.mean(abs(truth-du))),6)})
    write_csv(out/f'counterfactual_repeat{repeat:02d}.csv',rows)
    return {'repeat':repeat,'n':len(rows),
            'screened_mae':round(float(np.mean([r['screened_mae'] for r in rows])),6),
            'unmasked_mae':round(float(np.mean([r['unmasked_mae'] for r in rows])),6),
            'notes':'Paired deterministic simulator interventions; not identified stochastic SCM counterfactuals'}


def action_eval(cases,screened,unmasked,out,repeat):
    """One-step planner test: select action predicted to cause target outcome.

    None of the planners can see true alternative action outcomes. Post-hoc
    evaluation queries all actions using independent resets of same context.
    """
    rng=random.Random(7200+repeat)
    rows=[]
    for i,case in enumerate(cases):
        desired=rng.choice(OUTCOMES)
        j=OUTCOMES.index(desired)
        actions=[case.with_action(a) for a in ACTIONS]
        x=np.array([c.features() for c in actions])
        sp,_=screened.predict(x);up,_=unmasked.predict(x)
        chosen_s=int(ACTIONS[int(np.argmax(sp[:,j]))])
        chosen_u=int(ACTIONS[int(np.argmax(up[:,j]))])
        # True potential outcomes are used for SCORING only.
        y_true={a:execute(case.with_action(a))[desired] for a in ACTIONS}
        rows.append({'repeat':repeat,'id':i,'split':'heldout','target':desired,
                     'screened_action':chosen_s,'unmasked_action':chosen_u,
                     'screened_success':int(y_true[chosen_s]),
                     'unmasked_success':int(y_true[chosen_u]),
                     'oracle_achievable':int(max(y_true.values())),
                     'actions_disagree':int(chosen_s!=chosen_u)})
    write_csv(out/f'action_repeat{repeat:02d}.csv',rows)
    ach=[r for r in rows if r['oracle_achievable']]
    return {'repeat':repeat,'n_cases':len(rows),'n_achievable':len(ach),
            'screened_success_if_achievable':round(float(np.mean([r['screened_success'] for r in ach])),5) if ach else None,
            'unmasked_success_if_achievable':round(float(np.mean([r['unmasked_success'] for r in ach])),5) if ach else None,
            'decision_disagreements':sum(r['actions_disagree'] for r in rows)}


def run(args):
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    print('[008] Testing *actual* MiniGrid controlled interventions ...',flush=True)
    simulator_smoke_test()
    results=[];counterfactuals=[];actions=[];graphs=[]
    for rep in range(args.repeats):
        print(f'[008] Repeat {rep+1}/{args.repeats}: independent episode/intervention seeds',flush=True)
        # Seed blocks do not overlap. No transition from a held-out context is
        # used for fitting, parent selection, or calibration diagnostics.
        origin=2000+rep*100
        specs={'train':(args.train,origin+1),'structure':(args.structure,origin+2),
               'calibration':(args.calibration,origin+3),'iid':(args.test,origin+4),
               'heldout':(args.heldout,origin+5),'shift':(args.shift,origin+6)}
        sets={}
        for split,(size,seed) in specs.items():
            cs=cases_for_split(split,size,seed)
            xx,yy=dataset(cs)
            sets[split]=(cs,xx,yy)
        _,tx,ty=sets['train'];_,sx,sy=sets['structure']
        screened=DynamicsEnsemble(seed=rep*100+23,k=args.ensemble,screened=True).fit(tx,ty,sx,sy)
        unmasked=DynamicsEnsemble(seed=rep*100+23,k=args.ensemble,screened=False).fit(tx,ty)
        graphs.append({'repeat':rep,'screened':screened.graph_report(),
                       'unmasked':unmasked.graph_report(),
                       'known_contexts_withheld':[list(c) for c in sorted(HOLDOUT_CONTEXTS)]})
        # Calibration data is not used to train or select parents.
        for split in ('calibration','iid','heldout','shift'):
            cs,xx,yy=sets[split]
            val=evaluate_set(cs,xx,yy,screened,unmasked,split,rep,out/'records')
            results.append(val)
            print(f'  {split}: n={val["n"]} screened Brier={val["screened"]["macro_brier"]:.4f} '
                  f'baseline Brier={val["unmasked"]["macro_brier"]:.4f}',flush=True)
        cfcs=sets['heldout'][0][:args.counterfactual]
        counterfactuals.append(counterfactual_eval(cfcs,screened,unmasked,out/'records',rep))
        actions.append(action_eval(sets['heldout'][0][:args.action_cases],screened,unmasked,out/'records',rep))
    runtime=round(time.monotonic()-start,2)
    result={'patch':'008','evaluation':'controlled MiniGrid interventions',
            'runtime_seconds':runtime,'repeats':args.repeats,'results':results,
            'counterfactuals':counterfactuals,'one_step_action_selection':actions,
            'model_graphs':graphs,'model_type':'factorized bootstrap trees with predictive parent screening',
            'dataset_split':'independent seeded simulator interventions and held-out context triples',
            'causal_identification_proven':False,
            'general_stochastic_counterfactual_identification':False,
            'full_babyai_six_agent_transfer':False,
            'image_only_vlm_grounding_solved':False,
            'ready_for_submission':False}
    write_json(out/'CAUSAL008_RESULTS.json',result)
    write_json(out/'CAUSAL008_STATUS.json',{
        'completed_controlled_minigrid_interventions':True,
        'learned_predictive_parent_screen':True,
        'matched_noncausal_comparator':True,
        'heldout_intervention_contexts_evaluated':True,
        'explicit_jammed_door_shift_evaluated':True,
        'calibration_diagnostics':True,
        'paired_deterministic_action_interventions':True,
        'causal_identification_proven':False,
        'full_babyai_six_agent_transfer':False,
        'published_baselines_reproduced':False,
        'literature_novelty_review':False,
        'ready_for_submission':False})
    render_report(result,out)
    print('[008] Finished. Actual results saved:',out,flush=True)
    print('[008] IMPORTANT: Not a causal-identification proof or submission-ready manuscript.',flush=True)
    return result


def render_report(result,out):
    lines=['# CausaVeri-Agent — Patch 008: Interventional Dynamics and Causal-Parent Screening','',
           '**Exploratory controlled simulation experiment; NOT a submission-ready causal discovery result.**','',
           '## Method','',
           '- Real MiniGrid transition execution (`MiniGrid-Empty-6x6-v0`) with controlled starting states.',
           '- Training, parent-screening, calibration, IID test, unseen-context test and custom jammed-door mechanism-shift cases use disjoint seeds.',
           '- Screened factorized transition models and unmasked models use matched depth, minimum leaf size, bootstrap members and training cases.',
           '- Predictive parent selection uses a *separate* structure-validation split; it is not a proof of causal graph identifiability.',
           '- Held-out contexts are unseen combinations of manipulated preconditions. Jammed door is a **modified test mechanism**, not native MiniGrid.',
           '- Paired counterfactuals here are deterministic simulator intervention pairs, not identified stochastic individual-level counterfactuals.',
           '', '## Results', '',
           '| Set | Repeat | N | Screened macro Brier ↓ | Unmasked macro Brier ↓ | Paired Δ (unmasked−screened) [95% exploratory CI] |',
           '|---|---:|---:|---:|---:|---|']
    for r in result['results']:
        p=r['paired_brier']
        lines.append(f'| {r["split"]} | {r["repeat"]} | {r["n"]} | {r["screened"]["macro_brier"]:.5f} | '
                     f'{r["unmasked"]["macro_brier"]:.5f} | {p["unmasked_minus_screened_brier"]:+.5f} '
                     f'[{p["ci95"][0]:+.5f}, {p["ci95"][1]:+.5f}] |')
    lines += ['', '## Deterministic paired interventions', '',
              '| Repeat | Pairs | Screened delta MAE ↓ | Unmasked delta MAE ↓ |',
              '|---:|---:|---:|---:|']
    for r in result['counterfactuals']:
        lines.append(f'| {r["repeat"]} | {r["n"]} | {r["screened_mae"]:.5f} | {r["unmasked_mae"]:.5f} |')
    lines += ['', '## One-step local action selection (held-out context triples)', '',
              '| Repeat | Cases | Achievable goals | Screened success | Unmasked success | Action disagreements |',
              '|---:|---:|---:|---:|---:|---:|']
    for a in result['one_step_action_selection']:
        lines.append(f'| {a["repeat"]} | {a["n_cases"]} | {a["n_achievable"]} | '
                     f'{a["screened_success_if_achievable"]} | '
                     f'{a["unmasked_success_if_achievable"]} | {a["decision_disagreements"]} |')
    lines += ['', '## Important limitations', '',
              '1. MiniGrid starting states are constructed using privileged simulator control **for causal data collection only**.',
              '2. Selected parents are predictive intervention dependencies. Latent confounders and graph equivalence are not resolved.',
              '3. The jammed door is a designed out-of-distribution perturbation. Untrained models are not expected to automatically infer its existence.',
              '4. This is not full BabyAI long-horizon task success or transfer of the six-agent multimodal architecture.',
              '5. No large-scale baseline reproduction, novel causal-algorithm claim, or journal-submission certificate is made.',
              '6. Bootstrap uncertainty and ten-bin calibration summaries are exploratory and do not establish valid probabilistic coverage.',
              '', '## Next required milestone', '',
              'Integrate a learned intervention-conditioned transition mechanism into the BabyAI controller; assess whether it **changes decisions** under controlled environment shifts, while keeping perception ablations and strong baselines separate.', '']
    (out/'CAUSAL008_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')


def main():
    p=argparse.ArgumentParser(description='CausaVeri Patch 008: controlled MiniGrid intervention experiment')
    p.add_argument('--out',required=True)
    p.add_argument('--repeats',type=int,default=3)
    p.add_argument('--train',type=int,default=550)
    p.add_argument('--structure',type=int,default=200)
    p.add_argument('--calibration',type=int,default=200)
    p.add_argument('--test',type=int,default=300)
    p.add_argument('--heldout',type=int,default=180)
    p.add_argument('--shift',type=int,default=180)
    p.add_argument('--counterfactual',type=int,default=70)
    p.add_argument('--action-cases',type=int,default=90)
    p.add_argument('--ensemble',type=int,default=5)
    args=p.parse_args()
    if min(args.repeats,args.train,args.structure,args.calibration,args.test,args.heldout,
           args.shift,args.counterfactual,args.action_cases,args.ensemble)<1:
        p.error('All count arguments must be positive')
    if args.counterfactual>args.heldout or args.action_cases>args.heldout:
        p.error('Counterfactual and action sample sizes must not exceed heldout sample size')
    run(args)

if __name__=='__main__':main()
