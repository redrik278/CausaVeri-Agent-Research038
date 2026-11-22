"""Real RGB front-state feedback into the learned mechanism planner.

This runs a separate, paired RGB-grounded route-choice evaluation. It uses
public map/initial pose for navigation, so it is NOT end-to-end RGB-only pose
localization. Training labels of the RGB decoder are obtained on disjoint
TRAINING seeds. It is not an independently trained Qwen vision policy.
"""
from __future__ import annotations
import json
from pathlib import Path
from statistics import mean
from .eval import dump_csv
from .native import run_episode


def run_rgb_integration(out,training,repeats=5,seeds=2,budget=110,vision_train=9,
                        steps=70,qwen=False,qwen_calls=3,qwen_url='http://127.0.0.1:18888/v1/chat/completions',
                        qwen_timeout=180,auto_start_qwen=False,root=None,raw_qwen_steps=25):
    from causaveri_finalval import world
    from causaveri_nav007b.runner import fit_decoder
    from .eval import train_models
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    envs=('BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0')
    print('[034/RGB] Fitting supervised tile model on separate training seeds...',flush=True)
    decoder=fit_decoder(list(envs),76140000,vision_train,steps=steps)
    rows=[];traces={};client=None;session=None;qwen_error=None
    if qwen:
        from causaveri_nav007.vision import LocalVisionClient
        from causaveri_pathb.server import QwenSession
        session=QwenSession(root,out/'qwen_server',qwen_url,auto_start=auto_start_qwen,keep=False)
        session.__enter__()
        if session.ready_id:
            try:client=LocalVisionClient(url=qwen_url,timeout=qwen_timeout)
            except Exception as exc:qwen_error=f'Qwen client error: {type(exc).__name__}: {exc}'
        else:qwen_error=str(session.blocker)
    raw_qwen=[]
    try:
        families=('ood_cooldown','ood_switch')
        for rep in range(repeats):
            fitted,_=train_models(training,rep)
            for family in families:
                for i in range(seeds):
                    seed=98700000+rep*100000+families.index(family)*5000+i*173
                    geom=world.layout(seed,heldout=True);phys=world.profile(seed,family)
                    for variant in ('original','lighting_shift'):
                        arms=['rgb_guarded','rgb_generic20','rgb_frozen']
                        if client is not None and i==0:arms.append('rgb_qwen_guarded')
                        for arm in arms:
                            result=run_episode('minigrid',seed,geom,phys,budget,arm,fitted,
                                    decoder=decoder,variant=variant,client=client,
                                    qwen_calls_limit=qwen_calls)
                            trace=result.pop('trace')
                            result.update({'repeat':rep,'family':family,'seed':seed,'variant':variant})
                            rows.append(result)
                            if rep==0 and i==0:traces[family+'/'+variant+'/'+arm]=trace
            print(f'[034/RGB] Integrated RGB repeat {rep+1}/{repeats} completed',flush=True)
        # A distinct Qwen-only controller, no template fallback, on two NEW
        # held-out evaluation seeds. This is separate from the hybrid path.
        if client is not None:
            from causaveri_nav007.runner import run_rgb_only
            from causaveri_nav006.integration import render_public_rgb
            from causaveri_upgrade024.vision import appearance
            for j,name in enumerate(envs):
                def render_rgb(env,obs):
                    return appearance(render_public_rgb(env,obs),'original')
                try:
                    result=run_rgb_only(name,98980000+j,client,
                        out/'raw_qwen_traces'/name,step_cap=raw_qwen_steps,
                        max_calls=raw_qwen_steps,rgb_fn=render_rgb)
                    raw_qwen.append({'env':name,'seed':98980000+j,'success':int(result['success']),
                                     'steps':int(result['steps']),'vlm_calls':int(result.get('vlm_calls',0)),
                                     'error':''})
                except Exception as exc:
                    raw_qwen.append({'env':name,'seed':98980000+j,'success':0,'steps':0,
                                     'vlm_calls':0,'error':f'{type(exc).__name__}: {exc}'})
    finally:
        if session is not None:session.__exit__(None,None,None)
    dump_csv(out/'RGB_INTEGRATION034_EPISODES.csv',rows)
    dump_csv(out/'RAW_QWEN034_EPISODES.csv',raw_qwen)
    (out/'RGB_INTEGRATION034_TRACE.json').write_text(json.dumps(traces,indent=2)+'\n',encoding='utf8')
    totals={}
    for arm in ('rgb_guarded','rgb_generic20','rgb_frozen','rgb_qwen_guarded'):
        sub=[x for x in rows if x['policy']==arm]
        if sub:
            totals[arm]={'episodes':len(sub),'success_rate':mean(r['success'] for r in sub),
                         'mean_steps':mean(r['steps'] for r in sub),
                         'missing_rgb_outcomes':sum(r['visual_missing_feedback'] for r in sub),
                         'incorrect_rgb_outcomes':sum(r['visual_wrong_feedback'] for r in sub),
                         'qwen_calls':sum(r['qwen_calls'] for r in sub),
                         'qwen_accepted':sum(r['qwen_accepted_gate_actions'] for r in sub),
                         'qwen_changed_decisions':sum(r['qwen_changed_gate_actions'] for r in sub)}
    status={'completed':True,'qwen_requested':bool(qwen),
            'qwen_evaluated':bool(raw_qwen and sum(r['vlm_calls'] for r in raw_qwen)>0),
            'native_rgb_feedback_in_causal_model':bool(rows),
            'n_episodes':len(rows),'arms':totals,'qwen_client_available':client is not None,
            'qwen_blocker':qwen_error,'decoder_training_uses_symbolic_labels':True,
            'decoder_test_receives_only_rgb':True,'known_public_map_and_start_pose':True,
            'localization_derived_from_rgb':False,'external_visual_generalization':False,
            'raw_qwen_episodes':len(raw_qwen),
            'raw_qwen_successes':sum(r['success'] for r in raw_qwen),
            'raw_qwen_action_calls':sum(r['vlm_calls'] for r in raw_qwen),
            'qwen_only_autonomy_demonstrated':bool(raw_qwen and any(r['success'] for r in raw_qwen)),
            'scientific_claim':'RGB->gate-outcome->adaptive model->route choice, known map; template trained with simulator labels'}
    (out/'RGB_INTEGRATION034_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
    return status
