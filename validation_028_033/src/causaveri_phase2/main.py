"""One-command scientific campaign 028--033; never guarantees hypothesis success."""
from __future__ import annotations
import argparse,hashlib,json,shutil,traceback
from datetime import datetime
from pathlib import Path
from .evidence import scientific_gate,create_manuscript_addendum,output_inventory


def save(path,obj):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_text(json.dumps(obj,indent=2,default=str)+'\n',encoding='utf8')


def reuse_verified_ppo(project,out,required_seeds):
    """Reuses actual prior training+evaluation evidence; never synthesizes new scores."""
    possible=sorted((project/'validation_pathb'/'runs').glob('*/neural/NEURAL025_STATUS.json'))
    if not possible:raise FileNotFoundError('No prior PathB multi-seed upstream PPO evaluation; use --neural-mode train')
    for src in reversed(possible):
        try:
            previous=json.loads(src.read_text(encoding='utf8'))
            runs=previous.get('runs') or []
            if previous.get('completed') and len(runs)>=required_seeds and all(
                 r.get('trained') and r.get('evaluated') and r.get('metrics') for r in runs[:required_seeds]):
                out.mkdir(parents=True,exist_ok=True)
                copy=out/'VERIFIED_PRIOR_NEURAL025_STATUS.json'
                shutil.copy2(src,copy)
                digest=hashlib.sha256(copy.read_bytes()).hexdigest()
                details={'completed':True,'reused_historical_evidence':True,
                         'training_not_reexecuted':True,'source':str(src),'source_sha256':digest,
                         'training_seeds_verified':required_seeds,'upstream_revision':previous.get('upstream_commit'),
                         'mean_rewards':[r['metrics']['mean_reward'] for r in runs[:required_seeds]],
                         'matched_neural':False,'observation_access_equal':False,
                         'training_budget_equal':False,'scientific_status':'UPSTREAM_PPO_REFERENCE_NOT_FAIR_PUBLISHED_BASELINE'}
                save(out/'NEURAL032_STATUS.json',details)
                (out/'NEURAL032_REPORT.md').write_text(
                  '# Stage 032 — Verified historical upstream PPO reference\n\n'
                  f'- File: `{src}`\n- SHA256: `{digest}`\n'
                  f'- Completed training/eval seeds: {required_seeds}.\n'
                  f'- Mean rewards: {details["mean_rewards"]}.\n'
                  '- **NO new PPO training occurred.** These are preserved prior results, not an independent replication.\n'
                  '- PPO and known-map mechanism planner have different observation access/training budgets.\n'
                  '- Not a fair published state-of-the-art comparison.\n',encoding='utf8')
                return details
        except (OSError,ValueError,KeyError,TypeError):continue
    raise RuntimeError('No complete prior PPO record matching requested seed count')


def run(args):
    root=Path(args.project_root)
    run_id=args.run_id or 'phase2-'+datetime.now().strftime('%Y%m%d-%H%M%S')
    out=root/'validation_028_033'/'runs'/run_id
    out.mkdir(parents=True,exist_ok=False)
    protocol={'stages':[28,29,30,31,32,33],'engine':args.engine,'mode':args.mode,
              'train_test_separate_seed_prefixes':True,'repeats':args.repeats,'seeds':args.seeds,
              'train_episodes_per_repeat':args.train_episodes,'budget':args.budget,
              'babyai_seeds_per_repeat':args.babyai_seeds,'bootstrap':args.bootstrap,
              'qwen_episodes_per_environment_variant':args.qwen_episodes,
              'qwen_step_cap':args.qwen_steps,'qwen_visual_variants':['original','lighting_shift','palette_shift'],
              'neural_mode':args.neural_mode,'neural_seeds':args.neural_seeds,
              'adaptive_parameter_count':20,'generic_parameter_count':8,
              'equal_capacity_comparison':False,
              'no_privileged_hidden_mechanism_to_policy':True,
              'public_map_and_start_pose':True,'rgb_action_policy_is_separate_from_mechanism_world_model':True,
              'predeclared_gate':'Online adaptation must beat generic and frozen on heldout; Qwen only success; capacity-and-observation matched neural; external vision; independently replicated causal identification.',
              'not_claiming_automatic_scientific_success':True}
    save(out/'PROTOCOL028033.json',protocol)
    state={'run_id':run_id,'completed_execution':False,'stages':{},
           'errors':{},'publication_gate':'AUTHOR_REVIEW_NO_GO',
           'proven_all_original_objectives':False,'protocol':protocol}
    def record():save(out/'MASTER_STATUS028033.json',state)
    record()
    stages=state['stages']
    if args.mode in ('all','mechanisms'):
        try:
            from .experiment import benchmark
            print('[028/029/031] Testing multi-hypothesis planning, frozen ablation and six roles...',flush=True)
            status=benchmark(out/'mechanisms',args.engine,args.repeats,args.seeds,
                    args.train_episodes,args.budget,args.babyai_seeds,args.bootstrap)
            stages['mechanisms']={'completed':bool(status['completed']),
                                  'native_evidence':status['native_evidence'],
                                  'comparisons':status['comparisons'],
                                  'model_sizes':status['model_parameters'],
                                  'file':'mechanisms/MECHANISM028_STATUS.json'}
        except Exception as exc:
            stages['mechanisms']={'completed':False,'blocker':repr(exc)}
            state['errors']['mechanisms']=traceback.format_exc()
            (out/'MECHANISMS_ERROR.txt').write_text(traceback.format_exc(),encoding='utf8')
        record()
    if args.mode in ('all','neural'):
        try:
            print(f'[032] Neural evidence mode={args.neural_mode}...',flush=True)
            if args.neural_mode=='reuse':
                neural=reuse_verified_ppo(root,out/'neural',args.neural_seeds)
            else:
                from causaveri_pathb.neural import run as ppo_run
                prior=ppo_run(out/'neural',root,args.python,args.neural_frames,
                              args.neural_episodes,args.neural_seeds)
                neural={'completed':prior['completed'],'reused_historical_evidence':False,
                        'training_seeds_verified':sum(bool(r.get('evaluated')) for r in prior.get('runs',[])),
                        'matched_neural':False,'observation_access_equal':False,
                        'training_budget_equal':False,'file':'neural/NEURAL025_STATUS.json',
                        'blocker':prior.get('blocked_reason')}
                save(out/'neural'/'NEURAL032_STATUS.json',neural)
            stages['neural']={'completed':neural['completed'],'reused':neural['reused_historical_evidence'],
                              'matched_neural':False,'file':'neural/NEURAL032_STATUS.json'}
        except Exception as exc:
            stages['neural']={'completed':False,'blocker':repr(exc),'matched_neural':False}
            state['errors']['neural']=traceback.format_exc()
            (out/'NEURAL_ERROR.txt').write_text(traceback.format_exc(),encoding='utf8')
        record()
    if args.mode in ('all','vision'):
        try:
            print('[030] Running real RGB/Qwen, template and hybrid arms separately...',flush=True)
            from causaveri_pathb.server import QwenSession
            from causaveri_pathb.vision import experiment
            with QwenSession(root,out/'qwen_server_logs',args.vlm_url,
                    auto_start=args.auto_start_qwen,keep=args.keep_started_server) as session:
                vision=experiment(out/'vision',server_url=args.vlm_url,
                        train_episodes=args.vision_train,test_seeds=args.vision_seeds,
                        steps=args.vision_steps,qwen_episodes=args.qwen_episodes,
                        qwen_steps=args.qwen_steps,grounding_examples=args.grounding,
                        timeout=args.vlm_timeout)
                vision['session_model']=session.ready_id
                vision['runtime_blocker']=session.blocker
            stages['vision']={'completed':bool(vision.get('completed') and vision.get('qwen_completed')),
                 'qwen_policy_successes':vision.get('qwen_policy_successes',0),
                 'qwen_only_n':vision.get('n_qwen_policy_episodes',0),
                 'template_successes':vision.get('template_successes',0),
                 'hybrid_accepted_qwen_actions':vision.get('hybrid_accepted_qwen_actions',0),
                 'file':'vision/VISION025_STATUS.json','blocker':vision.get('blocked_reason')}
        except Exception as exc:
            stages['vision']={'completed':False,'blocker':repr(exc)}
            state['errors']['vision']=traceback.format_exc()
            (out/'VISION_ERROR.txt').write_text(traceback.format_exc(),encoding='utf8')
        record()
    mech={};vis={};neural={};integration={}
    if (out/'mechanisms'/'MECHANISM028_STATUS.json').exists():
        mech=json.loads((out/'mechanisms'/'MECHANISM028_STATUS.json').read_text())
    if (out/'mechanisms'/'INTEGRATION031_STATUS.json').exists():
        integration=json.loads((out/'mechanisms'/'INTEGRATION031_STATUS.json').read_text())
    if (out/'vision'/'VISION025_STATUS.json').exists():
        vis=json.loads((out/'vision'/'VISION025_STATUS.json').read_text())
    if (out/'neural'/'NEURAL032_STATUS.json').exists():
        neural=json.loads((out/'neural'/'NEURAL032_STATUS.json').read_text())
    flags=scientific_gate(mech,vis,neural,integration)
    state['scientific_flags']=flags
    state['publication_gate']=flags['publication_gate']
    state['proven_all_original_objectives']=flags['all_objectives_achieved']
    # 033 always writes an honest working appendix (even for negative/blocked stages).
    create_manuscript_addendum(out/'MANUSCRIPT033_RESULTS_ADDENDUM.md',mech,vis,neural,flags)
    v2=root/'validation_028_033'/'evidence'/'Manuscript_V2_Source.md'
    if v2.is_file():
        old=v2.read_text(encoding='utf8')
        preamble=('# CausaVeri-Agent — Working manuscript V3 (NOT SUBMISSION-READY)\n\n'
                '> This document retains the independently authored V2 text and appends '
                'the machine-generated results from Stages 028–032. Claims in V2 must '
                'be rechecked and updated by human authors. Do NOT submit this concatenation as a final paper.\n\n')
        new=(preamble+old+'\n\n---\n\n'+(out/'MANUSCRIPT033_RESULTS_ADDENDUM.md').read_text())
        (out/'MANUSCRIPT_V3_WORKING.md').write_text(new,encoding='utf8')
    (out/'SUBMISSION_CHECKLIST033.md').write_text(
        '# Stage 033 — Human submission gate\n\n- [ ] Independent verification of experiment statistics\n'
        '- [ ] Capacity-matched noncausal/neural observation protocols\n'
        '- [ ] External RGB generalization and reliable Qwen-only task success, if claimed\n'
        '- [ ] Proven causal identification and integrated RGB planning, if claimed\n'
        '- [ ] Human authorship, contributions, funding, competing interests, AI disclosures\n'
        '- [ ] Final journal selection, formatting, bibliographic cross-check\n'
        '- [ ] Public immutable code/data/checkpoint archive with versioning and license\n'
        '- [ ] Human corresponding-author approval and journal account submission\n\n'
        '**No automatic journal submission or Q1 readiness certification.**\n',encoding='utf8')
    required={'all':('mechanisms','neural','vision'), 'mechanisms':('mechanisms',),
              'vision':('vision',),'neural':('neural',),'audit':() }[args.mode]
    state['completed_execution']=all(stages.get(k,{}).get('completed',False) for k in required)
    report=['# CausaVeri-Agent — 028–033 combined research execution','',
            f'- Run: `{run_id}`','- All requested software tracks completed: **'+str(state['completed_execution'])+'**.',
            '- **General causal/multimodal superiority: NOT established by software completion.**','',
            '| Stage | Execution completed | Evidence |','|---|---|---|']
    for k in ('mechanisms','neural','vision'):
        x=stages.get(k,{})
        report.append(f'| {k} | {x.get("completed","not run")} | {x.get("file","not available")} |')
    report+=['','## Predeclared scientific evidence gates','']
    for k,v in flags.items():report.append(f'- {k}: **{v}**')
    report+=['','## Limitations','',
             '- The adaptive ensemble has higher model capacity than the generic control.',
             '- The six roles are software roles with public symbolic geometry, not independently trained language agents.',
             '- Qwen-only, supervised renderer-specific RGB decoding, and hybrid navigation are evaluated separately.',
             '- The upstream PPO reference is observation/budget unmatched; historical evidence is clearly labeled.',
             '- Manuscript V3 is a working source draft with an appendix, not journal-ready text.',
             '- The user must evaluate outcomes and approve any paper claims before submission.','']
    (out/'MASTER_REPORT028033.md').write_text('\n'.join(report),encoding='utf8')
    state['output_inventory_count']=output_inventory(out)
    record()
    print(f'[028-033/OUTPUT] {out}',flush=True)
    print(f'[028-033/EXECUTION] {state["completed_execution"]}',flush=True)
    print(f'[028-033/SCIENCE] {state["publication_gate"]}',flush=True)
    return 0 if state['completed_execution'] else 2


def cli():
    p=argparse.ArgumentParser()
    p.add_argument('--project-root',required=True)
    p.add_argument('--python',default='python')
    p.add_argument('--run-id')
    p.add_argument('--engine',choices=('minigrid','abstract'),default='minigrid')
    p.add_argument('--mode',choices=('all','mechanisms','vision','neural','audit'),default='all')
    p.add_argument('--repeats',type=int,default=5)
    p.add_argument('--seeds',type=int,default=12)
    p.add_argument('--train-episodes',type=int,default=35)
    p.add_argument('--budget',type=int,default=110)
    p.add_argument('--babyai-seeds',type=int,default=3)
    p.add_argument('--bootstrap',type=int,default=700)
    p.add_argument('--neural-mode',choices=('reuse','train'),default='reuse')
    p.add_argument('--neural-seeds',type=int,default=3)
    p.add_argument('--neural-frames',type=int,default=80000)
    p.add_argument('--neural-episodes',type=int,default=40)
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
    raise SystemExit(run(p.parse_args()))

if __name__=='__main__':cli()
