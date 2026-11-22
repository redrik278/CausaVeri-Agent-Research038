"""Open-loop Qwen vs RGB feedback and collision-corrected hybrid.

Image collision check is a policy-side self-observation approximation, not a
privileged pose oracle. Overrides are logged separately: successes are *not*
credited to pure Qwen if rule-based actions were needed.
"""
from __future__ import annotations
import hashlib

def deterministic_rgb_fingerprint(data):
    # Accept encoded bytes from the real rendered public RGB image.
    if hasattr(data,'tobytes'):data=data.tobytes()
    if not isinstance(data,bytes):raise ValueError('must supply RGB bytes')
    return hashlib.sha256(data).hexdigest()[:24]

def safe_discrete_action(reply):
    if not isinstance(reply,dict) or not reply.get('valid'):return None
    n=reply.get('action')
    return n if type(n) is int and 0<=n<=6 else None

class CollisionMemory:
    def __init__(self):self.consecutive_still_forwards=0;self.turns=0
    @property
    def stuck(self):return self.consecutive_still_forwards>=2
    def after_step(self,before,after,action):
        old=deterministic_rgb_fingerprint(before);new=deterministic_rgb_fingerprint(after)
        if action==2 and old==new:self.consecutive_still_forwards+=1
        else:self.consecutive_still_forwards=0
    def guard(self,action):
        if self.stuck and action==2:
            chosen=(0 if self.turns%2==0 else 1)
            self.turns+=1;self.consecutive_still_forwards=0
            return chosen,True
        return action,False

def raw_episode(env_name,seed,client,out,action_budget=110,collision_guard=False):
    """Actual RGB-only Qwen decisions, optionally with logged RGB-collision overrides.

    The agent is NOT given obs['image'], obs['direction'], native position,
    simulator labels, or a map. The environment's native position is not read.
    """
    from pathlib import Path
    import json
    from causaveri_nav007.runner import make_env
    from causaveri_nav006.integration import render_public_rgb
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    env=make_env(env_name);mem=CollisionMemory()
    history=[];trace=[];calls=0;used=0;invalid=0;overrides=0;changes=0
    success=0;steps=0;terminated=False;truncated=False
    try:
        obs,_=env.reset(seed=int(seed));mission=str(obs.get('mission',''))
        # All pose and symbolic observations are withheld from the controller.
        for t in range(action_budget):
            rgb=render_public_rgb(env,obs)
            before=rgb.tobytes()
            try:
                response=client.decide_action(rgb,mission,history[-12:])
                action=safe_discrete_action(response)
            except Exception as exc:
                action=None;response={'valid':False,'error':f'{type(exc).__name__}: {exc}'}
            calls+=1
            if action is None:
                invalid+=1
                # Record invalid decisions rather than substitute an 'oracle'.
                action=6
            else:used+=1
            proposed=action
            if collision_guard:
                action,changed=mem.guard(action)
                overrides+=int(changed)
            obs2,reward,terminated,truncated,_=env.step(action)
            next_rgb=render_public_rgb(env,obs2)
            mem.after_step(before,next_rgb.tobytes(),action)
            unchanged=deterministic_rgb_fingerprint(before)==deterministic_rgb_fingerprint(next_rgb.tobytes())
            changes+=int(not unchanged)
            row={'step':t,'model_action':proposed,'executed_action':action,
                 'action_override':int(action!=proposed),
                 'view_unchanged':unchanged,'estimated_consecutive_still_forwards':mem.consecutive_still_forwards,
                 'reward':float(reward)}
            if t<100:trace.append(row)
            history.append({'action':int(action),'feedback':'RGB view unchanged' if unchanged else 'RGB view changed',
                            'model_action':int(proposed),'action_changed_by_safety_guard':bool(action!=proposed)})
            history=history[-12:]
            obs=obs2;steps+=1
            if terminated or truncated:
                success=int(bool(terminated and reward>0))
                break
        summary={'environment':env_name,'seed':int(seed),'controller':
                 'qwen_rgb_collision_guard' if collision_guard else 'qwen_rgb_history_only',
                 'success':success,'steps':steps,'qwen_calls':calls,
                 'valid_qwen_actions':used,'invalid_qwen_actions':invalid,
                 'rule_based_action_overrides':overrides,'visual_changes':changes,
                 'terminated':int(terminated),'truncated':int(truncated),
                 'pose_or_symbolic_decision_input':False,
                 'raw_qwen_only':not collision_guard,
                 'scientific_attribution':'Hybrid successes not credited as Qwen-only' if collision_guard else 'Qwen-only decisions'}
        (out/'TRACE036.json').write_text(json.dumps({'summary':summary,'trajectory':trace},indent=2)+'\n',encoding='utf8')
        return summary
    finally:env.close()


def rgb_mechanism_episode(seed,geom,physics,budget,model,arm,family,decoder,client=None,qwen_calls=3):
    from causaveri_finalval import world
    from causaveri034.native import run_episode
    from unittest.mock import patch
    original=world.make_world
    def new_world(*args,**kw):return __import__('causaveri036.physics',fromlist=['UnknownGateKernel']).UnknownGateKernel(original(*args,**kw),geom,family,seed)
    native='rgb_qwen_guarded' if arm=='qwen_guarded_rgb' else 'rgb_guarded'
    with patch.object(world,'make_world',new_world):
        result=run_episode('minigrid',seed,geom,physics,budget,native,
            {'guarded':model},decoder=decoder,client=client,qwen_calls_limit=qwen_calls)
    result['policy']=arm
    return result


def evaluate(out,root,training,repeats=5,seeds=2,budget=110,vision_train=9,
             qwen_seeds=2,qwen_steps=110,qwen_calls=3,enable_qwen=True,
             auto_start_qwen=True,vlm_timeout=180):
    """RGB mechanism-policy and separately attributed Qwen-only/hybrid evaluation."""
    from pathlib import Path
    from collections import defaultdict
    from statistics import mean
    import json
    from causaveri_finalval import world
    from causaveri_nav007b.runner import fit_decoder
    from causaveri_nav007.vision import LocalVisionClient
    from causaveri_pathb.server import QwenSession
    from causaveri034.eval import dump_csv
    from .models import replay_pretraining
    from .physics import HELDOUT_FAMILIES
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    status={'completed':False,'qwen_requested':bool(enable_qwen),
         'renderer_supervised_decoder':True,'visual_known_route_map_and_pose':True,
         'raw_qwen_decisions_separate_from_collision_guard':True,
         'external_camera_generalization':False,'qwen_only_successes':0,'qwen_only_calls':0}
    decoder=fit_decoder(['BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0'],81236000,vision_train,steps=65)
    models={r:replay_pretraining(training,r)[0] for r in range(repeats)}
    rgb=[];qwen=[];traces={}
    with QwenSession(root,out/'qwen_runtime','http://127.0.0.1:18888/v1/chat/completions',
        auto_start=(enable_qwen and auto_start_qwen),keep=False) if enable_qwen else _NoQwen() as session:
        status['qwen_available']=bool(getattr(session,'ready_id',None))
        status['qwen_runtime_error']=getattr(session,'blocker',None)
        client=None
        if status['qwen_available']:
            try:client=LocalVisionClient(url='http://127.0.0.1:18888/v1/chat/completions',timeout=vlm_timeout)
            except Exception as exc:status['qwen_runtime_error']=f'{type(exc).__name__}: {exc}'
        for rep in range(repeats):
            for ix,family in enumerate(HELDOUT_FAMILIES):
                for i in range(seeds):
                    seed=362000000+rep*500000+ix*20000+i*199
                    geom=world.layout(seed,heldout=True)
                    physics=world.profile(seed,'paint_original')
                    policies=[('mixture42_rgb',models[rep]['robust42']),
                              ('generic42_rgb',models[rep]['generic42'])]
                    if client is not None and i==0:policies.append(('qwen_guarded_rgb',models[rep]['robust42']))
                    for arm,model in policies:
                        result=rgb_mechanism_episode(seed,geom,physics,budget,model,arm,family,
                            decoder,client if arm=='qwen_guarded_rgb' else None,qwen_calls)
                        sample=result.pop('trace')
                        result.update({'repeat':rep,'family':family,'seed':seed})
                        rgb.append(result)
                        if rep==0 and i==0:traces[f'{arm}/{family}']=sample
            print(f'[036/RGB] Native RGB repeat {rep+1}/{repeats} complete',flush=True)
        if client is not None:
            tasks=['BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0']
            for env_name in tasks:
                for i in range(qwen_seeds):
                    seed=363000000+(0 if env_name==tasks[0] else 10000)+i*347
                    for mode in (False,True):
                        name='guarded' if mode else 'raw'
                        trace_dir=out/'qwen_trajectories'/f'{env_name}_{seed}_{name}'
                        try:
                            row=raw_episode(env_name,seed,client,trace_dir,qwen_steps,mode)
                        except Exception as exc:
                            row={'environment':env_name,'seed':seed,'controller':
                                 'qwen_rgb_collision_guard' if mode else 'qwen_rgb_history_only',
                                 'success':0,'steps':0,'qwen_calls':0,'valid_qwen_actions':0,
                                 'invalid_qwen_actions':0,'rule_based_action_overrides':0,
                                 'error':f'{type(exc).__name__}: {exc}'}
                        qwen.append(row)
    dump_csv(out/'RGB_MECHANISMS036.csv',rgb)
    dump_csv(out/'QWEN_PAIRED036.csv',qwen)
    (out/'RGB_SAMPLE_TRACES036.json').write_text(json.dumps(traces,indent=2)+'\n',encoding='utf8')
    raw=[r for r in qwen if r['controller']=='qwen_rgb_history_only']
    hybrid=[r for r in qwen if r['controller']=='qwen_rgb_collision_guard']
    summary={}
    for arm in sorted({r['policy'] for r in rgb}):
        ar=[r for r in rgb if r['policy']==arm]
        summary[arm]={'n':len(ar),'success':sum(r['success'] for r in ar),
                      'mean_steps':mean(r['steps'] for r in ar),
                      'qwen_action_changes':sum(r.get('qwen_changed_gate_actions',0) for r in ar)}
    status.update({'completed':bool(rgb) and (not enable_qwen or any(r.get('qwen_calls',0)>0 for r in qwen)),
          'n_native_rgb_episodes':len(rgb),'n_qwen_episodes':len(qwen),
          'qwen_only_successes':sum(r['success'] for r in raw),
          'qwen_hybrid_successes':sum(r['success'] for r in hybrid),
          'qwen_only_calls':sum(r['qwen_calls'] for r in raw),
          'qwen_hybrid_calls':sum(r['qwen_calls'] for r in hybrid),
          'qwen_hybrid_overrides':sum(r['rule_based_action_overrides'] for r in hybrid),
          'qwen_gate_action_changes':sum(r.get('qwen_changed_gate_actions',0) for r in rgb),
          'policy_summaries':summary,
          'image_only_qwen_decisions':True,'external_images_evaluated_here':False})
    (out/'VISUAL036_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
    lines=['# Stage 036 visual mechanisms and RGB-only model control','',
       f'- Native RGB mechanism episodes: {len(rgb)}.',
       f'- Qwen-only episodes: {len(raw)}, successes: {status["qwen_only_successes"]}, action calls: {status["qwen_only_calls"]}.',
       f'- Qwen+collision-guard episodes: {len(hybrid)}, successes: {status["qwen_hybrid_successes"]}, non-Qwen overrides: {status["qwen_hybrid_overrides"]}.',
       f'- Qwen gate actions changing the native causal policy: {status["qwen_gate_action_changes"]}.',
       '- RGB mechanism planner still receives known public map and starting pose; renderer-trained decoder is supervised.',
       '- Only unmodified Qwen decisions count as Qwen-only; collision guard successes belong to a hybrid system.',
       '- If raw Qwen-only success is 0, this criterion fails regardless of hybrid performance.',
       '- This is not external-camera visual generalization.','']
    (out/'VISUAL036_REPORT.md').write_text('\n'.join(lines),encoding='utf8')
    return status

class _NoQwen:
    ready_id=None
    blocker='Qwen disabled'
    def __enter__(self):return self
    def __exit__(self,*args):pass
