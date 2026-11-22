"""RGB integration on new mechanism families; separate raw-Qwen assessment.

The RGB decoder is supervised on disjoint simulator training seeds; it does
not establish general-purpose visual reasoning or fully image-only mapping.
Native scenario gives fixed public map/pose and uses RGB for gate outcomes.
Qwen-only episodes are scored separately. Qwen-gated action acceptance and
behavioral *changes* are recorded; a call is not a successful action.
"""
from __future__ import annotations
import json
from pathlib import Path
from statistics import mean
from collections import defaultdict
from .mechanisms import MECHANISMS
from .experiment import episode_with_overlay,training_ensemble
from causaveri034.eval import dump_csv


def rgb_settings(repeats,seeds):
    """Cover every novel mechanism independently of per-family seed count."""
    for rep in range(repeats):
        for idx,family in enumerate(MECHANISMS):
            for i in range(seeds):
                yield rep,family,i,374000000+rep*500000+idx*20000+i*223


def run(out,root,training,repeats=5,seeds=2,budget=110,vision_train=9,
        qwen_enabled=True,qwen_calls=3,qwen_steps=110,qwen_seeds=2,
        timeout=180,auto_start_qwen=True):
    from causaveri_finalval import world
    from causaveri_nav007b.runner import fit_decoder
    from causaveri_nav007.vision import LocalVisionClient
    from causaveri_pathb.server import QwenSession
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    status={'completed':False,'qwen_enabled':qwen_enabled,'new_family_rgb_evaluated':False,
            'rgb_policy_uses_known_map_and_start_pose':True,
            'rgb_decoder_renderer_supervised':True,
            'external_visual_generalization':False,
            'raw_qwen_task_success':False,'qwen_action_changes':0,
            'qwen_only_episode_successes':0,'qwen_only_action_calls':0,
            'qwen_accepted_actions':0,'qwen_available':False,
            'qwen_runtime_blocker':None}
    (out/'VISION035_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
    envs=('BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0')
    print('[035/VISION] Fitting renderer-specific RGB decoder on NEW disjoint training seeds...',flush=True)
    decoder=fit_decoder(list(envs),73435000,vision_train,steps=65)
    rows=[];raw=[];traces={};client=None
    # Train policy models from the SAME immutable prior public intervention log.
    pretrained={rep:training_ensemble(training,rep)[0] for rep in range(repeats)}
    with QwenSession(root,out/'qwen_server','http://127.0.0.1:18888/v1/chat/completions',
            auto_start=(qwen_enabled and auto_start_qwen),keep=False) if qwen_enabled else _NoQwen() as server:
        status['qwen_available']=bool(getattr(server,'ready_id',None))
        status['qwen_runtime_blocker']=getattr(server,'blocker',None)
        if status['qwen_available']:
            try:client=LocalVisionClient(url='http://127.0.0.1:18888/v1/chat/completions',timeout=timeout)
            except Exception as exc:status['qwen_runtime_blocker']=f'{type(exc).__name__}: {exc}'
        prev_rep=None
        for rep,family,i,seed in rgb_settings(repeats,seeds):
            if prev_rep is not None and rep!=prev_rep:
                print(f'[035/VISION] RGB feedback repeat {prev_rep+1}/{repeats}',flush=True)
            prev_rep=rep
            geom=world.layout(seed,heldout=True)
            profile=world.profile(seed,'paint_original')
            arms=['rgb_guarded','rgb_generic20']
            if client is not None and i==0:arms+=['rgb_qwen_guarded']
            for arm in arms:
                model=pretrained[rep]['guarded' if arm!='rgb_generic20' else 'generic20']
                x=episode_with_overlay(seed,geom,profile,budget,model,arm,family,
                       decoder=decoder,client=client,qwen_calls=qwen_calls)
                trace=x.pop('trace')
                x.update({'repeat':rep,'family':family,'seed':seed,'variant':'original'})
                rows.append(x)
                if rep==0 and i==0:traces[arm+'/'+family]=trace
        if prev_rep is not None:
            print(f'[035/VISION] RGB feedback repeat {prev_rep+1}/{repeats}',flush=True)
        if client is not None:
            from causaveri_nav007.runner import run_rgb_only
            from causaveri_nav006.integration import render_public_rgb
            from causaveri_upgrade024.vision import appearance
            for envname in envs:
                for i in range(qwen_seeds):
                    seed=379000000+i*331+(0 if envname==envs[0] else 10000)
                    def render(env,obs):return appearance(render_public_rgb(env,obs),'original')
                    try:
                        res=run_rgb_only(envname,seed,client,out/'raw_qwen_traces'/f'{envname}_{seed}',
                            step_cap=qwen_steps,max_calls=qwen_steps,rgb_fn=render)
                        row={'environment':envname,'seed':seed,'success':int(res['success']),
                             'steps':int(res['steps']),'vlm_calls':int(res.get('vlm_calls',0)),'error':''}
                    except Exception as exc:
                        row={'environment':envname,'seed':seed,'success':0,'steps':0,'vlm_calls':0,
                             'error':f'{type(exc).__name__}: {exc}'}
                    raw.append(row)
    dump_csv(out/'NOVEL_RGB035_EPISODES.csv',rows)
    dump_csv(out/'RAW_QWEN035_EPISODES.csv',raw)
    (out/'NOVEL_RGB035_TRACES.json').write_text(json.dumps(traces,indent=2)+'\n')
    status['completed']=bool(rows)
    status['new_family_rgb_evaluated']=bool(rows)
    status['n_rgb_episodes']=len(rows)
    status['qwen_only_episode_successes']=sum(int(r['success']) for r in raw)
    status['qwen_only_action_calls']=sum(int(r['vlm_calls']) for r in raw)
    status['qwen_only_episodes']=len(raw)
    status['qwen_action_changes']=sum(int(r.get('qwen_changed_gate_actions',0)) for r in rows)
    status['qwen_accepted_actions']=sum(int(r.get('qwen_accepted_gate_actions',0)) for r in rows)
    status['qwen_only_evaluated']=status['qwen_only_action_calls']>0
    status['raw_qwen_task_success']=status['qwen_only_episode_successes']>0
    summaries={}
    for arm in sorted({x['policy'] for x in rows}):
        a=[x for x in rows if x['policy']==arm]
        summaries[arm]={'episodes':len(a),'success_rate':mean(x['success'] for x in a),
                 'mean_steps':mean(x['steps'] for x in a),
                 'wrong_rgb_outcomes':sum(x['visual_wrong_feedback'] for x in a),
                 'missing_rgb_outcomes':sum(x['visual_missing_feedback'] for x in a)}
    status['policy_summaries']=summaries
    (out/'VISION035_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
    lines=['# Research 035 — RGB visual mechanism feedback and raw Qwen autonomy','',
            f'- RGB native custom-task policy episodes: **{len(rows)}**.',
            f'- Real Qwen-only episodes: **{len(raw)}**; successes: **{status["qwen_only_episode_successes"]}**.',
            f'- Real raw Qwen action calls: **{status["qwen_only_action_calls"]}**.',
            f'- Gate actions accepted from Qwen: **{status["qwen_accepted_actions"]}**; changed: **{status["qwen_action_changes"]}**.',
            f'- Qwen server blocker: `{status["qwen_runtime_blocker"]}`.',
            '- **Visual input does not provide image-only map localization:** map/start pose are still publicly provided.',
            '- Template decoder used training-seed simulator labels, not general image semantics.',
            '- Qwen-only success is not inferred from the renderer-decoder or hybrid successes.',
            '', '| Controller | Episodes | Success | Mean actions |','|---|---:|---:|---:|']
    for arm,v in summaries.items():
        lines.append(f'| {arm} | {v["episodes"]} | {v["success_rate"]:.1%} | {v["mean_steps"]:.2f} |')
    (out/'VISION035_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    return status

class _NoQwen:
    ready_id=None;blocker='Qwen disabled by explicit user option'
    def __enter__(self):return self
    def __exit__(self,*args):pass
