"""Evaluate the already-trained native two-route PPO checkpoint. Never retrain.

All source, physics, parameters, checkpoint weights and previous results are
read-only. Status files and logs are written only to a distinct recovery folder.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import traceback
from datetime import datetime

UPSTREAM_SHA = '317da04a9a6fb26506bbd7f6c7c7e10fc0de86e0'
BASE_SHA = 'c85e57678a1eae7f19f0aae165e68cd8655fd14614b8346330a6609db1cc9c06'
OLD_COMPAT_SHA = '7553a72f16408de7b9f2a26ad66e297ae8cf2b098f9da7a61e6163f340795086'
TEST_ID = 'CausaVeri-MechHeldout024-v0'
SOURCE_RUN = 'renderfix-20261120-110540-25412'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_prior_status(data):
    if not data.get('trained') or data.get('train_result', {}).get('returncode') != 0:
        raise ValueError('Original PPO training was not confirmed complete')
    if data.get('upstream_commit') != UPSTREAM_SHA:
        raise ValueError('Original PPO upstream commit mismatch')
    if data.get('heldout_environment') != TEST_ID:
        raise ValueError('Held-out environment does not match the trained protocol')
    model = data.get('model', '')
    if not isinstance(model, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', model):
        raise ValueError('Unsafe or missing original PPO model identifier')
    episodes = data.get('eval_episodes_target')
    seed = data.get('seed')
    if not isinstance(episodes,int) or not 1 <= episodes <= 1000:
        raise ValueError('Original evaluation episode count invalid')
    if not isinstance(seed,int) or not 1 <= seed <= 10000:
        raise ValueError('Original seed invalid')
    return model, episodes, seed + 924000


def discover_checkpoint(root:Path, upstream:Path, model:str, environment:dict):
    """Respect upstream RL_STORAGE (not PROJECT_STORAGE), or its storage/ default."""
    config=environment.get('RL_STORAGE')
    storage=Path(config) if config else (upstream/'storage')
    if config and not storage.is_absolute():
        storage=upstream/storage
    checkpoint=storage/model/'status.pt'
    if not checkpoint.is_file():
        raise FileNotFoundError(f'Original upstream PPO checkpoint not found: {checkpoint}. '
                                'Upstream uses RL_STORAGE or <upstream>/storage, not PROJECT_STORAGE.')
    return storage.resolve(), checkpoint.resolve()


def extract_evaluation(text):
    reward = re.search(r'R:μσmM\s+([-+\d.]+)', text)
    steps = re.search(r'F:μσmM\s+([-+\d.]+)', text)
    if not reward or not steps:
        return None
    return {'mean_return': float(reward.group(1)),
            'mean_episode_steps': float(steps.group(1)),
            'success_rate': None,
            'note': 'Upstream reward and episode length are not proof of task success'}


def smoke_test_native():
    import numpy as np
    import gymnasium as gym
    import minigrid  # ensure native environment present
    from causaveri_neural024_evalfix.compat import register
    register()
    with_environment=[]
    for action in (2, np.array([2],dtype=np.int64),np.array([[2]],dtype=np.int64)):
        env=gym.make(TEST_ID,render_mode=None)
        try:
            env.reset(seed=76124)
            result=env.step(action)
            if len(result)!=5: raise RuntimeError('Gymnasium step signature mismatch')
            with_environment.append({'input_shape':list(np.asarray(action).shape),
                                     'reward':float(result[1]),
                                     'terminated':bool(result[2]),
                                     'truncated':bool(result[3])})
        finally: env.close()
    if len({(x['reward'],x['terminated'],x['truncated']) for x in with_environment})!=1:
        raise RuntimeError('Action normalization altered one-step physics')
    return with_environment


def execute(root:Path, run_id:str):
    root=Path(root).resolve()
    out=root/'validation_024'/'evalfix_runs'/run_id
    out.mkdir(parents=True,exist_ok=False)
    previous=root/'validation_024'/'renderfix_runs'/SOURCE_RUN
    prior_path=previous/'NEURAL024_RENDERFIX_STATUS.json'
    upstream=root/'validation_024'/'upstream'/'rl-starter-files'
    venv_py=root/'.venv'/'Scripts'/'python.exe'
    orig_env=root/'validation_024'/'src'/'causaveri_upgrade024'/'baseline_env.py'
    old_compat=root/'patches'/'Neural024RenderFix'/'src'/'causaveri_neural024_renderfix'/'compat.py'
    vendor=root/'validation_024'/'vendor_site'
    status={'patch':'024N-EVAL-ONLY','run_id':run_id,'source_training_run':SOURCE_RUN,
            'source_training_status':str(prior_path),
            'completed':False,'evaluated':False,'training_reused':True,
            'training_rerun':False,'original_ppo_source_modified':False,
            'original_physics_modified':False,'scientific_gate':'NO_GENERAL_CAUSAL_SUPERIORITY',
            'limitations':['Single trained seed; no independent replication',
                          'PPO and CausaVeri information/training budgets not matched',
                          'Results from held-out model-based environment, not external RGB/Qwen autonomy']}
    def save():
        (out/'NEURAL024_EVALFIX_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
        lines=['# Neural024 held-out evaluation-only recovery','',
               '- This recovery **does not retrain PPO** or alter its model checkpoint.',
               '- Native two-route environment and upstream PPO are unchanged.',
               f'- Source trained model run: `{SOURCE_RUN}`.',
               f'- Held-out evaluation completed: **{status["completed"]}**.',
               '- Model comparison is not fully matched for observation access or training budget.',
               '- Upstream mean return is not automatically a success-rate estimate.',
               '- Scientific gate: **NO_GENERAL_CAUSAL_SUPERIORITY**.', '']
        if status.get('metrics'):
            m=status['metrics']
            lines += [f'- PPO held-out mean return: **{m["mean_return"]:.4f}**.',
                      f'- PPO held-out mean episode length: **{m["mean_episode_steps"]:.2f}**.']
        if status.get('blocker'):lines += ['- Blocker: `'+status['blocker'].replace('`','')+'`']
        if status.get('eval_log'):lines += ['- Evaluation log: `'+status['eval_log']+'`']
        lines += ['','## Provenance','',
                  f'- Upstream commit: `{status.get("upstream_commit", "unverified")}`.',
                  f'- Source training status SHA-256: `{status.get("source_status_sha256", "unverified")}`.',
                  f'- Original environment SHA-256: `{status.get("physics_sha256", "unverified")}`.',
                  f'- Original compatibility wrapper SHA-256: `{status.get("prior_compat_sha256", "unverified")}`.',
                  '', 'No scientific superiority is inferred from command completion.']
        (out/'NEURAL024_EVALFIX_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    try:
        if not prior_path.is_file(): raise FileNotFoundError('Original trained-run status not found')
        previous_status=json.loads(prior_path.read_text(encoding='utf8'))
        model,episodes,eval_seed=validate_prior_status(previous_status)
        status.update(model=model, episodes_requested=episodes, eval_seed=eval_seed,
                      source_status_sha256=sha256(prior_path))
        if not venv_py.is_file():raise FileNotFoundError(f'Existing Python missing: {venv_py}')
        if sha256(orig_env)!=BASE_SHA:raise RuntimeError('Physics source hash mismatch; refusing altered benchmark')
        if sha256(old_compat)!=OLD_COMPAT_SHA:raise RuntimeError('Previous render_mode wrapper hash mismatch')
        status['physics_sha256']=BASE_SHA
        status['prior_compat_sha256']=OLD_COMPAT_SHA
        if not (upstream/'scripts'/'evaluate.py').is_file():raise FileNotFoundError('Upstream evaluator missing')
        model_storage, checkpoint = discover_checkpoint(root,upstream,model,os.environ)
        status['checkpoint']={'path':str(checkpoint),'sha256':sha256(checkpoint)}
        commit=subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()
        if commit!=UPSTREAM_SHA:raise RuntimeError('Upstream PPO commit mismatch')
        status['upstream_commit']=commit
        env=dict(os.environ)
        new_src=Path(__file__).resolve().parents[1]
        old_src=root/'patches'/'Neural024RenderFix'/'src'
        env['PYTHONPATH']=os.pathsep.join([str(new_src),str(old_src),str(root/'validation_024'/'src'),
                                           str(root/'validation_021'/'src'),str(vendor),env.get('PYTHONPATH','')])
        env['RL_STORAGE']=str(model_storage)
        env['PYTHONDONTWRITEBYTECODE']='1';env['PYTHONUTF8']='1'
        env['TORCH_HOME']=str(root/'.cache'/'torch')
        import sys as _sys
        _sys.path[:0]=[str(new_src),str(old_src),str(root/'validation_024'/'src'),str(root/'validation_021'/'src'),str(vendor)]
        status['native_scalar_array_smoke']=smoke_test_native()
        script="from causaveri_neural024_evalfix.compat import register; register(); import runpy; runpy.run_module('scripts.evaluate',run_name='__main__')"
        cmd=[str(venv_py),'-c',script,'--env',TEST_ID,'--model',model,
             '--episodes',str(episodes),'--procs','1','--memory','--argmax','--seed',str(eval_seed)]
        status['eval_command']=cmd
        log=out/'evaluate_heldout_only.log';status['eval_log']=str(log)
        save()
        print('[024E/EVAL] Reusing PPO checkpoint; evaluating held-out profiles only...',flush=True)
        with log.open('w',encoding='utf8') as f:
            f.write('COMMAND: '+json.dumps(cmd)+'\n');f.flush()
            process=subprocess.run(cmd,cwd=str(upstream),env=env,stdout=f,stderr=subprocess.STDOUT,check=False)
        status['eval_exit_code']=process.returncode
        if process.returncode!=0:raise RuntimeError('Held-out evaluator failed; inspect evaluate_heldout_only.log')
        status['evaluated']=True
        metrics=extract_evaluation(log.read_text(encoding='utf8',errors='replace'))
        if metrics is None:raise RuntimeError('Evaluator exit 0, but missing upstream summary metrics')
        status['metrics']=metrics
        status['completed']=True
    except Exception as e:
        status['blocker']=f'{type(e).__name__}: {e}'
        (out/'exception.txt').write_text(traceback.format_exc(),encoding='utf8')
    finally:
        save()
        print('[024E/STATUS]',out/'NEURAL024_EVALFIX_STATUS.json',flush=True)
        print('[024E/REPORT]',out/'NEURAL024_EVALFIX_REPORT.md',flush=True)
        print('[024E/COMPLETE]' if status['completed'] else '[024E/BLOCKED]',
              'Held-out PPO evaluation finished.' if status['completed'] else status.get('blocker'),flush=True)
    return status


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--project-root',required=True)
    ap.add_argument('--run-id',default='evalfix-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+str(os.getpid()))
    args=ap.parse_args()
    result=execute(Path(args.project_root),args.run_id)
    return 0 if result['completed'] else 2

if __name__=='__main__':sys.exit(main())
