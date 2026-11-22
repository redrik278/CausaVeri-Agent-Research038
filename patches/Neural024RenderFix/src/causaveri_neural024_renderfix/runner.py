"""Run only the previously blocked native two-route upstream PPO comparison.

No upstream PPO source modifications. The two standard-task runs are preserved.
Failed commands retain their full logs; no simulated scores or success claims.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

BASELINE_ORIGINAL_SHA256='c85e57678a1eae7f19f0aae165e68cd8655fd14614b8346330a6609db1cc9c06'
TRAIN_ID='CausaVeri-MechTrain024-v0'
TEST_ID='CausaVeri-MechHeldout024-v0'
UPSTREAM_SHA_FROM_USER='317da04a9a6fb26506bbd7f6c7c7e10fc0de86e0'
ORIGINAL_NEURAL_RUN='upgrade024-20261120-085359-cb2fe6'

def sha(path:Path)->str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def extract_evaluation(text:str):
    # Upstream evaluate.py prints means for reward (R) and episode frames (F).
    # These are NOT success rates. We never convert them into task success.
    r=re.search(r'R:μσmM\s+([-+\d.]+)\s+',text)
    f=re.search(r'F:μσmM\s+([-+\d.]+)\s+',text)
    if not r or not f:return None
    return {'mean_return':float(r.group(1)), 'mean_episode_steps':float(f.group(1)),
            'interpretation':'upstream displayed reward/episode length (not verified task success)'}

def run_command(args,cwd,env,log):
    log=Path(log);log.parent.mkdir(parents=True,exist_ok=True)
    with log.open('w',encoding='utf-8') as f:
        f.write('COMMAND: '+json.dumps(list(map(str,args)))+'\n');f.flush()
        try:
            result=subprocess.run(list(map(str,args)),cwd=str(cwd),env=env,
                                  stdout=f,stderr=subprocess.STDOUT,check=False)
            return {'returncode':result.returncode,'log':str(log)}
        except Exception as ex:
            f.write('\nERROR: '+traceback.format_exc()+'\n')
            return {'returncode':None,'log':str(log),'error':f'{type(ex).__name__}: {ex}'}

def preflight():
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA not available for native PPO run')
    import gymnasium as gym
    import minigrid
    import torch_ac
    import tensorboardX
    from causaveri_neural024_renderfix.compat import register
    register()
    results={}
    for name in (TRAIN_ID, TEST_ID):
        e=gym.make(name,render_mode=None)
        try:
            obs,info=e.reset(seed=61241)
            if not isinstance(obs,dict) or 'image' not in obs:
                raise AssertionError('Native Gymnasium observation mismatch: '+name)
            _,_,terminated,truncated,_=e.step(2)
            if not isinstance(terminated,bool) or not isinstance(truncated,bool):
                raise AssertionError('Native Gymnasium termination signature mismatch: '+name)
            results[name]={'reset':True,'step':True,'observation_keys':sorted(obs.keys())}
        finally:e.close()
    return {'cuda_available':True,'torch_version':torch.__version__, 'environments':results}

def execute(project:Path,run_id:str,frames:int,eval_episodes:int,seed:int)->dict:
    project=project.resolve()
    root=project/'validation_024'
    out=root/'renderfix_runs'/run_id
    out.mkdir(parents=True,exist_ok=False)
    upstream=root/'upstream'/'rl-starter-files'
    base_file=root/'src'/'causaveri_upgrade024'/'baseline_env.py'
    vendor=root/'vendor_site'
    py=project/'.venv'/'Scripts'/'python.exe'
    status={'patch':'024R-RENDER','run_id':run_id,'completed':False,'trained':False,
            'evaluated':False,'preflight':None,'original_two_standard_baselines_reused':True,
            'original_ppo_code_unmodified':True,'original_environment_code_unmodified':True,
            'input_neural_run':ORIGINAL_NEURAL_RUN,'original_neural_status':str(root/'runs'/ORIGINAL_NEURAL_RUN/'neural'/'NEURAL024_STATUS.json'),
            'train_environment':TRAIN_ID,'heldout_environment':TEST_ID,
            'frames_target':frames,'eval_episodes_target':eval_episodes,'seed':seed,
            'comparison_not_fully_observation_or_training_budget_matched':True,
            'scientific_gate':'NO_GENERAL_CAUSAL_SUPERIORITY'}
    def save():
        (out/'NEURAL024_RENDERFIX_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf-8')
        lines=['# Upgrade 024 — two-route native neural PPO completion','',
            '- This is a compatibility-only recovery, not a new algorithm. PPO source remains unmodified.',
            '- Original environment source remains unmodified; only a Gymnasium constructor wrapper is added.',
            f'- Train environment: `{TRAIN_ID}`; held-out evaluation: `{TEST_ID}`.',
            f'- Training completed: **{status["trained"]}**; evaluation completed: **{status["evaluated"]}**.',
            f'- Training budget requested: {frames} frames; held-out evaluation: {eval_episodes} episodes.',
            '- Prior standard DoorKey and BabyAI PPO evaluations are preserved, not rerun.',
            '- The PPO baseline has **different observation access and training budgets** from CausaVeri, so this is not evidence of causal superiority.',
            '- One seed cannot establish neural baseline reproducibility or SOTA superiority.',
            f'- Scientific claim gate: **{status["scientific_gate"]}**.',
            '']
        if status.get('evaluation_metrics'):
            x=status['evaluation_metrics']
            lines.append(f'- Upstream held-out displayed mean return: **{x["mean_return"]}**; mean steps: **{x["mean_episode_steps"]}** (not a success-rate estimate).')
        if status.get('blocker'):lines.append('- Blocker: `'+status['blocker'].replace('`','')+'`')
        if status.get('train_result'):lines.append('- Training log: `'+status['train_result']['log']+'`')
        if status.get('eval_result'):lines.append('- Evaluation log: `'+status['eval_result']['log']+'`')
        (out/'NEURAL024_RENDERFIX_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    try:
        if not py.is_file():raise FileNotFoundError(f'Missing existing venv: {py}')
        if not (upstream/'scripts'/'train.py').is_file():raise FileNotFoundError('Upstream PPO source unavailable; no substitute is used')
        if not (upstream/'scripts'/'evaluate.py').is_file():raise FileNotFoundError('Upstream PPO evaluator unavailable')
        if sha(base_file)!=BASELINE_ORIGINAL_SHA256:
            raise RuntimeError('Original two-gate baseline source SHA-256 mismatch. Refusing to substitute physics.')
        env=dict(os.environ)
        # Script is installed under project/patches/Neural024RenderFix/src/...
        src=Path(__file__).resolve().parents[1]
        env['PYTHONPATH']=os.pathsep.join([str(src),str(root/'src'),str(project/'validation_021'/'src'),str(vendor),env.get('PYTHONPATH','')])
        env['PROJECT_STORAGE']=str(root/'neural_storage')
        env['TORCH_HOME']=str(project/'.cache'/'torch')
        env['PIP_CACHE_DIR']=str(project/'.cache'/'pip')
        env['PYTHONDONTWRITEBYTECODE']='1'
        env['PYTHONUTF8']='1'
        sys.path[:0]=[str(src),str(root/'src'),str(project/'validation_021'/'src'),str(vendor)]
        os.environ['PYTHONDONTWRITEBYTECODE']='1'
        status['preflight']=preflight()
        print('[024R/PREFLIGHT] Native Gymnasium train and held-out environments pass reset/step checks.',flush=True)
        commit=subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()
        status['upstream_commit']=commit
        if commit!=UPSTREAM_SHA_FROM_USER:
            raise RuntimeError(f'Upstream source changed: {commit}; expected {UPSTREAM_SHA_FROM_USER}')
        model=f'CV024_RenderCompat_Mech_seed{seed}_{run_id[-6:]}'
        status['model']=model
        script="from causaveri_neural024_renderfix.compat import register; register(); import runpy; runpy.run_module({module!r},run_name='__main__')"
        train=[str(py),'-c',script.format(module='scripts.train'),'--algo','ppo',
               '--env',TRAIN_ID,'--model',model,'--frames',str(frames),'--procs','1',
               '--recurrence','4','--seed',str(seed),'--save-interval','10']
        status['train_command']=train
        save()
        print('[024R/TRAIN] Running original PPO training on native two-route MiniGrid...',flush=True)
        t=run_command(train,upstream,env,out/'train_native_mechanism.log')
        status['train_result']=t
        status['trained']=t['returncode']==0
        save()
        if not status['trained']:
            raise RuntimeError('PPO training failed; inspect train_native_mechanism.log')
        ev=[str(py),'-c',script.format(module='scripts.evaluate'),'--env',TEST_ID,
            '--model',model,'--episodes',str(eval_episodes),'--procs','1','--memory',
            '--argmax','--seed',str(seed+924000)]
        status['eval_command']=ev
        print('[024R/EVAL] Evaluating on held-out native mechanism profiles...',flush=True)
        er=run_command(ev,upstream,env,out/'evaluate_heldout_mechanism.log')
        status['eval_result']=er
        status['evaluated']=er['returncode']==0
        if not status['evaluated']:
            raise RuntimeError('Held-out evaluation failed; inspect evaluate_heldout_mechanism.log')
        status['evaluation_metrics']=extract_evaluation((out/'evaluate_heldout_mechanism.log').read_text(encoding='utf-8',errors='replace'))
        status['completed']=True
    except Exception as e:
        status['blocker']=f'{type(e).__name__}: {e}'
        (out/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8')
    finally:
        save()
        print('[024R/OUTPUT]',out,flush=True)
        print('[024R/STATUS]',out/'NEURAL024_RENDERFIX_STATUS.json',flush=True)
        print('[024R/REPORT]',out/'NEURAL024_RENDERFIX_REPORT.md',flush=True)
        if status['completed']:print('[024R/COMPLETE] Native PPO train and heldout evaluation both completed.',flush=True)
        else:print('[024R/BLOCKED]',status.get('blocker'),flush=True)
    return status

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--project-root',required=True)
    p.add_argument('--frames',type=int,default=80000)
    p.add_argument('--episodes',type=int,default=40)
    p.add_argument('--seed',type=int,default=1)
    p.add_argument('--run-id',default='renderfix-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+str(os.getpid()))
    x=p.parse_args()
    if not (1000<=x.frames<=10000000 and 1<=x.episodes<=1000 and 1<=x.seed<=10000):p.error('Invalid experiment parameters')
    status=execute(Path(x.project_root),x.run_id,x.frames,x.episodes,x.seed)
    return 0 if status['completed'] else 2

if __name__=='__main__':sys.exit(main())
