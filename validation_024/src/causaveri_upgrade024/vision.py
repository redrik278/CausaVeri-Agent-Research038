"""Real local Qwen3-VL evaluation on held-out public RGB observations.

Image-only policy: MiniGrid symbolic observation is NEVER passed to client;
symbolic ground truth used for offline scoring/seeded frame selection only.
Renderer variants are predefined, not optimized on held-out cases.
"""
from __future__ import annotations
import csv,json,traceback
from pathlib import Path
import numpy as np

def appearance(rgb,variant):
    arr=np.asarray(rgb,dtype=np.uint8)
    if variant=='original':return arr.copy()
    if variant=='lighting_shift':
        # Deterministic shift, fixed without inspecting ground truth labels.
        new=np.clip(arr.astype(np.float32)*0.77+26,0,255)
        return new.astype(np.uint8)
    if variant=='palette_shift':
        # External render condition, not a semantic change to grid cell identity.
        f=arr.astype(np.float32)
        out=np.stack([f[...,0]*.7+f[...,1]*.15,f[...,1]*.72+f[...,2]*.12,f[...,2]*.75+f[...,0]*.13],axis=-1)
        return np.clip(out,0,255).astype(np.uint8)
    raise ValueError('Unknown renderer variant: '+str(variant))

def savecsv(path,rows):
    if not rows:return
    with open(path,'w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)

def aggregate(rows,group):
    groups={}
    for r in rows:groups.setdefault(r[group],[]).append(r)
    return {k:{'n':len(v),'accuracy':round(sum(x['match'] for x in v)/len(v),4),
               'valid':sum(x['valid'] for x in v)} for k,v in groups.items()}

def run(out,url,seeds=2,grounding_images=12,action_steps=15,timeout=180,action_episodes=2):
    """No fallback to fake inference. Network/server errors are logged as failures."""
    from causaveri_nav007.vision import LocalVisionClient
    from causaveri_nav007.runner import collect_audit_samples,run_rgb_only,ENVS
    from causaveri_nav006.integration import render_public_rgb
    from causaveri_nav007.vision import parse_front
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    status={'completed':False,'vlm_backend':'real_local_llama_cpp_qwen3vl',
            'model_id':None,'rgb_only_policy':True,'symbolic_observations_sent_to_model':False,
            'heldout_seed_disjoint':True,'calibration_model_trained':False,
            'n_grounding_calls':0,'n_action_calls':0,'available':False,
            'renderer_variants':['original','lighting_shift','palette_shift']}
    (out/'VISION024_STATUS.json').write_text(json.dumps(status,indent=2),encoding='utf8')
    try:
        client=LocalVisionClient(url=url,timeout=timeout)
    except Exception as exc:
        status['blocked_reason']=f'Qwen/llama.cpp endpoint unavailable: {type(exc).__name__}: {exc}'
        (out/'VISION024_STATUS.json').write_text(json.dumps(status,indent=2),encoding='utf8')
        (out/'VISION024_REPORT.md').write_text('# Vision 024\n\nBLOCKED: '+status['blocked_reason']+'\n',encoding='utf8')
        return status
    status['available']=True;status['model_id']=client.model
    # Use the official, previously installed public-observation renderer.
    examples,_=collect_audit_samples(ENVS[:2],max(1,int(seeds)),91900000,55,int(grounding_images),out,
                                      rgb_fn=render_public_rgb)
    rows=[]
    for variant in status['renderer_variants']:
        for i,s in enumerate(examples):
            sample=appearance(s['rgb'],variant)
            for view in ('full','crop'):
                reply=client.classify_front(sample,s['mission'],view)
                row={'case':i,'variant':variant,'view':view,'environment':s['environment'],
                     'seed':s['seed'],'step':s['step'],'truth':s['reference'],
                     'prediction':reply.get('front_type','unknown'),'valid':int(reply.get('valid',False)),
                     'match':int(reply.get('valid',False) and reply.get('front_type')==s['reference']),
                     'latency_seconds':reply.get('latency_seconds'),'transport_error':reply.get('transport_error'),
                     'raw_response':str(reply.get('raw'))[:1000]}
                rows.append(row);status['n_grounding_calls']+=1
    savecsv(out/'GROUNDING024.csv',rows)
    policy=[]
    for variant in ('original','lighting_shift'):
        for i in range(int(action_episodes)):
            seed=92900000+i;envname=ENVS[i%len(ENVS)]
            # Action policy sees only RGB-rendered public observation, mission, own history.
            def rgb_fn(env,obs,v=variant):return appearance(render_public_rgb(env,obs),v)
            directory=out/'policy_traces'/f'{variant}_{i:03d}'
            try:
                result=run_rgb_only(envname,seed,client,directory,step_cap=int(action_steps),
                                    max_calls=int(action_steps),rgb_fn=rgb_fn)
                status['n_action_calls']+=int(result.get('vlm_calls',0))
                policy.append({'variant':variant,'seed':seed,'env':envname,
                    'success':int(result.get('success',0)),
                    'result':json.dumps(result,default=str)[:3000]})
            except Exception as exc:
                policy.append({'variant':variant,'seed':seed,'env':envname,'success':0,
                               'error':f'{type(exc).__name__}: {exc}'})
    savecsv(out/'RGB_POLICY024.csv',policy)
    status.update({'completed':True,'n_grounding_cases':len(examples),
                   'grounding_by_variant':{v:{mode:aggregate([r for r in rows if r['view']==mode],'variant').get(v)
                                                 for mode in ('full','crop')}
                                           for v in status['renderer_variants']},
                   'n_action_episodes':len(policy),'action_successes':sum(r['success'] for r in policy),
                   'action_errors':sum(bool(r.get('error')) for r in policy)})
    (out/'VISION024_STATUS.json').write_text(json.dumps(status,indent=2),encoding='utf8')
    (out/'VISION024_REPORT.md').write_text(
        '# Stage 024C — Real Qwen3-VL RGB-only held-out visual evaluation\n\n'
        f'- Model: `{client.model}` (local endpoint `{url}`)\n'
        f'- Grounding: {len(examples)} held-out cases × 3 fixed renderer variants × 2 visual crops\n'
        f'- Qwen action episodes: {len(policy)}, successes: {status["action_successes"]}\n'
        '- All model inputs: public RGB, mission text, and own action history only.\n'
        '- Symbolic scene labels are used for offline annotation and scoring only.\n'
        '- No training or fine-tuning of Qwen is performed in this track; observed low accuracy is retained.\n'
        '- Renderer perturbations are internal visual stress tests, not external dataset generalization.\n'
        '- See GROUNDING024.csv and RGB_POLICY024.csv for per-case failures.\n',encoding='utf8')
    return status
