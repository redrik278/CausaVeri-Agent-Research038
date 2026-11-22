"""Single-run Path B research campaign: local learning, vision, PPO and audit.

Each component writes a truthful status. A failed stage does not overwrite or
invalidate already completed research. No paper-ready claim is made by default.
"""
from __future__ import annotations
import argparse, json, sys, traceback
from datetime import datetime
from pathlib import Path
from .stats import evaluate_gate


def record(path,obj):
    Path(path).write_text(json.dumps(obj,indent=2,default=str)+'\n',encoding='utf8')


def all_run(args):
    root=Path(args.project_root)
    run_id=args.run_id or ('pathb-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
    out=root/'validation_pathb'/'runs'/run_id
    out.mkdir(parents=True,exist_ok=False)
    protocol={
        'project':'CausaVeri-Agent Path B consolidated campaign',
        'execution_engine':args.engine,'mode':args.mode,'mechanism_repeats':args.repeats,
        'mechanism_seeds_per_family_per_repeat':args.seeds,
        'mechanism_training_episodes_per_repeat':args.train_episodes,
        'vision_training_episodes_per_environment':args.vision_train,
        'vision_heldout_seeds_per_environment':args.vision_seeds,
        'qwen_action_seeds_per_environment_per_variant':args.qwen_episodes,
        'neural_training_seeds':args.neural_seeds,
        'neural_frames_per_seed':args.neural_frames,
        'neural_eval_episodes_per_seed':args.neural_episodes,
        'predeclared_no_go':'General causal superiority unless robust matched effects including frozen; Qwen performance and matched published neural comparisons separately required.',
        'registered_before_execution':True,
        'no_external_data_or_vision_claim_from_renderer_simulation':True,
        'no_automatic_scientific_superiority_from_successful_code_execution':True,
        'fixed_public_map_is_privileged_for_planning':True}
    record(out/'PROTOCOL_PATHB.json',protocol)
    results={};failures={}
    status={'run_id':run_id,'completed':False,'protocol':protocol,
            'stages':results,'failures':failures,
            'publication_gate':'NO_GO_UNTIL_INDEPENDENT_GENERALIZATION_AND_FAIR_CONTROLS'}
    def update():record(out/'PATHB_STATUS.json',status)
    update()
    if args.mode in ('all','audit'):
        try:
            print('[PATHB/024-AUDIT] Rechecking immutable historical evidence...',flush=True)
            from causaveri_upgrade024.audit import audit
            audit_path=root/'validation_024'/'evidence'
            if not audit_path.is_dir():raise FileNotFoundError('historical 024 evidence missing')
            answer=audit(audit_path,out/'audit',fast=True)
            results['historical_audit']={'completed':True,'fixed020_mean':answer['fixed020']['steps_mean'],
                 'heldout021_mean':answer['heldout021']['steps_mean'],
                 'reproduced_original_ci':answer['fixed020']['two_stage_bootstrap_ci95']==[-2.082,-1.712],
                 'status_file':'audit/AUDIT024_STATUS.json'}
        except Exception as exc:
            failures['historical_audit']=f'{type(exc).__name__}: {exc}'
            (out/'audit_error.txt').write_text(traceback.format_exc(),encoding='utf8')
            results['historical_audit']={'completed':False,'blocker':failures['historical_audit']}
        update()
    if args.mode in ('all','mechanisms'):
        try:
            print('[PATHB/025] Running mechanism adaptation vs matched generic and frozen...',flush=True)
            from .experiment import experiment
            answer=experiment(out/'mechanisms',engine=args.engine,repeats=args.repeats,
                   seeds=args.seeds,train_episodes=args.train_episodes,
                   budget=args.budget,rate=args.rate,draws=args.bootstrap,
                   babyai_seeds=args.babyai_seeds)
            results['mechanisms']={'completed':answer['completed'],
                     'n_minigrid':answer['n_minigrid'],'n_babyai':answer['n_babyai'],
                     'mini':answer['mini']['comparisons'],'babyai':answer['babyai']['comparisons'],
                     'paint_control_passed':answer['paint_control_preserved'],
                     'status_file':'mechanisms/MECHANISM025_STATUS.json'}
        except Exception as exc:
            failures['mechanisms']=f'{type(exc).__name__}: {exc}'
            (out/'mechanism_error.txt').write_text(traceback.format_exc(),encoding='utf8')
            results['mechanisms']={'completed':False,'blocker':failures['mechanisms']}
        update()
    if args.mode in ('all','neural'):
        try:
            print('[PATHB/027] Running upstream PPO under identical native train/heldout task ID...',flush=True)
            from .neural import run
            answer=run(out/'neural',root,args.python,
                frames=args.neural_frames,eval_episodes=args.neural_episodes,seeds=args.neural_seeds)
            results['neural']={'completed':answer['completed'],
                    'training_seeds_finished':sum(int(r.get('trained',False)) for r in answer['runs']),
                    'evaluation_seeds_finished':sum(int(r.get('evaluated',False)) for r in answer['runs']),
                    'blocker':answer.get('blocked_reason'),'status_file':'neural/NEURAL025_STATUS.json',
                    'matched_observation_access':False}
        except Exception as exc:
            failures['neural']=f'{type(exc).__name__}: {exc}'
            (out/'neural_error.txt').write_text(traceback.format_exc(),encoding='utf8')
            results['neural']={'completed':False,'blocker':failures['neural']}
        update()
    if args.mode in ('all','vision'):
        try:
            print('[PATHB/026] Running real Qwen and renderer-specific RGB visual controls...',flush=True)
            from .vision import experiment
            from .server import QwenSession
            with QwenSession(root,out/'qwen_server_logs',args.vlm_url,
                             auto_start=args.auto_start_qwen,keep=args.keep_started_server) as server:
                print('[PATHB/QWEN] '+('Available: '+server.ready_id if server.ready_id else 'Unavailable: '+str(server.blocker)),flush=True)
                answer=experiment(out/'vision',server_url=args.vlm_url,train_episodes=args.vision_train,
                    test_seeds=args.vision_seeds,steps=args.vision_steps,
                    qwen_episodes=args.qwen_episodes,qwen_steps=args.qwen_steps,
                    grounding_examples=args.grounding,timeout=args.vlm_timeout)
                answer['qwen_runtime_blocker']=server.blocker
            results['vision']={k:answer.get(k) for k in (
                'completed','qwen_completed','template_completed','qwen_model',
                'n_template_policy_episodes','template_successes',
                'n_qwen_policy_episodes','qwen_policy_successes',
                'n_qwen_grounding_calls','qwen_server_error','blocked_reason')}
            # A renderer-only success cannot substitute for missing real Qwen calls.
            results['vision']['completed']=bool(answer.get('completed') and answer.get('template_completed') and answer.get('qwen_completed'))
            results['vision']['status_file']='vision/VISION025_STATUS.json'
        except Exception as exc:
            failures['vision']=f'{type(exc).__name__}: {exc}'
            (out/'vision_error.txt').write_text(traceback.format_exc(),encoding='utf8')
            results['vision']={'completed':False,'blocker':failures['vision']}
        update()
    required={'all':['historical_audit','mechanisms','vision','neural'],
              'audit':['historical_audit'],'mechanisms':['mechanisms'],
              'vision':['vision'],'neural':['neural']}[args.mode]
    status['completed']=all(bool(results.get(r,{}).get('completed')) for r in required)
    # All scientific criteria are explicit; no auto-promotion to Q1-ready.
    mech=results.get('mechanisms',{})
    vr=results.get('vision',{})
    nr=results.get('neural',{})
    cm=mech.get('mini') or {}
    def upper_lt_zero(field):
        interval=cm.get(field,{}).get('repeat_ci95')
        return bool(interval and interval[1]<0)
    flags={'heldout_better_than_generic':upper_lt_zero('cost_delta_generic'),
           'online_better_than_frozen':upper_lt_zero('cost_delta_frozen'),
           'negative_control_passed':bool(mech.get('paint_control_passed')),
           'qwen_rgb_autonomous_success_observed':bool(vr.get('qwen_policy_successes',0)>0),
           'qwen_rgb_autonomy_generalizes':False, # no external camera/domain study
           'upstream_ppo_multiseed_executed':bool(nr.get('completed')),
           'observation_and_training_budget_fully_matched':False,
           'published_babyai_1_1_score_replication':False,
           'identified_structural_causal_model':False}
    status['scientific_flags']=flags
    status['publication_gate']='NO_GO_FOR_GENERAL_CAUSAL_MULTIMODAL_SUPERIORITY'
    update()
    lines=['# CausaVeri-Agent — Consolidated Path B research report','',
           f'- Run ID: `{run_id}`','- Software execution complete: **'+str(status['completed'])+'**.',
           '- **General causal/multimodal superiority: NOT demonstrated by execution alone.**','',
           '| Track | Completed | Primary limitation |', '|---|---|---|']
    descriptions={'historical_audit':'Raw paired-statistical consistency, not new data',
                  'mechanisms':'Known public layout; eight-parameter structural inductive bias; held-out native mechanisms',
                  'vision':'Raw Qwen vs supervised fixed-renderer RGB; no external visual domain',
                  'neural':'Official upstream PPO, unequal observations and interaction budgets'}
    for key in required:
        item=results.get(key,{})
        lines.append(f'| {key} | {item.get("completed",False)} | {descriptions[key]} |')
    lines+=['','## Predeclared scientific gates','']
    for k,v in flags.items():lines.append(f'- {k}: **{v}**')
    lines+=['','## Interpretation','',
        'This single package evaluates multiple research requirements, but **cannot guarantee a discovery**.',
        'A positive action difference is not proof of causality. A renderer-specific sprite decoder is not Qwen autonomy.',
        'Upstream PPO is run with different observation/training budgets and does not by itself constitute a matched published BabyAI neural baseline.',
        'The legacy stronger claim remains unsupported unless further genuinely independent evidence closes these gaps.',
        'All prior unsuccessful and negative results are preserved; manuscript V2 is unchanged.',
        '', '## Output folders','',
        '- `audit/`, `mechanisms/`, `vision/`, `neural/` (when requested), each with own status/report and raw records.',
        '- `PROTOCOL_PATHB.json` fixes settings before outcomes; `PATHB_STATUS.json` is machine-readable.',
        '']
    (out/'PATHB_REPORT.md').write_text('\n'.join(lines),encoding='utf8')
    print('[PATHB/RESULT] '+str(out),flush=True)
    print('[PATHB/GATE] '+status['publication_gate'],flush=True)
    return 0 if status['completed'] else 2


def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--project-root',required=True)
    p.add_argument('--python',required=True)
    p.add_argument('--run-id')
    p.add_argument('--mode',choices=['all','audit','mechanisms','vision','neural'],default='all')
    p.add_argument('--engine',choices=['minigrid','abstract'],default='minigrid')
    p.add_argument('--repeats',type=int,default=5)
    p.add_argument('--seeds',type=int,default=12)
    p.add_argument('--train-episodes',type=int,default=35)
    p.add_argument('--budget',type=int,default=110)
    p.add_argument('--babyai-seeds',type=int,default=3)
    p.add_argument('--rate',type=float,default=.55)
    p.add_argument('--bootstrap',type=int,default=700)
    p.add_argument('--vision-train',type=int,default=9)
    p.add_argument('--vision-seeds',type=int,default=3)
    p.add_argument('--vision-steps',type=int,default=80)
    p.add_argument('--qwen-episodes',type=int,default=2)
    p.add_argument('--qwen-steps',type=int,default=25)
    p.add_argument('--grounding',type=int,default=9)
    p.add_argument('--vlm-url',default='http://127.0.0.1:18888/v1/chat/completions')
    p.add_argument('--vlm-timeout',type=int,default=180)
    p.add_argument('--auto-start-qwen',action='store_true')
    p.add_argument('--keep-started-server',action='store_true')
    p.add_argument('--neural-frames',type=int,default=80000)
    p.add_argument('--neural-seeds',type=int,default=3)
    p.add_argument('--neural-episodes',type=int,default=40)
    a=p.parse_args(argv)
    if min(a.repeats,a.seeds,a.train_episodes,a.budget,a.babyai_seeds,a.vision_train,
           a.vision_seeds,a.vision_steps,a.qwen_episodes,a.qwen_steps,a.grounding,
           a.neural_frames,a.neural_seeds,a.neural_episodes,a.bootstrap)<1:
        p.error('all experiment sizes must be positive')
    if not 0<a.rate<=1:p.error('rate must lie in (0,1]')
    return all_run(a)

if __name__=='__main__':sys.exit(main())
