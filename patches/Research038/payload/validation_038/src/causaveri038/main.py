"""One FINAL experimental run; freeze evidence for use cases and manuscript later."""
import argparse,sys,traceback
from pathlib import Path
from datetime import datetime
from uuid import uuid4
from .evidence import load_json,store
from .gates import assess
from .report import freeze

def checkpointed_stage(out,status,name,action):
    out=Path(out)
    if status['stages'].get(name,{}).get('completed'):
        print('[038/REUSE] completed stage:',name,flush=True)
        return status['stages'][name]
    print('[038/START]',name,flush=True)
    try:
        result=action()
        if not isinstance(result,dict):raise TypeError('Stage must return status dictionary')
        status['stages'][name]=result
        if result.get('completed'):status['errors'].pop(name,None)
        else:status['errors'][name]=str(result.get('blocker',result.get('state','incomplete')))
    except Exception as exc:
        status['stages'][name]={'completed':False,'blocker':f'{type(exc).__name__}: {exc}'}
        status['errors'][name]=status['stages'][name]['blocker']
        (out/(name+'_ERROR.txt')).write_text(traceback.format_exc(),encoding='utf8')
    store(out/'MASTER038_STATUS.json',status)
    return status['stages'][name]

def run(args):
    root=Path(args.project).resolve()
    runs=root/'validation_038'/'runs'
    runs.mkdir(parents=True,exist_ok=True)
    if args.resume_run:
        out=Path(args.resume_run).resolve()
        if out.parent!=runs.resolve():raise ValueError('Resume must reference direct validation_038/runs child')
        status=load_json(out/'MASTER038_STATUS.json')
        if status['protocol']!=protocol(args):
            raise ValueError('Resume would change predeclared experiment protocol')
    else:
        runid='research038-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid4().hex[:6]
        out=runs/runid;out.mkdir(parents=True,exist_ok=False)
        status={'run_id':runid,'protocol':protocol(args), 'stages':{},'errors':{},
                'execution_complete':False,'scientific_gates':{},
                'scientific_verdict':'NOT_EVALUATED','experiment_freeze_requested':True,
                'manuscript_writing_performed':False}
        store(out/'PROTOCOL038.json',status['protocol'])
        store(out/'MASTER038_STATUS.json',status)
    # Always audit prior data FIRST: detects changed training or missing records
    from .evidence import audit
    checkpointed_stage(out,status,'evidence_audit',lambda:audit(root,out/'evidence',args.bootstrap))
    if args.mode=='all':
        from .native import evaluate as native
        checkpointed_stage(out,status,'native_replication',lambda:native(out/'native',root,
           args.repeats,args.seeds,args.budget,args.babyai_seeds,args.bootstrap))
        from .causal import evaluate as causal
        checkpointed_stage(out,status,'causal_fingerprints',lambda:causal(out/'causal',args.repeats,args.intervention_seeds))
        from causaveri037.fairness import audit as fairness
        checkpointed_stage(out,status,'neural_fairness',lambda:fairness(root,out/'fairness'))
        from .visual import evaluate as visual
        checkpointed_stage(out,status,'official_qwen',lambda:visual(out/'visual',root,args.qwen,
           args.auto_start_qwen,args.qwen_seeds,args.qwen_steps,args.vlm_timeout))
        from causaveri035.main import external_evaluation
        checkpointed_stage(out,status,'external',lambda:external_evaluation(root,out/'external',args.external_dataset,
           allow_server=bool(args.qwen and (args.external_dataset or (root/'validation_034'/'external_heldout').is_dir())),
           auto_start_qwen=args.auto_start_qwen,timeout=args.vlm_timeout))
    native_st=status['stages'].get('native_replication',{})
    visual_st=status['stages'].get('official_qwen',{})
    ext=status['stages'].get('external',{})
    fairness=status['stages'].get('neural_fairness',{})
    status['scientific_gates']=assess(native_st,visual_st,ext,fairness)
    status['scientific_verdict']='ALL_ORIGINAL_CLAIMS_SUPPORTED' if status['scientific_gates']['full_original_objectives_supported'] else 'NO_GO_FOR_ALL_ORIGINAL_CLAIMS'
    needed=['evidence_audit']+(['native_replication','causal_fingerprints','neural_fairness','official_qwen','external'] if args.mode=='all' else [])
    status['execution_complete']=all(status['stages'].get(k,{}).get('completed') for k in needed)
    store(out/'MASTER038_STATUS.json',status)
    checkpointed_stage(out,status,'final_evidence_freeze',lambda:freeze(out,status))
    status['execution_complete']=bool(status['execution_complete'] and status['stages'].get('final_evidence_freeze',{}).get('completed'))
    store(out/'MASTER038_STATUS.json',status)
    print('[038/OUTPUT]',out,flush=True)
    print('[038/EXECUTION]',status['execution_complete'],flush=True)
    print('[038/SCIENCE]',status['scientific_verdict'],flush=True)
    print('[038/FREEZE] No further scientific experiments are planned. Three agentic uses next, manuscript after.',flush=True)
    return 0 if status['execution_complete'] else 2

def protocol(args):
    return {'campaign':'FINAL038','one_final_experimental_run':True,
       'mode':args.mode,'repeats':args.repeats,'seeds':args.seeds,
       'budget':args.budget,'bootstrap':args.bootstrap,
       'babyai_seeds':args.babyai_seeds,'intervention_seeds':args.intervention_seeds,
       'qwen_seeds':args.qwen_seeds,'qwen_steps':args.qwen_steps,
       'vlm_timeout':args.vlm_timeout,'qwen_enabled':args.qwen,
       'auto_start_qwen':args.auto_start_qwen,'external_dataset':args.external_dataset,
       'predeclared_native_prefix':380000000,'official_farama_task_prefix':383000000,
       'source_mechanisms':'existing developer-authored 037 families',
       'prior_034_through_037_reused_without_retraining':True,
       'external_camera_without_real_data_not_evaluable':True,
       'independent_mechanism_authorship_not_established':True,
       'published_PPO_fairness_not_established':True,
       'formal_SCM_discovery_not_established':True,
       'no_manuscript_drafting':True}

def main(argv=None):
    p=argparse.ArgumentParser(description='Final 038 experimental freeze; no manuscript')
    p.add_argument('--project',required=True)
    p.add_argument('--mode',choices=('all','audit'),default='all')
    p.add_argument('--resume-run',default='')
    p.add_argument('--repeats',type=int,default=5)
    p.add_argument('--seeds',type=int,default=10)
    p.add_argument('--budget',type=int,default=110)
    p.add_argument('--bootstrap',type=int,default=2000)
    p.add_argument('--babyai-seeds',type=int,default=3)
    p.add_argument('--intervention-seeds',type=int,default=5)
    p.add_argument('--qwen-seeds',type=int,default=2)
    p.add_argument('--qwen-steps',type=int,default=110)
    p.add_argument('--vlm-timeout',type=int,default=180)
    p.add_argument('--qwen',action='store_true')
    p.add_argument('--auto-start-qwen',action='store_true')
    p.add_argument('--external-dataset',default='')
    args=p.parse_args(argv)
    if args.repeats<3 or min(args.seeds,args.budget,args.bootstrap,args.babyai_seeds,
        args.intervention_seeds,args.qwen_seeds,args.qwen_steps,args.vlm_timeout)<1:
        p.error('all budgets must be positive and at least three repeats required')
    return run(args)

if __name__=='__main__':sys.exit(main())
