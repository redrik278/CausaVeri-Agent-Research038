"""One-run/resumable technical adjudication. Never writes manuscripts."""
from __future__ import annotations
import argparse,json,sys,traceback
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from .physics import FAMILIES
from .gates import decide
from causaveri036.main import reference,store,load,TRAINING_SHA

def _report(out,status):
    lines=['# Research 037 — final consolidated technical evidence review','',
       f'- Run ID: `{status["run_id"]}`.',
       f'- Computational execution complete: **{status["execution_complete"]}**.',
       f'- Original ambitious scientific claims supported: **{status["all_objectives_supported"]}**.',
       '- Prior Research 034/035/036 results and neural checkpoints reused without retraining.',
       '- This package never writes a manuscript.','',
       '| Stage | Completed | Blocker or state |','|---|---|---|']
    for name,stage in status['stages'].items():
        lines.append(f'| {name} | {stage.get("completed",False)} | {str(stage.get("blocker",stage.get("state","see status")))[:180]} |')
    lines+=['','## Scientific gates','']
    for name,value in status['scientific_gates'].items():lines.append(f'- {name}: **{value}**')
    native=status['stages'].get('new_mechanisms',{})
    if native.get('completed'):
        lines+=['','## New procedural rule comparisons','',
               '| Mixture42 minus comparator | Mean penalized cost | Exploratory repeat-cluster 95% CI |',
               '|---|---:|---|']
        for arm,record in native['stats']['comparisons'].items():
            cost=record['cost_delta'];lines.append(f'| {arm} | {cost["mean"]:+.4f} | {cost["repeat_cluster_ci95"]} |')
    visual=status['stages'].get('visual',{})
    if visual.get('completed'):
        lines+=['','## Qwen attribution','',
               f'- Raw Qwen-only successes: {visual.get("qwen_only_successes",0)}.',
               f'- Hybrid rule-based overrides: {visual.get("qwen_guard_overrides",0)}.',
               f'- Qwen semantic changes to template planner: {visual.get("qwen_semantic_action_changes",0)}.',
               '- No hybrid success is counted as unassisted Qwen autonomy.']
    lines+=['','## Boundaries that code cannot remove','',
       '- New simulator rules are *researcher-designed*; without outside-authored test definitions, independent mechanism generalization is NOT certified.',
       '- An intervention response in an engineered native world is not proof of identification of an unknown SCM.',
       '- Previous PPO used different observations and budget; the 42-scalar MLP comparison is not a published PPO reproduction.',
       '- External images require third-party acquisition, annotations and independent provenance review; no renderer output can replace them.',
       '- The causal/planning experiment still gives all candidate planners the known public route map and initial pose.',
       '- Five independent training repeats give exploratory rather than definitive uncertainty.',
       '- Any missing external evidence stays missing; a successful software run does not justify causal or Q1 superiority claims.',
       '', '## Next action','',
       'Inspect the recorded positive and negative evidence; do not tune against the locked test run or relabel negative results.']
    (out/'MASTER037_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')

def run(args):
    root=Path(args.project).resolve()
    runs=root/'validation_037'/'runs'
    if args.resume_run:
        out=Path(args.resume_run).resolve()
        if out.parent!=runs.resolve():raise ValueError('resume directory must lie in validation_037/runs')
        status=load(out/'MASTER037_STATUS.json')
        old=status['protocol']
        for name in ('repeats','seeds','budget','bootstrap','babyai_seeds','intervention_seeds','rgb_train','qwen_seeds','qwen_steps'):
            if int(old[name])!=int(getattr(args,name)):raise ValueError('resume changes fixed budget: '+name)
        if old['training_sha256']!=TRAINING_SHA:raise ValueError('training provenance differs on resume')
        if bool(old['qwen_requested'])!=bool(args.enable_qwen):raise ValueError('Qwen mode changed during resume')
        if str(old['external_dataset'])!=str(args.external_dataset):raise ValueError('external dataset changed during resume')
    else:
        runid='research037-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid4().hex[:6]
        out=runs/runid;out.mkdir(parents=True,exist_ok=False)
        protocol={'repeats':args.repeats,'seeds':args.seeds,'budget':args.budget,
                  'bootstrap':args.bootstrap,'babyai_seeds':args.babyai_seeds,
                  'intervention_seeds':args.intervention_seeds,'rgb_train':args.rgb_train,
                  'qwen_seeds':args.qwen_seeds,'qwen_steps':args.qwen_steps,
                  'external_dataset':args.external_dataset,
                  'qwen_requested':args.enable_qwen,
                  'training_sha256':TRAINING_SHA,
                  'novel_rule_families':FAMILIES,
                  'native_test_seed_prefix':370000000,
                  'visual_test_seed_prefix':373000000,
                  'custom_rules_author_independent':False,
                  'no_hidden_mechanism_labels_to_planner':True,
                  'published_PPO_fully_matched':False,
                  'manuscript_in_scope':False,
                  'predeclared_before_evaluating_new_test_seeds':True}
        status={'run_id':runid,'protocol':protocol,'stages':{},'errors':{},
                'execution_complete':False,'all_objectives_supported':False,
                'scientific_verdict':'NOT_EVALUATED','scientific_gates':{}}
        store(out/'PROTOCOL037.json',protocol)
        store(out/'MASTER037_STATUS.json',status)
    def save():store(out/'MASTER037_STATUS.json',status)
    def stage(name,action):
        if status['stages'].get(name,{}).get('completed'):
            print(f'[037/REUSE] {name} complete, not repeating',flush=True);return
        print(f'[037/START] {name}',flush=True)
        try:
            result=action();status['stages'][name]=result
            if result.get('completed'):status['errors'].pop(name,None)
            else:status['errors'][name]=str(result.get('blocker','stage incomplete'))
        except Exception as exc:
            reason=f'{type(exc).__name__}: {exc}'
            status['stages'][name]={'completed':False,'blocker':reason}
            status['errors'][name]=reason
            (out/f'{name}_ERROR.txt').write_text(traceback.format_exc(),encoding='utf8')
        save()
    training,digest=reference(root)
    if len({r['repeat'] for r in training})<args.repeats:raise RuntimeError('not enough immutable independent training repeats')
    stage('prior_evidence_and_fairness',lambda:__import__('causaveri037.fairness',fromlist=['audit']).audit(root,out/'fairness'))
    if args.mode in ('all','native'):
        from .native import evaluate
        stage('new_mechanisms',lambda:evaluate(out/'native',training,args.repeats,args.seeds,
                  args.budget,args.babyai_seeds,args.bootstrap))
        from .interventions import run as intervene
        stage('controlled_interventions',lambda:intervene(out/'interventions',args.repeats,args.intervention_seeds))
    if args.mode in ('all','vision'):
        from .visual import run as vision_run
        stage('visual',lambda:vision_run(out/'visual',root,args.enable_qwen,args.auto_start_qwen,
            args.rgb_train,args.qwen_seeds,args.qwen_steps,args.vlm_timeout))
    if args.mode in ('all','external'):
        from causaveri035.main import external_evaluation
        stage('external',lambda:external_evaluation(root,out/'external',args.external_dataset,
                    allow_server=bool(args.external_dataset and args.enable_qwen),
                    auto_start_qwen=args.auto_start_qwen,timeout=args.vlm_timeout))
    native=status['stages'].get('new_mechanisms',{})
    old=native.get('stats',{}).get('comparisons',{})
    ci={arm:v['cost_delta']['repeat_cluster_ci95'] for arm,v in old.items()}
    vis=status['stages'].get('visual',{})
    ext=status['stages'].get('external',{})
    fairness=status['stages'].get('prior_evidence_and_fairness',{})
    flags=decide(ci,vis.get('qwen_only_successes',0)>0,
                ext.get('independent_sources_verified',False),
                fairness.get('published_benchmark_fairness_demonstrated',False),
                False,False)
    status['scientific_gates']=flags
    status['all_objectives_supported']=flags['all_supported']
    status['scientific_verdict']='ALL_EVIDENCED' if flags['all_supported'] else 'NO_GO_FOR_ALL_ORIGINAL_CLAIMS'
    needed={
      'all':('prior_evidence_and_fairness','new_mechanisms','controlled_interventions','visual','external'),
      'native':('prior_evidence_and_fairness','new_mechanisms','controlled_interventions'),
      'vision':('prior_evidence_and_fairness','visual'),
      'external':('prior_evidence_and_fairness','external')
    }[args.mode]
    status['execution_complete']=all(status['stages'].get(k,{}).get('completed') for k in needed)
    save();_report(out,status)
    print('[037/OUTPUT]',out,flush=True)
    print('[037/SCIENCE]',status['scientific_verdict'],flush=True)
    return 0 if status['execution_complete'] else 2

def main(argv=None):
    p=argparse.ArgumentParser(description='Consolidated technical campaign; manuscripts excluded')
    p.add_argument('--project',required=True)
    p.add_argument('--mode',choices=('all','native','vision','external'),default='all')
    p.add_argument('--resume-run',default='')
    p.add_argument('--repeats',type=int,default=5)
    p.add_argument('--seeds',type=int,default=10)
    p.add_argument('--budget',type=int,default=110)
    p.add_argument('--bootstrap',type=int,default=900)
    p.add_argument('--babyai-seeds',type=int,default=3)
    p.add_argument('--intervention-seeds',type=int,default=8)
    p.add_argument('--rgb-train',type=int,default=9)
    p.add_argument('--qwen-seeds',type=int,default=2)
    p.add_argument('--qwen-steps',type=int,default=110)
    p.add_argument('--vlm-timeout',type=int,default=180)
    p.add_argument('--enable-qwen',action='store_true')
    p.add_argument('--auto-start-qwen',action='store_true')
    p.add_argument('--external-dataset',default='')
    args=p.parse_args(argv)
    if args.repeats<3 or min(args.seeds,args.budget,args.bootstrap,args.babyai_seeds,
        args.intervention_seeds,args.rgb_train,args.qwen_seeds,args.qwen_steps,args.vlm_timeout)<1:
        p.error('positive budgets, at least 3 repeats')
    return run(args)

if __name__=='__main__':sys.exit(main())
