"""Upstream RL-Starter-Files PPO reproducibility harness, NOT a trained neural result.

Training and evaluation are executed from upstream source, never silently
replaced with an in-house policy. For compatibility failures the status is
BLOCKED and the exact logs are retained. This is a standard-task reproduction;
it is NOT matched to the modified CausaVeri door-mechanism physics.
"""
from __future__ import annotations
import hashlib,json,os,subprocess,time,traceback
from pathlib import Path

UPSTREAM='https://github.com/lcswillems/rl-starter-files.git'
TASKS=[('MiniGrid-DoorKey-5x5-v0',False,'MiniGrid-DoorKey-5x5-v0'),
       ('BabyAI-GoToRedBallNoDists-v0',True,'BabyAI-GoToRedBallNoDists-v0'),
       ('CausaVeri-MechTrain024-v0',False,'CausaVeri-MechHeldout024-v0')]

def invoke(args,cwd,env,log,timeout=None):
    log=Path(log);log.parent.mkdir(parents=True,exist_ok=True)
    with log.open('w',encoding='utf8') as f:
        f.write('COMMAND: '+json.dumps([str(x) for x in args])+'\n')
        f.flush()
        try:
            proc=subprocess.run([str(x) for x in args],cwd=str(cwd),env=env,
                                stdout=f,stderr=subprocess.STDOUT,timeout=timeout,check=False)
            return {'returncode':proc.returncode,'log':str(log),'timeout':False}
        except Exception as ex:
            f.write('\nERROR: '+repr(ex)+'\n')
            return {'returncode':None,'log':str(log),'timeout':isinstance(ex,subprocess.TimeoutExpired),
                    'error':f'{type(ex).__name__}: {ex}'}

def check_module(python,mod,env,cwd,log):
    return invoke([python,'-c','import '+mod],cwd,env,log)['returncode']==0

def run(out,python,project,allow_network=False,frames=80000,eval_episodes=40,seeds=1):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    project=Path(project);upstream=project/'validation_024'/'upstream'/'rl-starter-files'
    vendor=project/'validation_024'/'vendor_site';vendor.mkdir(parents=True,exist_ok=True)
    status={'completed':False,'upstream_source':UPSTREAM,'upstream_commit':None,'algorithm':'official_upstream_rl_starter_files_ppo',
            'published_babyai_1_1_replication':False,'matched_modified_mechanism_tasks':False,
            'neural_agent_evaluated':False,'network_permission':bool(allow_network),'runs':[],
            'limitations':['Upstream PPO includes two standard tasks and native two-route mechanism train/held-out task',
                           'Two-route PPO receives public symbolic egocentric observation, while CausaVeri has known layout/localization; not information matched',
                           'No matched neural-versus-CausaVeri superiority inference',
                           'Paper-specific BabyAI 1.1 IL/PPO baseline is a separate, version-locked legacy protocol']}
    env=dict(os.environ);env['PROJECT_STORAGE']=str(project/'validation_024'/'neural_storage')
    env['PYTHONPATH']=os.pathsep.join([str(vendor),env.get('PYTHONPATH','')])
    env['PIP_CACHE_DIR']=str(project/'.cache'/'pip');env['TORCH_HOME']=str(project/'.cache'/'torch')
    def checkpoint(reason):
        status['blocked_reason']=reason
        (out/'NEURAL024_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
        (out/'NEURAL024_REPORT.md').write_text('# Stage 024B — Official neural PPO source\n\nBLOCKED: '+reason+'\n',encoding='utf8')
        return status
    if not upstream.exists():
        if not allow_network:
            return checkpoint('Upstream repository missing; rerun with -AllowNetwork $true to clone, or preinstall official source')
        upstream.parent.mkdir(parents=True,exist_ok=True)
        job=invoke(['git','clone','--depth','1',UPSTREAM,str(upstream)],project,env,out/'clone.log')
        if job['returncode']!=0:return checkpoint('Upstream clone failed; inspect clone.log')
    if not (upstream/'scripts'/'train.py').exists() or not (upstream/'scripts'/'evaluate.py').exists():
        return checkpoint('Official PPO train/eval files missing; refusing substitute implementation')
    commit=invoke(['git','rev-parse','HEAD'],upstream,env,out/'upstream_commit.log')
    if commit['returncode']!=0:return checkpoint('Cannot pin upstream commit')
    # Read a stable exact commit from a dedicated subprocess; cmd captured in log.
    sha=subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()
    status['upstream_commit']=sha
    if not check_module(python,'torch',env,project,out/'check_torch.log'):
        return checkpoint('PyTorch unavailable in CausaVeri environment')
    missing=[]
    for mod,dist in [('torch_ac','torch-ac'),('tensorboardX','tensorboardX')]:
        if not check_module(python,mod,env,project,out/f'check_{mod}.log'):missing.append(dist)
    if missing:
        if not allow_network:return checkpoint('Missing neural dependencies with network opt-out: '+', '.join(missing))
        job=invoke([python,'-m','pip','install','--no-deps','--target',str(vendor),
                    *missing],project,env,out/'pip_official_dependencies.log')
        if job['returncode']!=0:return checkpoint('Official dependency installation failed; existing environment unchanged')
        for mod in ('torch_ac','tensorboardX'):
            if not check_module(python,mod,env,project,out/f'recheck_{mod}.log'):
                return checkpoint(f'{mod} import failed after installation; inspect exact logs')
    status['dependencies_ok']=True
    register='import causaveri_upgrade024.baseline_env as b; b.register(); import runpy; runpy.run_module({module!r},run_name="__main__")'
    for env_name,use_text,eval_env_name in TASKS:
        for seed in range(1,int(seeds)+1):
            safe_env=env_name.replace('-','_')
            model=f'CV024_upstreamPPO_{safe_env}_seed{seed}'
            train=[python,'-c',register.format(module='scripts.train'),'--algo','ppo','--env',env_name,'--model',model,
                   '--frames',str(int(frames)),'--procs','1','--recurrence','4','--seed',str(seed),
                   '--save-interval','10']
            if use_text:train.append('--text')
            record={'task':env_name,'evaluation_environment':eval_env_name,'seed':seed,'model':model,'frames_target':int(frames),
                    'uses_text':use_text,'official_repo_commit':sha,'train_command':train,
                    'eval_result':None,'trained':False,'evaluated':False}
            log=out/f'train_{model}.log';job=invoke(train,upstream,env,log)
            record['train_result']=job
            if job['returncode']==0:
                record['trained']=True
                evaluate=[python,'-c',register.format(module='scripts.evaluate'),'--env',eval_env_name,'--model',model,
                          '--episodes',str(int(eval_episodes)),'--procs','1','--memory','--argmax','--seed',str(seed+924000)]
                if use_text:evaluate.append('--text')
                record['eval_command']=evaluate
                ev=invoke(evaluate,upstream,env,out/f'evaluate_{model}.log')
                record['eval_result']=ev;record['evaluated']=ev['returncode']==0
            status['runs'].append(record)
            (out/'NEURAL024_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
    status['completed']=bool(status['runs']) and all(r['evaluated'] for r in status['runs'])
    status['neural_agent_evaluated']=any(r['evaluated'] for r in status['runs'])
    if not status['completed']:
        status['blocked_reason']='One or more upstream PPO train/eval commands failed; inspect exact logs; no simulated scores'
    (out/'NEURAL024_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
    content=['# Stage 024B — Faithful upstream PPO executable protocol','',
       f'- Official source: `{UPSTREAM}`','- Exact local upstream commit: `'+sha+'`',
       '- Algorithm implementation and neural model: unmodified upstream RL-Starter-Files PPO.',
       '- Also trains on native CausaVeri two-route physics and tests on held-out mechanism families.',
       '- Neural baseline sees only public symbolic partial observations; CausaVeri baseline uses known map and initial pose.',
       '- Neither observation access nor learning budget is fully matched, so SOTA conclusions remain unsupported.',
       '- Must not cite as published BabyAI 1.1 benchmark reproduction without protocol/score matching.',
       '- Do not compare its standard-task score numerically against CausaVeri held-out mechanism scores.',
       '', '| Task | Seed | Train passed | Eval passed |', '|---|---:|---|---|']
    for r in status['runs']:
        content.append(f'| {r["task"]} | {r["seed"]} | {r["trained"]} | {r["evaluated"]} |')
    content+=['','Per-run command lines and stdout/stderr are preserved in training/evaluation logs.']
    (out/'NEURAL024_REPORT.md').write_text('\n'.join(content)+'\n',encoding='utf8')
    return status
