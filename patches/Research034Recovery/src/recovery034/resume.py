"""Resume only blocked Research 034 tracks, retaining previous evidence byte-for-byte.

This recovery does not modify source, checkpoints, prior run outputs or manuscript.
It creates an independently linked recovery directory and reports science separately
from software execution. The original campaign was blocked at Python imports.
"""
from __future__ import annotations
import argparse, hashlib, importlib, json, sys, traceback
from datetime import datetime
from pathlib import Path
from uuid import uuid4

TRACKS=('native','interventions','rgb_integration')

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def save(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,default=str)+'\n',encoding='utf-8')

def discover_source_paths(root):
    root=Path(root)
    paths=[]
    for folder in sorted(root.glob('validation_*')):
        src=folder/'src'
        if src.is_dir():paths.append(str(src))
    vendor=root/'validation_024'/'vendor_site'
    if vendor.is_dir():paths.append(str(vendor))
    for old in ('Neural024EvalFix','Neural024RenderFix'):
        src=root/'patches'/old/'src'
        if src.is_dir():paths.append(str(src))
    return paths

def select_previous_run(root):
    container=Path(root)/'validation_034'/'runs'
    choices=[]
    for directory in container.glob('research034-20*'):
        if not directory.is_dir() or not (directory/'MASTER034_STATUS.json').is_file():continue
        try:
            state=json.loads((directory/'MASTER034_STATUS.json').read_text(encoding='utf-8-sig'))
        except (OSError,ValueError):continue
        if not state.get('execution_complete') and (not state.get('stages',{}).get('native',{}).get('completed',False)):
            choices.append(directory)
    if not choices:raise FileNotFoundError('No eligible incomplete Research 034 run with a status file')
    return sorted(choices,key=lambda x:x.stat().st_mtime)[-1]

def validate_prior(status):
    prior=status.get('stages',{})
    for stage in ('offline_replay','neural_fairness'):
        if not prior.get(stage,{}).get('completed',False):
            raise ValueError('Previous '+stage+' must be complete to avoid unnecessary rerun')
    protocol=status.get('protocol',{})
    needed=('repeats','seeds','budget','babyai_seeds','rgb_seeds','vision_train')
    if any(k not in protocol for k in needed):raise ValueError('Original protocol incomplete; refusing to guess parameters')
    for name in needed:
        if int(protocol[name])<1:raise ValueError('Invalid original experiment parameter: '+name)
    return protocol

def preflight_imports():
    """Run the original modules' actual imports before executing any long experiment."""
    names=('causaveri034.native','causaveri034.intervention','causaveri034.rgb_integration',
           'causaveri034.main','causaveri_finalval.agents','causaveri_pathb.mechanism',
           'causaveri_decision020.beliefs','causaveri_nav.navigation',
           'causaveri_nav005.inventory','causaveri_nav006.integration',
           'causaveri_nav007.vision','causaveri_nav007b.runner',
           'causaveri_upgrade024.vision','causaveri_pathb.server','gymnasium','minigrid')
    for name in names:
        try:importlib.import_module(name)
        except Exception as exc:
            raise ImportError(f'Preflight import {name} failed: {type(exc).__name__}: {exc}') from exc
    from causaveri034.native import _deps
    _deps()
    return names

def completion_state(stages,qwen_requested):
    return all(stages.get(k,{}).get('completed',False) for k in TRACKS) and (
        not qwen_requested or bool(stages.get('rgb_integration',{}).get('qwen_evaluated',False)))

def scientific_gate(stages,prior):
    """Use original evidence-gate implementation; never infer missing evidence."""
    try:from causaveri034.eval import compute_evidence_gate
    except ImportError:
        return {'new_native_evaluation':False,'all_goals':False,
                'note':'Original campaign evidence-gate module unavailable'}
    native=stages.get('native',{});visual=stages.get('rgb_integration',{})
    comparisons=native.get('mini',{}).get('comparisons',{})
    generic=comparisons.get('generic20',{}).get('cost_delta',{}).get('repeat_cluster_ci95')
    frozen=comparisons.get('frozen',{}).get('cost_delta',{}).get('repeat_cluster_ci95')
    return compute_evidence_gate({'native_n':native.get('episodes',0),
       'matched_cost_ci':generic,'frozen_cost_ci':frozen,
       'rgb_integrated_n':visual.get('n_episodes',0),
       'qwen_success':visual.get('raw_qwen_successes',0),
       'external_verified_n':0,'matched_neural':False,'causal_identified':False,
       'new_mechanism_family':False})

def resume(root,previous=None,*,bootstrap=900,intervention_seeds=10,qwen_calls=3,
           vlm_timeout=180,auto_start_qwen=True,dry_run=False):
    root=Path(root).resolve()
    old=Path(previous).resolve() if previous is not None else select_previous_run(root).resolve()
    if old.parent!= (root/'validation_034'/'runs').resolve():
        raise ValueError('Previous status must be an original run in validation_034/runs')
    source=old/'MASTER034_STATUS.json'
    original=json.loads(source.read_text(encoding='utf-8-sig'))
    args=validate_prior(original)
    if any(original['stages'].get(k,{}).get('completed',False) for k in TRACKS):
        raise ValueError('Recovery is only for the original run with all three tracks blocked; no rerun of successful native tests')
    stamp=datetime.now().strftime('%Y%m%d-%H%M%S')
    out=root/'validation_034'/'recovery_runs'/f'research034-recovery-{stamp}-{uuid4().hex[:6]}'
    out.mkdir(parents=True,exist_ok=False)
    state={'recovery_run_id':out.name,'source_run_id':original.get('run_id',old.name),
         'source_status_sha256':sha256(source),'source_run_folder':str(old),
         'source_training_sha256':None,
         'original_results_unchanged':True,'reused_prior_stages':{
             'offline_replay':True,'neural_fairness':True},
         'execution_complete':False,'stages':{},'errors':{},
         'protocol':{**args,'bootstrap':bootstrap,'intervention_seeds':intervention_seeds,
                     'qwen_calls':qwen_calls,'vlm_timeout':vlm_timeout,
                     'auto_start_qwen':bool(auto_start_qwen)},
         'scientific_verdict':'NO_GO_FOR_ALL_ORIGINAL_CLAIMS',
         'notes':['This run resumes only three previously BLOCKED tracks.',
                  'Original replay/PPO evidence and files are not modified or repeated.',
                  'Qwen can fail independently; scientific and execution status are distinct.',
                  'Unseen mechanism families, fair published neural baseline, SCM identification and external images are not supplied.']}
    def checkpoint():save(out/'RECOVERY034_STATUS.json',state)
    checkpoint()
    try:
        if dry_run:return 0,out
        try:
            imported=preflight_imports()
            state['import_preflight']={'completed':True,'modules':imported}
        except Exception as exc:
            state['errors']['preflight']=f'{type(exc).__name__}: {exc}'
            (out/'preflight_error.txt').write_text(traceback.format_exc(),encoding='utf-8')
            state['import_preflight']={'completed':False,'blocker':state['errors']['preflight']}
            return 2,out
        checkpoint()
        from causaveri034.eval import load_training_rows
        ref=root/'validation_034'/'reference'/'TRAINING028.csv'
        if not ref.is_file():raise FileNotFoundError('Original immutable TRAINING028.csv missing')
        state['source_training_sha256']=sha256(ref)
        original_input=old/'INPUT_SHA256034.json'
        if original_input.is_file():
            record=json.loads(original_input.read_text(encoding='utf-8-sig'))
            if record.get('TRAINING028.csv')!=state['source_training_sha256']:
                raise RuntimeError('Immutable training evidence changed since original run')
        training=load_training_rows(ref)
        if len({r['repeat'] for r in training})<int(args['repeats']):
            raise ValueError('Not enough immutable prior training repeats')
        checkpoint()
        def step(name,fn):
            print('[034-RECOVER/START]',name,flush=True)
            try:
                x=fn()
                state['stages'][name]=x
                if not x.get('completed',False):state['errors'][name]=str(x.get('blocker','Stage did not complete'))
            except Exception as exc:
                state['stages'][name]={'completed':False,'blocker':f'{type(exc).__name__}: {exc}'}
                state['errors'][name]=state['stages'][name]['blocker']
                (out/f'{name}_error.txt').write_text(traceback.format_exc(),encoding='utf-8')
            finally:checkpoint()
        def native():
            from causaveri034.native import native_evaluation
            return native_evaluation(out/'native',training,int(args['repeats']),int(args['seeds']),
                                     int(args['budget']),int(bootstrap),int(args['babyai_seeds']))[0]
        def interven():
            from causaveri034.intervention import run_interventions
            return run_interventions(out/'interventions',int(args['repeats']),int(intervention_seeds),int(args['budget']))
        def vision():
            from causaveri034.rgb_integration import run_rgb_integration
            return run_rgb_integration(out/'rgb_integration',training,int(args['repeats']),
               int(args['rgb_seeds']),int(args['budget']),int(args['vision_train']),
               qwen=bool(args.get('qwen_requested')),qwen_calls=int(qwen_calls),
               qwen_timeout=int(vlm_timeout),auto_start_qwen=bool(auto_start_qwen),root=root,
               raw_qwen_steps=int(args['raw_qwen_step_limit']))
        step('native',native)
        step('interventions',interven)
        step('rgb_integration',vision)
        state['scientific_flags']=scientific_gate(state['stages'],original)
        if bool(args.get('qwen_requested')) and not state['stages'].get('rgb_integration',{}).get('qwen_evaluated',False):
            state['errors']['qwen']='Requested Qwen but no real Qwen-only action calls were recorded'
        state['execution_complete']=completion_state(state['stages'],bool(args.get('qwen_requested')))
        state['scientific_verdict']='GO_FOR_ALL_ORIGINAL_CLAIMS' if state['scientific_flags']['all_goals'] else 'NO_GO_FOR_ALL_ORIGINAL_CLAIMS'
        return (0 if state['execution_complete'] else 2),out
    except Exception as exc:
        state['errors']['recovery']=f'{type(exc).__name__}: {exc}'
        (out/'recovery_error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        return 2,out
    finally:
        state['original_results_unchanged']=sha256(source)==state['source_status_sha256']
        if not state['original_results_unchanged']:
            state['errors']['immutable_source']='Original run status changed during recovery'
            state['execution_complete']=False
        checkpoint()
        lines=['# Research 034 — Evaluation-only recovery', '',
               f'- Original blocked run: `{old.name}`',f'- New recovery run: `{out.name}`',
               f'- Original results unchanged: **{state["original_results_unchanged"]}**.',
               '- Offline replay: **reused**, not rerun.',
               '- Three-seed PPO evidence audit: **reused**, not retrained or rerun.',
               f'- Software execution complete: **{state["execution_complete"]}**.',
               f'- Scientific verdict: **{state["scientific_verdict"]}**.', '',
               '| Recovered experiment | Completed | Detail |','|---|---|---|']
        for key in TRACKS:
            x=state['stages'].get(key,{})
            lines.append(f'| {key} | {x.get("completed",False)} | {str(x.get("blocker", "See stage folder for report and raw results"))} |')
        lines+=['','## Scientific interpretation','',
                '- Native held-out seeds are new, but mechanism families were exposed in earlier phases.',
                '- RGB feedback feeds the causal model; mapping and initial localization remain public symbolic/known.',
                '- A real Qwen raw-RGB result must be scored separately from the hybrid decoder.',
                '- PPO evidence remains not observation-/budget-matched; no strong published baseline superiority claim.',
                '- No causal SCM identification or external camera validation is generated by this recovery.',
                '- No manuscript was created or modified.','']
        for key,value in state['errors'].items():lines.append(f'- BLOCKER {key}: {value}')
        (out/'RECOVERY034_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        print('[034-RECOVER/OUTPUT]',out,flush=True)
        print('[034-RECOVER/SCIENCE]',state['scientific_verdict'],flush=True)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',required=True)
    p.add_argument('--previous-run')
    p.add_argument('--bootstrap',type=int,default=900)
    p.add_argument('--intervention-seeds',type=int,default=10)
    p.add_argument('--qwen-calls',type=int,default=3)
    p.add_argument('--vlm-timeout',type=int,default=180)
    p.add_argument('--no-auto-start-qwen',action='store_true')
    args=p.parse_args(argv)
    if min(args.bootstrap,args.intervention_seeds,args.qwen_calls,args.vlm_timeout)<1:
        p.error('all experimental parameters must be positive')
    code,out=resume(args.project,args.previous_run,bootstrap=args.bootstrap,
                    intervention_seeds=args.intervention_seeds,qwen_calls=args.qwen_calls,
                    vlm_timeout=args.vlm_timeout,auto_start_qwen=not args.no_auto_start_qwen)
    print('[034-RECOVER/STATUS]',out/'RECOVERY034_STATUS.json',flush=True)
    return code

if __name__=='__main__':sys.exit(main())
