"""Multi-seed replication of unmodified upstream PPO on native two-route worlds.

Algorithm-level upstream PPO, NOT publication-level reproduction of BabyAI 1.1,
not fair observation- or interaction-matched comparison against CausaVeri.
Any missing checkpoint/dependency is a blocker; scores are never synthesized.
"""
from __future__ import annotations
import hashlib,json,os,re,subprocess,time,traceback
from pathlib import Path
from statistics import mean

UPSTREAM_SHA='317da04a9a6fb26506bbd7f6c7c7e10fc0de86e0'
TRAIN='CausaVeri-MechTrain024-v0'
HELDOUT='CausaVeri-MechHeldout024-v0'


def safe_checkpoint_id(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',value):
        raise ValueError('unsafe checkpoint id')
    return value


def sha256(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def invoke(args,cwd,env,log):
    log=Path(log);log.parent.mkdir(parents=True,exist_ok=True)
    with log.open('w',encoding='utf8') as f:
        f.write('COMMAND: '+json.dumps([str(v) for v in args])+'\n');f.flush()
        try:
            p=subprocess.run([str(v) for v in args],cwd=str(cwd),env=env,
                             stdout=f,stderr=subprocess.STDOUT,check=False)
            return {'exit_code':p.returncode,'log':str(log)}
        except Exception as exc:
            f.write('\nERROR: '+repr(exc)+'\n')
            return {'exit_code':None,'log':str(log),'error':f'{type(exc).__name__}: {exc}'}


def parse_eval(text):
    # This is the upstream RL starter-files native formatting. Missing output
    # is a protocol failure, not evidence for a zero-valued score.
    reward=re.search(r'R:μσmM\s+([-+\d.]+)',text)
    frames=re.search(r'F:μσmM\s+([-+\d.]+)',text)
    if reward is None or frames is None:return None
    return {'mean_reward':float(reward.group(1)),
            'mean_episode_length':float(frames.group(1)),
            'task_success_rate':None,
            'interpretation':'A mean return alone does not verify a success-rate claim'}


def run(out,project,python,frames=80000,eval_episodes=40,seeds=3):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    root=Path(project);py=Path(python)
    upstream=root/'validation_024'/'upstream'/'rl-starter-files'
    vendor=root/'validation_024'/'vendor_site'
    storage=root/'validation_pathb'/'neural_storage'
    storage.mkdir(parents=True,exist_ok=True)
    status={'completed':False,'source':'https://github.com/lcswillems/rl-starter-files',
            'upstream_expected_commit':UPSTREAM_SHA,
            'algorithm':'unmodified upstream rl-starter-files PPO',
            'observations':'public MiniGrid partial symbolic observation, no public global map',
            'mechanism_model_observations':'public map + prior action outcomes + known initial pose',
            'observation_budget_matched':False,'training_budget_matched':False,
            'published_babyai_1_1_baseline_reproduction':False,
            'n_training_seeds_requested':seeds,'frames_per_seed':frames,
            'eval_episodes_per_seed':eval_episodes,
            'train_environment':TRAIN,'test_environment':HELDOUT,
            'runs':[]}
    def save():
        (out/'NEURAL025_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
        lines=['# Stage 027 — Multiple independent upstream PPO seeds','',
               f'- Algorithm implementation: `{status["source"]}`',
               f'- Recorded upstream revision: `{status.get("upstream_commit","not available")}`.',
               f'- Training frames per seed: **{frames}**.',
               f'- Completed seeds: **{sum(bool(r.get("evaluated")) for r in status["runs"])} / {seeds}**.',
               '- This is **algorithm-level** PPO replication, NOT a faithful published BabyAI 1.1 score or a completely fair comparison.',
               '- PPO receives a different observation interface (public symbolic partial view) than the map-aware structured planner.',
               '- The learning budgets, exploration histories, architecture and external compute costs are not matched.',
               '- Upstream mean returns are reported, but are not sufficient by themselves to infer exact task success rates.',
               '', '| Seed | Train | Evaluate | Mean reward | Mean steps |', '|---|---|---|---:|---:|']
        for r in status['runs']:
            m=r.get('metrics') or {}
            lines.append(f'| {r["seed"]} | {r.get("trained",False)} | {r.get("evaluated",False)} | '
                         f'{m.get("mean_reward","N/A")} | {m.get("mean_episode_length","N/A")} |')
        if status.get('blocked_reason'):lines+=['','BLOCKED: '+status['blocked_reason']]
        lines+=['','No state-of-the-art or causal-superiority inference is justified by this comparison.']
        (out/'NEURAL025_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    try:
        if not upstream.joinpath('scripts','train.py').is_file():raise FileNotFoundError('upstream PPO source is not installed')
        if not upstream.joinpath('scripts','evaluate.py').is_file():raise FileNotFoundError('upstream PPO evaluator missing')
        if not py.is_file():raise FileNotFoundError('project venv not found')
        if not vendor.is_dir():raise FileNotFoundError('isolated vendor PyTorch site missing')
        sha=subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()
        status['upstream_commit']=sha
        if sha!=UPSTREAM_SHA:raise RuntimeError('upstream PPO revision differs from audited pinned commit; no silent code change')
        env=os.environ.copy()
        # The repaired torch-ac (spawn) and protobuf are installed in vendor_site.
        parts=[str(root/'validation_pathb'/'src'),str(root/'patches'/'Neural024EvalFix'/'src'),
               str(root/'patches'/'Neural024RenderFix'/'src'),str(root/'validation_024'/'src'),
               str(root/'validation_021'/'src'),str(vendor)]
        env['PYTHONPATH']=os.pathsep.join(parts+[env.get('PYTHONPATH','')])
        env['RL_STORAGE']=str(storage)
        env['PROJECT_STORAGE']=str(storage)
        env['TORCH_HOME']=str(root/'.cache'/'torch')
        env['PIP_CACHE_DIR']=str(root/'.cache'/'pip')
        # Run native MiniGrid preflight before training a long model.
        preflight='from causaveri_neural024_evalfix.compat import register; register(); import gymnasium as gym; e=gym.make("'+TRAIN+'", render_mode=None); e.reset(seed=31); e.step(2); e.close()'
        p=invoke([str(py),'-c',preflight],upstream,env,out/'preflight.log')
        if p['exit_code']!=0:raise RuntimeError('native PPO environment preflight failed; see preflight.log')
        train_script="from causaveri_neural024_evalfix.compat import register; register(); import runpy; runpy.run_module('scripts.train',run_name='__main__')"
        eval_script="from causaveri_neural024_evalfix.compat import register; register(); import runpy; runpy.run_module('scripts.evaluate',run_name='__main__')"
        for seed in range(1,seeds+1):
            model=safe_checkpoint_id(f'CVPATHB_PPO_native_seed{seed}_frames{frames}')
            ckpt=storage/model/'status.pt'
            record={'seed':seed,'model':model,'trained':False,'evaluated':False,
                    'checkpoint':str(ckpt),'training_reused':False}
            status['runs'].append(record)
            if ckpt.is_file():
                record['trained']=True
                record['training_reused']=True
                record['checkpoint_sha256']=sha256(ckpt)
            else:
                cmd=[str(py),'-c',train_script,'--algo','ppo','--env',TRAIN,'--model',model,
                     '--frames',str(frames),'--procs','1','--recurrence','4',
                     '--seed',str(seed),'--save-interval','10']
                record['train_command']=cmd
                print(f'[PATHB/NEURAL] PPO training seed {seed}/{seeds}...',flush=True)
                tr=invoke(cmd,upstream,env,out/f'train_seed{seed}.log')
                record['train_result']=tr
                if tr['exit_code']!=0:
                    record['blocked_reason']='PPO training failed; see per-seed log';save();continue
                if not ckpt.is_file():
                    record['blocked_reason']='Training exit 0 but no upstream checkpoint was found';save();continue
                record['trained']=True;record['checkpoint_sha256']=sha256(ckpt)
            cmd=[str(py),'-c',eval_script,'--env',HELDOUT,'--model',model,
                 '--episodes',str(eval_episodes),'--procs','1','--memory','--argmax',
                 '--seed',str(925000+seed*113)]
            record['eval_command']=cmd
            print(f'[PATHB/NEURAL] PPO held-out evaluation seed {seed}/{seeds}...',flush=True)
            ev=invoke(cmd,upstream,env,out/f'evaluate_seed{seed}.log')
            record['eval_result']=ev
            if ev['exit_code']==0:
                metrics=parse_eval(Path(ev['log']).read_text(encoding='utf8',errors='replace'))
                if metrics is not None:
                    record['evaluated']=True;record['metrics']=metrics
                else:record['blocked_reason']='No parseable evaluator summary'
            else:record['blocked_reason']='Native held-out PPO evaluation failed; see per-seed log'
            save()
        status['completed']=bool(status['runs']) and all(r.get('evaluated') for r in status['runs'])
        if not status['completed']:status['blocked_reason']='At least one neural seed failed; inspect individual subprocess logs'
    except Exception as exc:
        status['blocked_reason']=f'{type(exc).__name__}: {exc}'
        (out/'NEURAL025_TRACEBACK.txt').write_text(traceback.format_exc(),encoding='utf8')
    finally:save()
    return status
