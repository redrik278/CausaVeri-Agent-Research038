"""One-command, 14-stage local research pipeline.

Stage statuses reflect actual execution. No automatic journal submission and no
fabrication of scientific results. The -AllowReferenceOnly flag is for engineering
checks only and must not be confused with validated multimodal agent experiments.
"""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
import numpy as np
from .world import KeyDoorWorld,oracle_policy,DOOR,GOAL
from .perception import MultimodalPerception,VisionLanguageModel,AudioPerception
from .causal import CausalDynamicsEnsemble
from .experiments import collect,train,episode,benchmark
from .agents import CoordinatorAgent,MemoryAgent,PlannerAgent,CounterfactualAgent,UncertaintyAgent,VerificationAgent

STAGES={
1:'System and project readiness',2:'Live local VLM image inference',
3:'RGB/video/audio/text perception',4:'Interactive partially observed simulation',
5:'Interventional training data',6:'Learned causal dynamics ensemble',
7:'Counterfactual planning operation',8:'Six-agent integration',
9:'Uncertainty estimation and verification',10:'Persistent memory and guarded adaptation',
11:'Closed-loop autonomous execution',12:'Baseline benchmark',
13:'Ablations and experiment analysis',14:'Evidence-based manuscript draft'}

def save_json(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,default=float),encoding='utf-8')

def stage_run(n,root,reference_only=False,pilot_seeds=4):
    root=Path(root)
    if n==1:
        dirs=('models','datasets','experiments','logs','paper','memory','cache','tmp','tools','src','configs','scripts')
        for directory in dirs:(root/directory).mkdir(exist_ok=True)
        free=shutil.disk_usage(root).free/(1024**3)
        res={'python':sys.version,'platform':platform.platform(), 'disk_free_GB':round(free,2),
             'NVIDIA_SMI':False,'reference_only':reference_only}
        try:
            proc=subprocess.run(['nvidia-smi'],capture_output=True,text=True,timeout=15)
            res['NVIDIA_SMI']=(proc.returncode==0)
            res['nvidia_smi_output']=proc.stdout[:1800]
        except (FileNotFoundError,subprocess.TimeoutExpired): pass
        if free<12:raise RuntimeError('Less than 12 GiB free on the project drive. Model download requires substantial space.')
        if not reference_only and not res['NVIDIA_SMI']:
            raise RuntimeError('nvidia-smi failed; GPU execution mode cannot be verified')
        return res
    if n==2:
        env=KeyDoorWorld(7)
        img=env.render(root/'experiments'/'stage02_vlm_sample.png')
        if reference_only: return {'status':'skipped','reason':'VLM not tested in reference-only mode; NOT a full multimodal research run.'}
        pred=VisionLanguageModel().describe(img,env.observation()['mission'])
        if not all(k in pred for k in ('x','y','door_open')):
            raise ValueError('Local VLM failed structured visual-state parsing')
        save_json(root/'experiments'/'vlm_smoke.json',pred)
        return {'status':'verified_live_model','result':pred}
    if n==3:
        env=KeyDoorWorld(9); im=env.render(root/'experiments'/'modality_frame.png')
        wav=env.audio(root/'experiments'/'modality_audio.wav')
        agent=MultimodalPerception(require_vlm=not reference_only)
        b,e=agent.observe(im,wav,env.observation()['mission'],step=0)
        for _ in range(3):env.step(3)
        # Audio event should be from waveform, not environment event metadata.
        env.last_event='key_picked'
        audio_path=env.audio(root/'experiments'/'modality_event.wav')
        audio=AudioPerception().decode(audio_path)
        if audio!='key_picked': raise AssertionError('waveform audio classifier failed')
        if 'image_path' not in e or 'instruction' not in e:raise AssertionError('incomplete perception evidence')
        return {'observed_belief':b,'audio_event_from_waveform':audio,'live_vlm_calls':agent.calls,
                'video':'sequence-of-RGB-frames interface available; temporal episode frames saved in stage11'}
    if n==4:
        successes=[]
        for i in range(8):
            env=KeyDoorWorld(seed=i+31)
            for t in range(45):
                env.step(oracle_policy(env.vector()))
                if env.goal:break
            successes.append(int(env.goal))
        if not all(successes):raise AssertionError('oracle-driven environment solvability smoke test failed')
        return {'oracle_diagnostic_solved':sum(successes),'of':len(successes),
                'warning':'Privileged offline oracle is NOT used for reported agent baseline'}
    if n==5:
        report=collect(root/'datasets',episodes=40,max_steps=45)
        if report['transitions']<100:raise AssertionError('insufficient collected transition samples')
        return report
    if n==6:
        return train(root)
    if n==7:
        model=CausalDynamicsEnsemble.load(root/'models'/'causal_ensemble.pkl')
        s=KeyDoorWorld(42).vector()
        a,b=model.predict(s,3),model.predict(s,6)
        alt=model.counterfactual(s,6,s,3)
        if not np.isfinite(alt).all():raise AssertionError('nonfinite counterfactual prediction')
        return {'sample_intervention_difference_norm':float(np.linalg.norm(a[0]-b[0])),
                'additive_abduction_prediction':alt.tolist(),
                'qualification':'Single-step additive-noise structural approximation; not independently identified categorical counterfactual.'}
    if n==8:
        mem=MemoryAgent(root/'memory'/'experiences.sqlite3')
        try:
            c=CoordinatorAgent(CausalDynamicsEnsemble.load(root/'models'/'causal_ensemble.pkl'),mem)
            env=KeyDoorWorld(77)
            image=env.render(root/'experiments'/'agents.png')
            wav=env.audio(root/'experiments'/'agents.wav')
            belief,_=MultimodalPerception(require_vlm=False).observe(image,wav,env.observation()['mission'])
            decision=c.decide(belief)
            if not isinstance(decision.action,int):raise AssertionError('action must be an int')
            return {'agents': ['planner','counterfactual','uncertainty','verifier','memory','coordinator'],
                    'decision':vars(decision)}
        finally:mem.close()
    if n==9:
        report=json.loads((root/'experiments'/'model_validation.json').read_text(encoding='utf-8'))
        q=float(report['q90_mean_absolute_error'])
        if not np.isfinite(q): raise AssertionError('nonfinite calibration proxy')
        return {'validation_q90_absolute_error':q,'uncertainty_proxy_calibrated':False,
                'note':'Uncertainty calibration requires held-out episode-level calibration; current pilot only reports a diagnostic quantile.'}
    if n==10:
        # Fit candidate with NEW intervention trajectory data, gate against an
        # episode-disjoint probe set; update the approved checkpoint only if improved.
        from .experiments import collect as collect_adaptation
        collect_adaptation(root/'datasets'/'adaptation',episodes=12,max_steps=45,seed_offset=601)
        collect_adaptation(root/'datasets'/'heldout_adaptation_probe',episodes=8,max_steps=45,seed_offset=901)
        old=np.load(root/'datasets'/'transitions.npz')
        recent=np.load(root/'datasets'/'adaptation'/'transitions.npz')
        probe=np.load(root/'datasets'/'heldout_adaptation_probe'/'transitions.npz')
        current=CausalDynamicsEnsemble.load(root/'models'/'causal_ensemble.pkl')
        x=np.vstack([old['X'],recent['X']]);y=np.vstack([old['Y'],recent['Y']])
        regimes=np.concatenate([old['regime'],recent['regime']])
        candidate=CausalDynamicsEnsemble(members=5,seed=99).fit(x,y,regimes)
        base_pred=np.mean(np.stack([m.predict(probe['X']) for m in current.models]),axis=0)
        new_pred=np.mean(np.stack([m.predict(probe['X']) for m in candidate.models]),axis=0)
        old_mse=float(np.mean((base_pred-probe['Y'])**2))
        new_mse=float(np.mean((new_pred-probe['Y'])**2))
        accepted=bool(new_mse<old_mse)
        if accepted:
            candidate.save(root/'models'/'adapted_approved.pkl')
        result={'old_mse_heldout_episodes':old_mse,'candidate_mse_heldout_episodes':new_mse,
                'new_intervention_episodes':12,'heldout_episode_seeds':'901..908',
                'accepted':accepted,
                'limitation':'One approved/rejected update is an adaptation mechanism smoke test, not proof of robust self-evolution.'}
        save_json(root/'experiments'/'adaptation.json',result)
        return result
    if n==11:
        return episode(root,seed=201,mode='full',require_vlm=not reference_only,max_steps=45,save_frames=True)
    if n==12:
        return benchmark(root,seeds=tuple(range(301,301+pilot_seeds)),require_vlm=not reference_only,modes=('direct','full'))
    if n==13:
        summary=benchmark(root,seeds=tuple(range(301,301+pilot_seeds)),require_vlm=not reference_only,
                          modes=('no_causal','no_memory','no_uncertainty'))
        from .evaluation import make_report
        return {'ablation_summary':summary,'analysis':make_report(root)}
    if n==14:
        from .evaluation import write_manuscript
        return write_manuscript(root,reference_only=reference_only)
    raise ValueError(n)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',required=True)
    parser.add_argument('--stage',type=int)
    parser.add_argument('--reference-only',action='store_true',help='engineering checks WITHOUT live multimodal model; NOT full research')
    parser.add_argument('--pilot-seeds',type=int,default=4)
    args=parser.parse_args()
    root=Path(args.root).resolve()
    root.mkdir(parents=True,exist_ok=True)
    n=args.stage
    if n is None: raise SystemExit('Run through the PowerShell orchestrator, or pass --stage N (1..14).')
    if n not in STAGES: raise SystemExit('Invalid stage number')
    started=time.time()
    print(f'[STAGE {n:02d}/14] {STAGES[n]}',flush=True)
    try:
        output=stage_run(n,root,args.reference_only,args.pilot_seeds)
        result={'stage':n,'name':STAGES[n],'status':'passed' if output.get('status')!='skipped' else 'skipped',
                'duration_seconds':round(time.time()-started,2),'data':output,
                'timestamp':dt.datetime.now(dt.timezone.utc).isoformat()}
        save_json(root/'logs'/f'stage_{n:02d}.json',result)
        print(json.dumps(result,indent=2,default=float),flush=True)
    except Exception as exc:
        result={'stage':n,'name':STAGES[n],'status':'failed','error':repr(exc),
                'duration_seconds':round(time.time()-started,2),
                'timestamp':dt.datetime.now(dt.timezone.utc).isoformat()}
        save_json(root/'logs'/f'stage_{n:02d}.json',result)
        print(json.dumps(result,indent=2),file=sys.stderr,flush=True)
        raise

if __name__=='__main__': main()
