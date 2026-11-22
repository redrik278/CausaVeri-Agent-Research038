"""One-run CausaVeri technical research campaign (NO manuscript generation).

Only the actual experimental records determine completion and scientific gates.
References/previous checkpoints are reused, not retrained or altered.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,os,sys,traceback
from pathlib import Path
from datetime import datetime
from uuid import uuid4
from collections import defaultdict
from statistics import mean
from .science import scientific_gate
from .mechanisms import MECHANISMS


def save(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(data,indent=2,default=str)+'\n',encoding='utf8')
    os.replace(tmp,path)


def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def reference(root):
    p=Path(root)/'validation_034'/'reference'/'TRAINING028.csv'
    if not p.is_file():raise FileNotFoundError('Immutable 034 Phase2 training evidence unavailable: '+str(p))
    # Unchanged source evidence from prior phase, prevents accidental retraining
    # after the author has run the previous campaign.
    if sha(p)!='729b5d78cbe1e26da8cc5cca78c04958c550154bd2e1c1a717802d4e5df2eac4':
        raise RuntimeError('Phase2 training source SHA-256 changed: refusing silent data modification')
    from causaveri034.eval import load_training_rows
    return load_training_rows(p),sha(p)


def evidence_audit(root,out):
    root=Path(root)
    candidates=sorted((root/'validation_034'/'recovery_runs').glob('research034-recovery-*/RECOVERY034_STATUS.json'))
    if not candidates:raise FileNotFoundError('Completed Research034 recovery status missing')
    verified=[]
    for p in candidates:
        try:
            d=load(p)
            if d.get('execution_complete') and d.get('original_results_unchanged'):
                verified.append((p,d))
        except (ValueError,OSError):continue
    if not verified:raise RuntimeError('No verified completed 034 recovery status available')
    p,data=verified[-1]
    status={'completed':True,'prior_recovery_id':p.parent.name,'prior_status_sha256':sha(p),
        'reused_existing_results':True,'reran_completed_034':False,
        'original_034_stage_successes':{k:x.get('completed') for k,x in data.get('stages',{}).items()},
        'previous_ppos_are_not_observation_matched':True,
        'neural_training_performed_this_campaign':False,
        'matched_small_neural_history_predictor_evaluated_in_native':True,
        'published_neural_agent_fairly_reproduced':False,
        'reason':'Previously trained PPO had different observations and budgets. New 20-scalar MLP is a matched predictive control, NOT published PPO.'}
    save(Path(out)/'REUSE035_STATUS.json',status)
    return status


def external_evaluation(root,out,dataset,allow_server=True,auto_start_qwen=True,timeout=180):
    from causaveri034.external import inspect_external_dataset,evaluate_external_dataset
    folder=Path(dataset) if dataset else Path(root)/'validation_034'/'external_heldout'
    check=inspect_external_dataset(folder)
    status={'completed':True,'state':check['state'],'independent_sources_verified':False,
            'external_visual_generalization_supported':False,
            'self_reported_sources':check.get('self_reported_sources',0),
            'n_images':check.get('n_images',0),
            'note':check.get('reason','External image data not supplied')}
    if check['state']=='READY_FOR_EVALUATION' and allow_server:
        from causaveri_pathb.server import QwenSession
        from causaveri_nav007.vision import LocalVisionClient
        with QwenSession(root,Path(out)/'server','http://127.0.0.1:18888/v1/chat/completions',
            auto_start=auto_start_qwen,keep=False) as session:
            if session.ready_id:
                x=evaluate_external_dataset(folder,LocalVisionClient(
                    url='http://127.0.0.1:18888/v1/chat/completions',timeout=timeout),out)
                status.update({'state':x['state'],'accuracy':x.get('qwen_accuracy'),
                              'n_images':x.get('n_images')})
            else:status.update({'state':'MODEL_UNAVAILABLE','blocker':session.blocker})
    save(Path(out)/'EXTERNAL035_STATUS.json',status)
    return status


def report(st,folder):
    goals=st.get('scientific_flags',{})
    lines=['# CausaVeri-Agent — Final consolidated technical research evaluation (035)',
      '',f'- Run: `{st["run_id"]}`',
      f'- All **requested computational** tracks completed: **{st.get("execution_complete",False)}**.',
      f'- Scientific objective verdict: **{st.get("scientific_verdict","INCOMPLETE")}**.',
      '- Manuscript generation and editing: **not performed**.',
      '- Previous 034 research and PPO checkpoints are not rerun or modified.','',
      '| Track | Execution | Detail |','|---|---|---|']
    for k,v in st['stages'].items():
        lines.append(f'| {k} | {v.get("completed",False)} | {str(v.get("blocker",v.get("state","See raw files")))[:140]} |')
    lines+=['','## Evidence gates','']
    for k,v in goals.items():lines.append(f'- {k}: **{v}**')
    lines+=['','## Scope and limitations','',
    '- New mechanism families are custom action gating atop a native MiniGrid simulator, not new real-world environments.',
    '- A positive wait intervention measures designed potential outcomes and does not recover an unknown full SCM.',
    '- The robust mixture uses 42 trainable scalars. The 20-scalar neural predictor and generic control are separately capacity matched by count only.',
    '- Real Qwen-only outcomes are separate from supervised renderer-decoder navigation, with known map and start pose.',
    '- Previous PPO evidence is not a fair published-baseline comparison; matched predictive MLP is not a published PPO agent.',
    '- Independent external camera images and verified provenance cannot be generated from a simulator. Missing data means no scientific claim.',
    '- The held-out simulator physics was designed in response to earlier results, so its mechanism definitions are new to the suite but not independent of research decisions.',
    '- Repeat-cluster intervals with only five independent training repeats are exploratory.',
    '- Software completion and scientific attainment are different outcomes. Negative findings must not be concealed.',
    '', '## Required follow-up if a scientific gate fails','',
    'The exact unsatisfied gate remains an open research objective. Do not change this preregistered test set or relabel a failure as success. Use a separately preregistered future independent benchmark.','']
    (Path(folder)/'MASTER035_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')


def run(args):
    root=Path(args.project).resolve()
    runid='research035-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid4().hex[:6]
    out=(root/'validation_035'/'runs'/runid) if not args.resume_run else Path(args.resume_run).resolve()
    if args.resume_run:
        if out.parent!=(root/'validation_035'/'runs').resolve():
            raise ValueError('resume run must be a direct validation_035/runs subfolder')
        if not (out/'MASTER035_STATUS.json').is_file():raise FileNotFoundError('resume status missing')
        status=load(out/'MASTER035_STATUS.json')
        old=status['protocol']
        if old['phase2_source_hash']!='729b5d78cbe1e26da8cc5cca78c04958c550154bd2e1c1a717802d4e5df2eac4':
            raise ValueError('previous run did not register the expected training source')
    else:
        out.mkdir(parents=True,exist_ok=False)
        protocol={'run_id':runid,'manuscript_written':False,'phase2_source_hash':'729b5d78cbe1e26da8cc5cca78c04958c550154bd2e1c1a717802d4e5df2eac4',
          'novel_mechanism_families':MECHANISMS,'new_families_preregistered_before_this_evaluation':True,
          'novel_simulator_design_independent_of_prior_research':False,
          'evaluation_seed_ranges':{'new_physics':350000000,'interventions':351500000,
                                    'babyai':365000000,'vision':374000000,'raw_qwen':379000000},
          'repeats':args.repeats,'seeds_per_mechanism_per_repeat':args.seeds,
          'budget':args.budget,'intervention_seeds':args.intervention_seeds,
          'babyai_seeds':args.babyai_seeds,'rgb_seeds':args.rgb_seeds,
          'qwen_only_seeds_per_task':args.qwen_seeds,'qwen_only_action_budget':args.qwen_steps,
          'vision_train_episodes':args.vision_train,
          'comparison':'Robust42 vs frozen42; guarded20 vs generic20 vs mlp20; 42 vs20 comparisons exploratory only.',
          'science_gate_predeclared':True,
          'absent_external_sources_are_not_evidence':True,
          'fair_published_ppo_baseline_not_available':True}
        status={'run_id':runid,'protocol':protocol,'execution_complete':False,
                'scientific_verdict':'NOT_EVALUATED','stages':{},'failures':{},
                'scientific_flags':{},'all_scientific_objectives_achieved':False}
        save(out/'PROTOCOL035.json',protocol)
        save(out/'MASTER035_STATUS.json',status)
    training,original_sha=reference(root)
    if original_sha!=status['protocol']['phase2_source_hash']:
        raise ValueError('training source hash changed')
    if len({r['repeat'] for r in training})<status['protocol']['repeats']:
        raise ValueError('not enough original Phase2 independent training repeats')
    protocol=status['protocol']
    def checkpoint():save(out/'MASTER035_STATUS.json',status)
    def stage(key,fn):
        if status['stages'].get(key,{}).get('completed'):
            print(f'[035/REUSE] Completed stage skipped: {key}',flush=True);return
        try:
            print(f'[035/START] {key}',flush=True)
            val=fn()
            status['stages'][key]=val
            if val.get('completed',False):
                status['failures'].pop(key,None)
            if not val.get('completed',False):
                status['failures'][key]=str(val.get('blocker','reported incomplete'))
        except Exception as exc:
            status['stages'][key]={'completed':False,'blocker':f'{type(exc).__name__}: {exc}'}
            status['failures'][key]=status['stages'][key]['blocker']
            (out/f'{key}_error.txt').write_text(traceback.format_exc(),encoding='utf8')
        checkpoint()
    stage('evidence_reuse',lambda:evidence_audit(root,out/'reuse'))
    if args.mode in ('all','mechanisms'):
        from .experiment import run as mechanics
        from .interventions import run as intervene
        stage('new_mechanisms',lambda:mechanics(out/'mechanisms',training,protocol['repeats'],
            protocol['seeds_per_mechanism_per_repeat'],protocol['budget'],args.bootstrap,protocol['babyai_seeds']))
        stage('causal_interventions',lambda:intervene(out/'interventions',protocol['repeats'],
              protocol['intervention_seeds'],protocol['budget'],args.bootstrap))
    if args.mode in ('all','vision'):
        from .vision import run as visions
        stage('rgb_and_qwen',lambda:visions(out/'vision',root,training,protocol['repeats'],
            protocol['rgb_seeds'],protocol['budget'],protocol['vision_train_episodes'],
            qwen_enabled=args.qwen,qwen_calls=args.qwen_calls,
            qwen_steps=protocol['qwen_only_action_budget'],qwen_seeds=protocol['qwen_only_seeds_per_task'],
            timeout=args.vlm_timeout,auto_start_qwen=args.auto_start_qwen))
    if args.mode in ('all','external'):
        stage('external_images',lambda:external_evaluation(root,out/'external',args.external_dataset,
                allow_server=args.qwen,auto_start_qwen=args.auto_start_qwen,timeout=args.vlm_timeout))
    native=status['stages'].get('new_mechanisms',{})
    cmp=native.get('mini',{}).get('comparisons',{})
    def ci(arm):return cmp.get(arm,{}).get('cost_delta',{}).get('repeat_cluster_ci95')
    # Compute 20-to-20 matched-capacity comparison separately; the new 42
    # scalar model cannot be certified as parameter matched to generic20.
    matched_ci=None
    if native.get('completed'):
        from .eval import direct_comparison
        matched_ci=direct_comparison(out/'mechanisms'/'NOVEL035_PAIRED.csv',
                                    'guarded20','generic20',args.bootstrap)
        status['stages']['new_mechanisms']['guarded20_minus_generic20']=matched_ci
    intv=status['stages'].get('causal_interventions',{})
    vis=status['stages'].get('rgb_and_qwen',{})
    ext=status['stages'].get('external_images',{})
    flags=scientific_gate({'native_ci':matched_ci,'frozen_ci':ci('frozen'),
           'novel_family_episodes':native.get('n_episode_rows',0),
           'mechanism_effect_observed':intv.get('positive_and_negative_control_pass'),
           'integrated_rgb':vis.get('new_family_rgb_evaluated',False),
           'raw_qwen_success':vis.get('qwen_only_episode_successes',0),
           'external_verified':ext.get('independent_sources_verified',False),
           'neural_matched':False,'causal_identified':False})
    status['scientific_flags']=flags
    status['all_scientific_objectives_achieved']=flags['all_goals']
    status['scientific_verdict']='GO_FOR_ALL_ORIGINAL_CLAIMS' if flags['all_goals'] else 'NO_GO_FOR_ALL_ORIGINAL_CLAIMS'
    required={'all':('evidence_reuse','new_mechanisms','causal_interventions','rgb_and_qwen','external_images'),
              'mechanisms':('evidence_reuse','new_mechanisms','causal_interventions'),
              'vision':('evidence_reuse','rgb_and_qwen'),
              'external':('evidence_reuse','external_images')}[args.mode]
    status['execution_complete']=all(status['stages'].get(k,{}).get('completed') for k in required)
    if args.mode in ('all','vision') and args.qwen:
        if not vis.get('qwen_only_evaluated'):
            status['execution_complete']=False
            status['failures']['qwen']='Qwen was requested, but no raw Qwen action calls were recorded.'
    checkpoint();report(status,out)
    print('[035/OUTPUT]',out,flush=True)
    print('[035/SCIENCE]',status['scientific_verdict'],flush=True)
    return 0 if status['execution_complete'] else 2


def main(argv=None):
    p=argparse.ArgumentParser(description='Consolidated technical research, no manuscript')
    p.add_argument('--project',required=True)
    p.add_argument('--mode',choices=['all','mechanisms','vision','external'],default='all')
    p.add_argument('--resume-run')
    p.add_argument('--repeats',type=int,default=5)
    p.add_argument('--seeds',type=int,default=10)
    p.add_argument('--budget',type=int,default=110)
    p.add_argument('--bootstrap',type=int,default=900)
    p.add_argument('--intervention-seeds',type=int,default=10)
    p.add_argument('--babyai-seeds',type=int,default=3)
    p.add_argument('--rgb-seeds',type=int,default=2)
    p.add_argument('--vision-train',type=int,default=9)
    p.add_argument('--qwen-seeds',type=int,default=2)
    p.add_argument('--qwen-steps',type=int,default=110)
    p.add_argument('--qwen-calls',type=int,default=3)
    p.add_argument('--vlm-timeout',type=int,default=180)
    p.add_argument('--qwen',action='store_true')
    p.add_argument('--auto-start-qwen',action='store_true')
    p.add_argument('--external-dataset',default='')
    a=p.parse_args(argv)
    if min(a.repeats,a.seeds,a.budget,a.bootstrap,a.intervention_seeds,a.babyai_seeds,
          a.rgb_seeds,a.vision_train,a.qwen_seeds,a.qwen_steps,a.qwen_calls,a.vlm_timeout)<1 or a.repeats<3:
        p.error('all sizes positive and at least 3 independent training repeat groups required')
    return run(a)

if __name__=='__main__':sys.exit(main())
