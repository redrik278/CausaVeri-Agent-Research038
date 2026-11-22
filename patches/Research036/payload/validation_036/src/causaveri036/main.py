"""One auditable Research036 evaluation run. No manuscript creation/edits.

This is a research campaign, not guaranteed causal superiority. Existing 034
training evidence, 035 native outcomes and PPO checkpoints remain untouched.
Completed stages are immutable on resume. Each stage records its own blocker.
"""
from __future__ import annotations
import argparse,hashlib,json,os,sys,traceback
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from .gates import decide,require_neural_fairness
from .physics import HELDOUT_FAMILIES

TRAINING_SHA='729b5d78cbe1e26da8cc5cca78c04958c550154bd2e1c1a717802d4e5df2eac4'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def store(p,obj):
    path=Path(p);path.parent.mkdir(parents=True,exist_ok=True)
    scratch=path.with_name(path.name+'.tmp')
    scratch.write_text(json.dumps(obj,indent=2,default=str)+'\n',encoding='utf8')
    os.replace(scratch,path)
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def reference(root):
    source=Path(root)/'validation_034'/'reference'/'TRAINING028.csv'
    if not source.is_file():raise FileNotFoundError('original immutable training evidence missing')
    digest=sha(source)
    if digest!=TRAINING_SHA:raise RuntimeError('Original Phase2 public training data differs from audited SHA-256')
    from causaveri034.eval import load_training_rows
    return load_training_rows(source),digest

def audit(root,out):
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    training,sha_val=reference(root)
    old=root/'validation_035'/'runs'
    results=[]
    for file in sorted(old.glob('research035-*/MASTER035_STATUS.json')):
        try:
            data=load(file)
            if data.get('execution_complete') and data.get('stages',{}).get('new_mechanisms',{}).get('completed'):
                results.append((file,data))
        except (ValueError,OSError):continue
    if not results:raise FileNotFoundError('No completed original research035 result status to reuse')
    p,old_status=results[-1]
    expected=p.parent/'mechanisms'/'NOVEL035_PAIRED.csv'
    if not expected.is_file():raise FileNotFoundError('Native paired raw 035 result evidence missing')
    proof={'completed':True,'source_training_sha256':sha_val,
           'source_035_status_sha256':sha(p),'source_035_raw_pairs_sha256':sha(expected),
           'previous035_run':p.parent.name,'previous035_computations_rerun':False,
           'previous_PPO_weights_retrained':False,
           'source_035_scientific_verdict':old_status.get('scientific_verdict'),
           'previous_ppo_observation_matched_to_known_map_planner':False,
           'strong_published_neural_baseline_fairness_verified':False,
           'prior_success_cannot_replace_new_independent_results':True}
    store(out/'EVIDENCE036_STATUS.json',proof)
    return proof

def neural_fairness_audit(root,out):
    """Do not turn prior PPO train success into a matched published comparator."""
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    # Inspect existing status files only; no model loading, network or training.
    candidates=sorted((Path(root)/'validation_024'/'evalfix_runs').glob('*/NEURAL024_EVALFIX_STATUS.json'))
    ids=[]
    for p in candidates:
        try:
            data=load(p)
            ids.append({'path':str(p.relative_to(root)),'status_sha256':sha(p),
                        'reported_completed':bool(data.get('completed'))})
        except (OSError,ValueError):continue
    metadata={'same_task':True,'same_observations':False,'same_budget':False,
              'published_algorithm_replication':True,'identical_action_interface':False,
              'independent_seeds':True,'checkpoint_provenance':bool(ids)}
    status={'completed':True,'source_evaluation_statuses':ids,
         'prior_ppo_weights_modified_or_retrained':False,
         'prior_ppo_fairness_metadata':metadata,
         'published_neural_baseline_fairly_matched':require_neural_fairness(metadata),
         'new_42_scalar_neural_hazard_predictor_is_not_published_ppo':True,
         'blocker_for_scientific_comparison':'Prior PPO used partial symbolic views and different learning budget; local known-map planning has different information. Fair published neural-agent superiority requires a new observation/budget-matched implementation and external validation.'}
    store(out/'NEURAL_FAIRNESS036_STATUS.json',status)
    return status

def report(status,out):
    lines=['# CausaVeri-Agent — Consolidated Research 036 (technical only)','',
           f'- Run: `{status["run_id"]}`',
           f'- Computational execution complete: **{status.get("execution_complete",False)}**.',
           f'- Original ambitious scientific objectives achieved: **{status.get("all_scientific_objectives_achieved",False)}**.',
           '- **No manuscript files were generated, edited or overwritten.**',
           '- All completed Research 034/035 experiments and pretrained PPO weights remain unchanged.','',
           '| Research stage | Executed | Evidence / blocker |','|---|---|---|']
    for name,value in status.get('stages',{}).items():
        lines.append(f'| {name} | {value.get("completed",False)} | {str(value.get("blocker",value.get("state","See corresponding status")))[:170]} |')
    lines+=['','## Predeclared evidence gates','']
    for k,v in status.get('scientific_flags',{}).items():lines.append(f'- {k}: **{v}**')
    native=status.get('stages',{}).get('native42',{})
    if native.get('completed'):
        lines+=['','## Native paired mechanism comparison','',
                '| 42-mixture minus comparator | Mean penalized cost Δ | 95% exploratory repeat-cluster CI |',
                '|---|---:|---|']
        for arm,metrics in native['mini']['comparisons'].items():
            value=metrics['cost_delta']
            lines.append(f'| {arm} | {value["mean"]:+.3f} | {value["repeat_cluster_ci95"]} |')
    visual=status.get('stages',{}).get('visual',{})
    if visual.get('completed'):
        lines+=['','## Visual evaluation','',
           f'- Qwen-only: {visual.get("qwen_only_successes",0)} successes from {visual.get("qwen_only_calls",0)} calls.',
           f'- Qwen with collision guard: {visual.get("qwen_hybrid_successes",0)} successes, {visual.get("qwen_hybrid_overrides",0)} non-Qwen action overrides.',
           '- Any success due to collision-guard actions is **hybrid** success, not proof of unassisted Qwen autonomy.']
    lines+=['','## Research limitations','',
      '- Equal scalar counts do not ensure equal function classes or learning compute.',
      '- New physics is a researcher-created set of overlays (not outside independently designed benchmarks).',
      '- The native causal planner uses a public known map and start pose.',
      '- Native MiniGrid physics is modified only via the documented custom action gating.',
      '- The RGB-only Qwen episodes do not receive privileged symbolic inputs, but cannot establish external real-camera transfer.',
      '- No independent SCM identification has been established, even when controlled intervention effects are visible.',
      '- Earlier PPO is not a fully fair published neural-agent comparison; training completed once and is reused.',
      '- Without genuine independent image evidence, external generalization remains untested.',
      '- A statistical interval crossing zero is inconclusive. Five training repeats yield exploratory uncertainty only.',
      '- No additional steps are automatically performed in the background; status reflects this exact run.','']
    (Path(out)/'MASTER036_REPORT.md').write_text('\n'.join(lines),encoding='utf8')

def run(args):
    root=Path(args.project).resolve()
    path=root/'validation_036'/'runs'
    if args.resume_run:
        out=Path(args.resume_run).resolve()
        if out.parent!=path.resolve():raise ValueError('resume path is outside validation_036/runs')
        status=load(out/'MASTER036_STATUS.json')
        if status.get('protocol',{}).get('training_sha256')!=TRAINING_SHA:raise RuntimeError('resume uses different training source')
        conf=status['protocol']
        # Reuse precisely the settings of the initial run rather than silently change budgets.
        for key,now in [('repeats',args.repeats),('seeds',args.seeds),('budget',args.budget),
            ('babyai_seeds',args.babyai_seeds),('rgb_seeds',args.rgb_seeds),('qwen_seeds',args.qwen_seeds),
            ('qwen_steps',args.qwen_steps)]:
            if int(conf[key])!=int(now):raise ValueError(f'resume argument changed: {key}')
    else:
        runid='research036-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid4().hex[:6]
        out=path/runid;out.mkdir(parents=True,exist_ok=False)
        conf={'research':'CausaVeri-Agent 036','training_sha256':TRAINING_SHA,
            'repeats':args.repeats,'seeds':args.seeds,'budget':args.budget,
            'babyai_seeds':args.babyai_seeds,'bootstrap':args.bootstrap,
            'rgb_seeds':args.rgb_seeds,'qwen_seeds':args.qwen_seeds,'qwen_steps':args.qwen_steps,
            'qwen_calls':args.qwen_calls,'vision_train':args.vision_train,
            'new_family_names':list(HELDOUT_FAMILIES),
            'native_seed_prefix':360000000,'babyai_seed_prefix':361000000,
            'vision_seed_prefix':362000000,'qwen_seed_prefix':363000000,
            'predeclared_before_outcomes':True,
            'family_design_independent_of_developer':False,
            'models':'robust42 vs generic42 vs neural42, cloned frozen42 and heuristic',
            'Qwen_only_and_Qwen_plus_collision_guard_separate':True,
            'manuscript_written':False,'old_PPO_retraining':False}
        status={'run_id':runid,'protocol':conf,'execution_complete':False,'scientific_verdict':'NOT_EVALUATED',
            'stages':{},'failures':{},'scientific_flags':{},'all_scientific_objectives_achieved':False}
        store(out/'PROTOCOL036.json',conf)
        store(out/'MASTER036_STATUS.json',status)
    def checkpoint():store(out/'MASTER036_STATUS.json',status)
    def stage(name,fn):
        if status['stages'].get(name,{}).get('completed'):
            print(f'[036/REUSE] {name} already completed, skipping',flush=True);return
        try:
            print(f'[036/START] {name}',flush=True)
            result=fn()
            status['stages'][name]=result
            if result.get('completed'):
                status['failures'].pop(name,None)
            else:status['failures'][name]=str(result.get('blocker','reported incomplete'))
        except Exception as exc:
            status['stages'][name]={'completed':False,'blocker':f'{type(exc).__name__}: {exc}'}
            status['failures'][name]=status['stages'][name]['blocker']
            (out/(name+'_ERROR.txt')).write_text(traceback.format_exc(),encoding='utf8')
        checkpoint()
    training,sha_val=reference(root)
    if len({r['repeat'] for r in training})<status['protocol']['repeats']:
        raise ValueError('too few original independent training repeats')
    p=status['protocol']
    stage('evidence_audit',lambda:audit(root,out/'evidence'))
    if args.mode in ('all','native'):
        from .experiment import evaluate
        stage('native42',lambda:evaluate(out/'native',training,p['repeats'],p['seeds'],p['budget'],
                                  p['bootstrap'],p['babyai_seeds']))
    stage('neural_fairness',lambda:neural_fairness_audit(root,out/'neural'))
    if args.mode in ('all','external'):
        from causaveri035.main import external_evaluation
        stage('external',lambda:external_evaluation(root,out/'external',args.external_dataset,
                  allow_server=args.qwen,auto_start_qwen=args.auto_start_qwen,timeout=args.vlm_timeout))
    if args.mode in ('all','vision'):
        from .vision import evaluate
        stage('visual',lambda:evaluate(out/'visual',root,training,p['repeats'],p['rgb_seeds'],p['budget'],
            p['vision_train'],p['qwen_seeds'],p['qwen_steps'],p['qwen_calls'],
            enable_qwen=args.qwen,auto_start_qwen=args.auto_start_qwen,vlm_timeout=args.vlm_timeout))
    native=status['stages'].get('native42',{})
    ci=native.get('mini',{}).get('comparisons',{})
    def comparison(name):return ci.get(name,{}).get('cost_delta',{}).get('repeat_cluster_ci95')
    visual=status['stages'].get('visual',{})
    ext=status['stages'].get('external',{})
    # Objective gates are stricter than successful computation by design.
    science=decide({'cost_ci':comparison('generic42'),'frozen_ci':comparison('frozen42'),
         'native_episodes':native.get('native_episode_rows',0),
         'qwen_only_success':visual.get('qwen_only_successes',0),
         'external_verified':ext.get('independent_sources_verified',False),
         'neural_fair':status['stages'].get('neural_fairness',{}).get('published_neural_baseline_fairly_matched',False),
         'identified_scm':native.get('identified_structural_causal_model',False)})
    status['scientific_flags']=science
    status['all_scientific_objectives_achieved']=science['all_supported']
    status['scientific_verdict']='ALL_OBJECTIVES_EVIDENCED' if science['all_supported'] else 'NO_GO_FOR_ALL_ORIGINAL_CLAIMS'
    required={'all':('evidence_audit','native42','neural_fairness','external','visual'),
        'native':('evidence_audit','native42','neural_fairness'),
        'vision':('evidence_audit','neural_fairness','visual'),
        'external':('evidence_audit','neural_fairness','external')}[args.mode]
    status['execution_complete']=all(status['stages'].get(k,{}).get('completed') for k in required)
    checkpoint();report(status,out)
    print('[036/OUTPUT]',out,flush=True)
    print('[036/SCIENCE]',status['scientific_verdict'],flush=True)
    return 0 if status['execution_complete'] else 2

def main(argv=None):
    p=argparse.ArgumentParser(description='Combined technical research; manuscript excluded')
    p.add_argument('--project',required=True)
    p.add_argument('--mode',choices=('all','native','vision','external'),default='all')
    p.add_argument('--resume-run',default='')
    p.add_argument('--repeats',type=int,default=5)
    p.add_argument('--seeds',type=int,default=10)
    p.add_argument('--budget',type=int,default=110)
    p.add_argument('--bootstrap',type=int,default=900)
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
    if min(a.repeats,a.seeds,a.budget,a.bootstrap,a.babyai_seeds,a.rgb_seeds,
           a.vision_train,a.qwen_seeds,a.qwen_steps,a.qwen_calls,a.vlm_timeout)<1 or a.repeats<3:
        p.error('all sizes must be positive, at least 3 repeats required')
    return run(a)

if __name__=='__main__':sys.exit(main())
