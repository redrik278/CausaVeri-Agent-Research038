"""External MiniGrid/BabyAI integration: honest DIAGNOSTIC baselines only.

MiniGrid has different state/action semantics than original CausaVeri synthetic
KeyDoor. These policies are NOT the full transferred CausaVeri causal planner.
"""
from __future__ import annotations
import base64, csv, io, json, re, time
from pathlib import Path
import numpy as np
import requests
from PIL import Image
from .core import atomic_json, write_csv, bootstrap_diff

DEFAULT_ENVS=('BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0','BabyAI-UnlockPickup-v0')

class LocalVLMAction:
    def __init__(self,url='http://127.0.0.1:18888/v1/chat/completions',timeout=130):
        self.url=url;self.timeout=timeout;self.count=0
        base=url.rsplit('/chat/completions',1)[0]
        response=requests.get(base+'/models',timeout=15)
        response.raise_for_status()
        self.model_id=response.json()['data'][0]['id']
    def act(self, image, mission, direction, previous_action=None, stuck=False):
        buf=io.BytesIO();Image.fromarray(image.astype('uint8')).save(buf,'PNG')
        uri='data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode('ascii')
        instruction=(
            'You control a partially observed MiniGrid/BabyAI agent. Image shows ONLY its local view; '
            'the agent faces forward/up in the image. Goal: '+str(mission)+'. '
            'Legal actions: 0=turn left, 1=turn right, 2=move forward, '
            '3=pickup object ahead, 4=drop, 5=toggle/open/unlock object ahead, 6=done. '
            'No access to the global map. Choose ONE next action. '
            + ('The previous action did not change the observation; reconsider your action. ' if stuck else '')
            + 'Return ONLY JSON {"action": <integer 0 through 6>}. '
            + 'Previous action: '+str(previous_action)+'; direction index: '+str(direction)+'.')
        payload={'model':self.model_id,'messages':[{'role':'user','content':[
            {'type':'text','text':instruction}, {'type':'image_url','image_url':{'url':uri}}]}],
            'temperature':0,'max_tokens':80}
        t=time.monotonic()
        response=requests.post(self.url,json=payload,timeout=self.timeout)
        response.raise_for_status()
        self.count+=1
        raw=response.json()['choices'][0]['message']['content']
        if isinstance(raw,list): raw=' '.join(str(p.get('text','')) for p in raw if isinstance(p,dict))
        match=re.search(r'"action"\s*:\s*(-?\d+)',str(raw),flags=re.I)
        if not match:
            # Parse failure measured explicitly; local safe rotation is a FALLBACK,
            # never counted as an LLM-issued valid action.
            return 0,False,time.monotonic()-t,str(raw)[:150]
        val=int(match.group(1))
        return (val if 0<=val<=6 else 0),bool(0<=val<=6),time.monotonic()-t,str(raw)[:150]


def run_episode(env_id,seed,policy,vlm=None,max_steps=40,log_path=None):
    import gymnasium as gym
    import minigrid  # registers BabyAI IDs
    from minigrid.wrappers import RGBImgPartialObsWrapper
    env=gym.make(env_id)
    env=RGBImgPartialObsWrapper(env)
    rng=np.random.default_rng(int(seed)+4321)
    obs,_=env.reset(seed=int(seed))
    successes=[];trace=[];success=False;total=0;prev_hash=None;prev_action=None
    invalid=0;calls=0;started=time.monotonic();state_repeats=0
    try:
        for t in range(max_steps):
            image=obs['image']
            visual_hash=hash(image.tobytes())
            stuck=prev_hash is not None and prev_hash==visual_hash and prev_action is not None
            if stuck:state_repeats+=1
            if policy=='random':
                action=int(rng.integers(0,7));parse_valid=None;response='';latency=0
            elif policy in ('vlm_direct','vlm_heuristic_verifier'):
                if vlm is None:raise RuntimeError('Live VLM server required for this policy')
                action,parse_valid,latency,response=vlm.act(image,obs.get('mission',''),obs.get('direction',0),prev_action,stuck and policy=='vlm_heuristic_verifier')
                invalid+=int(not parse_valid); calls+=1
                if policy=='vlm_heuristic_verifier' and stuck and action==prev_action:
                    action=0 if (t%2==0) else 1
            else:raise ValueError('Invalid external policy')
            obs,r,terminated,truncated,_=env.step(action)
            total+=float(r);success=bool(terminated and r>0)
            trace.append({'step':t,'action':action,'reward':float(r),'stuck':bool(stuck),
                          'model_action_valid':parse_valid,'model_response_excerpt':response,
                          'model_latency_seconds':round(latency,3)})
            prev_hash=visual_hash;prev_action=action
            if terminated or truncated:break
        record={'env_id':env_id,'seed':int(seed),'policy':policy,'success':int(success),
                'steps':len(trace),'total_reward':float(total),'vlm_calls':calls,
                'invalid_model_actions':invalid,'repeated_observations':state_repeats,
                'runtime_seconds':round(time.monotonic()-started,3),
                'perception':'genuine_RGBImgPartialObsWrapper local view; LLM gets no global map',
                'causal_planner_transferred':False}
        if log_path: atomic_json(log_path,{'summary':record,'trajectory':trace})
        return record
    finally:env.close()


def run_external(out,env_ids=DEFAULT_ENVS,seeds=2,max_steps=35,server_url='http://127.0.0.1:18888/v1/chat/completions'):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    live=LocalVLMAction(url=server_url)
    rows=[]
    for env_id in env_ids:
        for seed in range(51000,51000+seeds):
            for policy in ('random','vlm_direct','vlm_heuristic_verifier'):
                name=f'{env_id}__{seed}__{policy}'.replace('/','_')
                record=run_episode(env_id,seed,policy,vlm=live,max_steps=max_steps,log_path=out/'traces'/f'{name}.json')
                rows.append(record)
                print(f'[EXTERNAL] {env_id} seed={seed} {policy}: success={record["success"]} steps={record["steps"]} VLM calls={record["vlm_calls"]}',flush=True)
    write_csv(out/'minigrid_episodes.csv',rows)
    summary={'environment_ids':list(env_ids),'seeds':seeds,'step_limit':max_steps,
             'n_live_model_calls':live.count,
             'note':'External benchmark adapter with VLM and simple heuristic verification. The original trained CausaVeri causal ensemble does NOT transfer across these state/action spaces.',
             'policies':{}}
    for policy in ('random','vlm_direct','vlm_heuristic_verifier'):
        subset=[r for r in rows if r['policy']==policy]
        summary['policies'][policy]={'n':len(subset),'successes':sum(r['success'] for r in subset),
                                    'success_rate':float(np.mean([r['success'] for r in subset])),
                                    'mean_steps':float(np.mean([r['steps'] for r in subset])),
                                    'mean_runtime_seconds':float(np.mean([r['runtime_seconds'] for r in subset]))}
    atomic_json(out/'minigrid_summary.json',summary)
    return summary
