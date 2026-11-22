"""One-run technical research campaign. It NEVER writes a manuscript."""
from __future__ import annotations
import argparse,csv,hashlib,json,sys,traceback
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from statistics import mean
from .eval import (load_training_rows,train_models,prequential_evaluate,dump_csv,
                   randomization_interval,compute_evidence_gate)
from .external import inspect_external_dataset,evaluate_external_dataset


def save(path,value):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,indent=2,default=str)+'\n',encoding='utf8')


def reference():return Path(__file__).resolve().parents[2]/'reference'


def replay(out,training,repeats):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    with (reference()/'COMMON_HISTORY028.csv').open(newline='',encoding='utf8') as f:
        heldout=list(csv.DictReader(f))
    subset=[r for r in heldout if int(r['repeat'])<repeats]
    models={rep:train_models(training,rep)[0] for rep in range(repeats)}
    results=prequential_evaluate(subset,models)
    dump_csv(out/'PREQUENTIAL034_REPLAY.csv',results)
    groups=defaultdict(list)
    for r in results:groups[r['policy']].append(r)
    metrics={k:{'n':len(v),'brier':round(mean(x['brier'] for x in v),6),
                'logloss':round(mean(x['logloss'] for x in v),6)} for k,v in groups.items()}
    status={'completed':True,'n_predictions':len(results),'n_shared_contexts':len(subset),
            'metrics':metrics,'causal_effect_proven':False,
            'novel_heldout_data':False,'existing_data_were_used_in_prior_phase2_analysis':True,
            'missing_elapsed_gap_in_source':True,
            'scientific_role':'Post-hoc diagnostic; not a new independent held-out planning result.'}
    save(out/'REPLAY034_STATUS.json',status)
    return status


def fair_baseline_audit(out):
    prior=json.loads((reference()/'MASTER_STATUS028033.json').read_text(encoding='utf8'))
    p=prior.get('scientific_flags',{})
    status={'completed':True,'existing_multi_seed_ppo_executed':bool(p.get('neural_multi_seed_executed')),
            'prior_ppo_retraining_requested':False,'prior_ppo_multi_seed_reused':True,
            'same_training_frames_as_mechanism_learner':False,
            'same_observation_access_as_mechanism_learner':False,
            'new_native_generic20_predictor_access_matched':True,
            'strong_published_neural_fair_comparison_complete':False,
            'scientific_role':'Neural evidence provenance audit. New generic20 is NOT a published neural PPO replication.',
            'blocker':'Need a strong PPO/world-model agent trained and evaluated with same public map, pose, action and interaction budgets, multiple seeds; unsupported by prior checkpoints.'}
    save(Path(out)/'NEURAL_FAIRNESS034_STATUS.json',status)
    return status


def run(args):
    root=Path(args.project).resolve();ref=reference()
    run_id='research034-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid4().hex[:6]
    out=root/'validation_034'/'runs'/run_id
    if out.exists():raise FileExistsError('a run with this ID already exists')
    out.mkdir(parents=True)
    protocol={'name':'CausaVeri independent technical campaign 034','manuscript_writing':False,
              'run_id':run_id,'new_evaluation_seed_prefixes':[98200000,98500000,98700000,98980000,99200000],
              'training_source':'immutable Phase2 TRAINING028.csv from prior run',
              'heldout_mechanisms_previously_exposed_in_project':True,
              'repeats':args.repeats,'seeds':args.seeds,'budget':args.budget,
              'babyai_seeds':args.babyai_seeds,'rgb_seeds':args.rgb_seeds,
              'vision_train':args.vision_train,'qwen_requested':args.qwen,
              'raw_qwen_step_limit':args.raw_qwen_steps,
              'external_dataset_path':args.external_dataset,
              'mode':args.mode,
              'causal_model_capacity':'guarded and noncausal each store 20 floating scalars, but different hypothesis classes',
              'no_tuning_after_evaluation':True,
              'neural_published_match_not_supplied':True,
              'external_generalization_requires_independently sourced annotated imagery':True,
              'publishable_scientific_advantage_not_guaranteed':True}
    save(out/'PROTOCOL034.json',protocol)
    states={};errors={};status={'run_id':run_id,'execution_complete':False,'stages':states,
                                'errors':errors,'protocol':protocol,
                                'all_scientific_goals_achieved':False}
    def checkpoint():save(out/'MASTER034_STATUS.json',status)
    checkpoint()
    def step(name,callback):
        try:
            result=callback()
            states[name]=result
        except Exception as exc:
            states[name]={'completed':False,'state':'BLOCKED',
                          'blocker':f'{type(exc).__name__}: {exc}'}
            errors[name]=states[name]['blocker']
            (out/(name+'_error.txt')).write_text(traceback.format_exc(),encoding='utf8')
        checkpoint()
    training=load_training_rows(ref/'TRAINING028.csv')
    if len({r['repeat'] for r in training})<args.repeats:raise ValueError('Requested repeats exceed recorded Phase2 train repeats')
    source_sha={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ref.iterdir() if p.is_file()}
    save(out/'INPUT_SHA256034.json',source_sha)
    step('offline_replay',lambda:replay(out/'offline_replay',training,args.repeats))
    if args.mode=='all':
        step('native',lambda:__import__('causaveri034.native',fromlist=['native_evaluation']).native_evaluation(
            out/'native',training,args.repeats,args.seeds,args.budget,args.bootstrap,args.babyai_seeds)[0])
        step('interventions',lambda:__import__('causaveri034.intervention',fromlist=['run_interventions']).run_interventions(
            out/'interventions',args.repeats,args.intervention_seeds,args.budget))
        step('rgb_integration',lambda:__import__('causaveri034.rgb_integration',fromlist=['run_rgb_integration']).run_rgb_integration(
            out/'rgb_integration',training,args.repeats,args.rgb_seeds,args.budget,args.vision_train,
            qwen=args.qwen,qwen_calls=args.qwen_calls,qwen_timeout=args.vlm_timeout,
            auto_start_qwen=args.auto_start_qwen,root=root,raw_qwen_steps=args.raw_qwen_steps))
    step('neural_fairness',lambda:fair_baseline_audit(out/'neural_fairness'))
    dataset=Path(args.external_dataset) if args.external_dataset else root/'validation_034'/'external_heldout'
    check=inspect_external_dataset(dataset)
    if check['state']=='READY_FOR_EVALUATION' and args.qwen and args.mode=='all':
        def eval_external():
            from causaveri_pathb.server import QwenSession
            from causaveri_nav007.vision import LocalVisionClient
            url='http://127.0.0.1:18888/v1/chat/completions'
            with QwenSession(root,out/'external_qwen',url,auto_start=args.auto_start_qwen) as session:
                if not session.ready_id:raise RuntimeError('external dataset supplied but Qwen unavailable: '+str(session.blocker))
                return evaluate_external_dataset(dataset,LocalVisionClient(url=url,timeout=args.vlm_timeout),out/'external')
        step('external_visual',eval_external)
    else:
        states['external_visual']={**check,'completed':False,'note':'No claim of external generalization'}
        checkpoint()
    native=states.get('native',{});vision=states.get('rgb_integration',{})
    compared=native.get('mini',{}).get('comparisons',{})
    generic_ci=compared.get('generic20',{}).get('cost_delta',{}).get('repeat_cluster_ci95')
    frozen_ci=compared.get('frozen',{}).get('cost_delta',{}).get('repeat_cluster_ci95')
    flags=compute_evidence_gate({'native_n':native.get('episodes',0),
                'matched_cost_ci':generic_ci,'frozen_cost_ci':frozen_ci,
                'rgb_integrated_n':vision.get('n_episodes',0),
                'qwen_success':vision.get('raw_qwen_successes',0),
                'external_verified_n':states['external_visual'].get('verified_sources',0),
                'matched_neural':False,'causal_identified':False,'new_mechanism_family':False})
    status['scientific_flags']=flags;status['all_scientific_goals_achieved']=flags['all_goals']
    requested=['offline_replay','neural_fairness']+(['native','interventions','rgb_integration'] if args.mode=='all' else [])
    status['execution_complete']=all(states.get(k,{}).get('completed',False) for k in requested)
    if args.mode=='all' and args.qwen and not vision.get('qwen_evaluated',False):
        status['execution_complete']=False
        errors['qwen']='Qwen was requested but no real new raw-Qwen action calls were recorded'
        checkpoint()
    status['scientific_verdict']='GO_FOR_ALL_ORIGINAL_CLAIMS' if flags['all_goals'] else 'NO_GO_FOR_ALL_ORIGINAL_CLAIMS'
    checkpoint()
    report=['# Stage 034 — Consolidated technical research, no manuscript','',
       f'- Run ID: `{run_id}`',f'- Requested software stages complete: **{status["execution_complete"]}**.',
       f'- Original general intelligence claims: **{status["scientific_verdict"]}**.',
       '- No old native, PPO or Qwen experiment is modified or overwritten.',
       '', '| Workstream | Execution | Scientific scope |','|---|---|---|']
    notes={'offline_replay':'Retrospective shared-record predictor diagnostic; not new experiments',
           'native':'New paired native mechanism planning, equal scalar count not equal model class',
           'interventions':'Controlled wait/no-wait interventions; not a discovered SCM',
           'rgb_integration':'Renderer-supervised RGB feedback changes model; public route map still supplied',
           'neural_fairness':'Records unmatched PPO, does not claim a matched strong published method',
           'external_visual':'Requires user-provided external source dataset and provenance audit'}
    for k in ('offline_replay','native','interventions','rgb_integration','neural_fairness','external_visual'):
        value=states.get(k,{});report.append(f'| {k} | {value.get("completed",False)} | {notes[k]} |')
    report+=['','## Scientific gates','']
    for k,v in flags.items():report.append(f'- {k}: **{v}**')
    report+=['','## Known blockers','']
    if errors:
        for k,v in errors.items():report.append(f'- {k}: `{v}`')
    else:report.append('- None in requested software execution tracks')
    report+=['','## Interpretation','',
        'This package is not a manuscript generator and makes no automatic Q1 or SOTA claim.',
        'Successful execution, even on native MiniGrid, is not evidence that the new model generalizes to independently defined unseen mechanism families.',
        'The RGB bridge uses a trained renderer-specific visual decoder and a known public navigation map. It does not provide fully RGB-only localization.',
        'PPO remains unmatched; independent external images and an identified SCM are not supplied by the existing project.',
        'All negative, tie and failure results remain intact.','']
    (out/'MASTER034_REPORT.md').write_text('\n'.join(report),encoding='utf8')
    print('[034/OUTPUT]',out,flush=True)
    print('[034/SCIENCE]',status['scientific_verdict'],flush=True)
    return 0 if status['execution_complete'] else 2


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',required=True)
    p.add_argument('--mode',choices=('all','offline'),default='all')
    p.add_argument('--repeats',type=int,default=5)
    p.add_argument('--seeds',type=int,default=10)
    p.add_argument('--budget',type=int,default=110)
    p.add_argument('--babyai-seeds',type=int,default=3)
    p.add_argument('--bootstrap',type=int,default=900)
    p.add_argument('--intervention-seeds',type=int,default=10)
    p.add_argument('--rgb-seeds',type=int,default=2)
    p.add_argument('--vision-train',type=int,default=9)
    p.add_argument('--qwen',action='store_true')
    p.add_argument('--auto-start-qwen',action='store_true')
    p.add_argument('--qwen-calls',type=int,default=3)
    p.add_argument('--raw-qwen-steps',type=int,default=25)
    p.add_argument('--vlm-timeout',type=int,default=180)
    p.add_argument('--external-dataset',default='')
    args=p.parse_args(argv)
    if args.repeats not in range(3,6):p.error('repeats must be 3–5, supported by immutable training records')
    if min(args.seeds,args.budget,args.babyai_seeds,args.bootstrap,args.intervention_seeds,
           args.rgb_seeds,args.vision_train,args.qwen_calls,args.raw_qwen_steps,args.vlm_timeout)<1:
        p.error('positive test sizes required')
    return run(args)
if __name__=='__main__':sys.exit(main())
