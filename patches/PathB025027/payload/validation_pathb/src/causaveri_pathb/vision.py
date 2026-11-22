"""Separate Qwen, renderer-template, and image-only controller evaluations.

Qwen scores remain Qwen scores. A deterministic sprite decoder is a *different*
learned visual model with supervised renderer-specific training and separate
train/eval seeds. Never label its successes as Qwen autonomy.
"""
from __future__ import annotations
import csv, json, traceback, time
from collections import defaultdict
from pathlib import Path
import numpy as np


def normalize_response(reply):
    if not isinstance(reply,dict):raise ValueError('invalid model output')
    if not reply.get('valid'):return {'valid':False,'action':None,'reason':'invalid'}
    action=reply.get('action')
    if type(action) is not int or not 0<=action<=6:
        raise ValueError('invalid single discrete action')
    return {'valid':True,'action':action,'reason':str(reply.get('reason',''))[:120]}


def csv_dump(path,rows):
    if not rows:return
    with Path(path).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def run_template_episode(envname,seed,model,out,steps,variant):
    """Policy decisions use only images, mission text, and its own history."""
    from causaveri_nav007.runner import make_env
    from causaveri_nav006.integration import render_public_rgb
    from causaveri_nav005.inventory import InventoryBeliefMap,InventoryPlanner
    from causaveri_upgrade024.vision import appearance
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    env=make_env(envname)
    belief=InventoryBeliefMap();planner=InventoryPlanner()
    success=0;steps_done=0;deadlock=False;low_confidence=0
    trace=[]
    try:
        obs,_=env.reset(seed=int(seed));mission=str(obs.get('mission',''))
        for t in range(steps):
            # obs['image'] and obs['direction'] are not accessed by any decision.
            rgb=appearance(render_public_rgb(env,obs),variant)
            dec=model.decode(rgb)
            low_confidence+=int(dec.uncertain_tiles>0)
            belief.observe(dec.image,belief.direction)
            action,why=planner.act(belief,mission)
            why=str(why)
            if why.startswith('deadlock') or why=='goal_stance_without_environment_success':
                deadlock=True;break
            obs,reward,terminated,truncated,_=env.step(int(action))
            belief.on_action(action);steps_done+=1
            if t<20:trace.append({'step':t,'action':int(action),'confidence_exact':dec.exact_fraction})
            if terminated or truncated:
                success=int(bool(terminated and reward>0));break
        result={'env':envname,'seed':int(seed),'variant':variant,'policy':'renderer_template_rgb',
                'success':success,'steps':steps_done,'deadlock':int(deadlock),
                'uncertain_frames':low_confidence,'vlm_calls':0,
                'test_time_symbolic_input':False,'test_time_pose_input':False,
                'trained_with_public_symbolic_tile_labels':True}
        (out/'trace.json').write_text(json.dumps({'summary':result,'sample_trace':trace},indent=2)+'\n',encoding='utf8')
        return result
    finally:env.close()



def guarded_fusion(template_action, template_uncertain, reply):
    """Accept a Qwen proposal only where an independently trained RGB decoder is uncertain.

    This is a **hybrid** policy and never evidence of Qwen-only autonomy. Invalid
    Qwen responses always fall back to the tile navigation policy.
    """
    q=normalize_response(reply)
    if not template_uncertain or not q['valid'] or q['action']==6:
        return int(template_action), False
    return q['action'], True


def run_hybrid_episode(envname,seed,model,client,out,steps,variant,qwen_budget=5):
    from causaveri_nav007.runner import make_env
    from causaveri_nav006.integration import render_public_rgb
    from causaveri_nav005.inventory import InventoryBeliefMap, InventoryPlanner
    from causaveri_upgrade024.vision import appearance
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    env=make_env(envname)
    belief=InventoryBeliefMap();planner=InventoryPlanner()
    history=[];qcalls=0;accepted=0;invalid=0;success=0;nsteps=0;error='';trace=[]
    try:
        obs,_=env.reset(seed=int(seed));mission=str(obs.get('mission',''))
        for t in range(steps):
            rgb=appearance(render_public_rgb(env,obs),variant)
            dec=model.decode(rgb)
            belief.observe(dec.image,belief.direction)
            proposed,reason=planner.act(belief,mission)
            if str(reason).startswith('deadlock') or reason=='goal_stance_without_environment_success':break
            action=int(proposed);used=False
            uncertain=bool(dec.uncertain_tiles>3 or (not dec.front_exact and dec.front_margin<.20))
            if client is not None and qcalls<qwen_budget and (uncertain or t%12==0):
                try:
                    reply=client.decide_action(rgb,mission,history)
                    qcalls+=1
                    if not reply.get('valid'):invalid+=1
                    action,used=guarded_fusion(action,uncertain,reply)
                    accepted+=int(used)
                except Exception as exc:
                    qcalls+=1;invalid+=1;error=f'{type(exc).__name__}: {exc}'
            obs,reward,terminated,truncated,_=env.step(action)
            belief.on_action(action);nsteps+=1
            history.append({'action':int(action),'front_changed':'unknown'})
            history=history[-10:]
            if t<20:trace.append({'step':t,'action':action,'template_uncertain':uncertain,
                                  'qwen_accepted':used})
            if terminated or truncated:
                success=int(bool(terminated and reward>0));break
        row={'env':envname,'seed':int(seed),'variant':variant,'policy':'qwen_gated_template_rgb',
             'success':success,'steps':nsteps,'qwen_calls':qcalls,
             'accepted_qwen_actions':accepted,'invalid_qwen_actions':invalid,'error':error,
             'test_time_symbolic_input':False,'qwen_only_policy':False,
             'trained_renderer_sprite_fallback':True}
        (out/'trace.json').write_text(json.dumps({'summary':row,'sample_trace':trace},indent=2)+'\n')
        return row
    finally:env.close()

def collect_grounding(model,client,envs,examples,variants,out):
    from causaveri_nav007.runner import collect_audit_samples
    from causaveri_upgrade024.vision import appearance
    from causaveri_nav006.integration import FRONT_CLASSES
    examples=max(3,int(examples))
    samples,count=collect_audit_samples(envs,3,81200000,70,examples,out/'rgb_grounding_sampler')
    records=[]
    for sample_idx,s in enumerate(samples):
        for variant in variants:
            image=appearance(s['rgb'],variant)
            decoded=model.decode(image)
            label=FRONT_CLASSES.get(int(decoded.image[3,5,0]),'unknown')
            for classifier in ('template','qwen_crop','qwen_full'):
                reply=None
                if classifier=='template':
                    predicted=label;valid=True;error=''
                elif client is not None:
                    try:
                        reply=client.classify_front(image,s['mission'],'crop' if classifier=='qwen_crop' else 'full')
                        predicted=reply.get('front_type','unknown');valid=bool(reply.get('valid'))
                        error=str(reply.get('transport_error') or reply.get('parse_error') or '')[:500]
                    except Exception as e:
                        predicted='unknown';valid=False;error=f'{type(e).__name__}: {e}'
                else:
                    predicted='unknown';valid=False;error='Qwen server unavailable'
                records.append({'case':sample_idx,'seed':int(s['seed']),'env':s['environment'],
                                'variant':variant,'classifier':classifier,'truth':s['reference'],
                                'prediction':predicted,'valid':int(valid),
                                'correct':int(valid and predicted==s['reference']),
                                'template_exact':int(decoded.front_exact),
                                'template_margin':round(decoded.front_margin,4),'error':error})
    csv_dump(out/'GROUNDING025.csv',records)
    return records


def experiment(out,server_url='http://127.0.0.1:18888/v1/chat/completions',
               train_episodes=9,test_seeds=3,steps=80,qwen_episodes=2,
               qwen_steps=25,grounding_examples=9,timeout=180):
    from causaveri_nav007b.runner import fit_decoder
    from causaveri_nav007.vision import LocalVisionClient
    from causaveri_nav007.runner import run_rgb_only
    from causaveri_nav006.integration import render_public_rgb
    from causaveri_upgrade024.vision import appearance
    envs=['BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0']
    variants=('original','lighting_shift','palette_shift')
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    status={'completed':False,'qwen_completed':False,'template_completed':False,
            'qwen_model':None,'qwen_server_error':None,'train_seed_start':76100000,
            'test_seed_start':92900000,'train_eval_disjoint':True,
            'original_qwen_weights_modified':False,
            'vision_mission_and_action_history_only':True,
            'privileged_truth_only_in_training_or_scoring':True,
            'qwen_multimodal_autonomy_demonstrated':False,
            'sprite_decoder_general_vision_demonstrated':False,
            'renderer_variants':variants}
    (out/'VISION025_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
    try:
        print('[PATHB/VISION] Training renderer-specific RGB tile model on disjoint seeds...',flush=True)
        model=fit_decoder(envs,status['train_seed_start'],train_episodes,steps=min(80,steps))
        status['template_details']=model.details()
        template_rows=[]
        for variant in variants:
            for name in envs:
                for i in range(test_seeds):
                    seed=status['test_seed_start']+i
                    result=run_template_episode(name,seed,model,out/'template_traces'/f'{variant}_{name}_{seed}',steps,variant)
                    template_rows.append(result)
        csv_dump(out/'TEMPLATE_POLICY025.csv',template_rows)
        status['template_completed']=True
        status['n_template_policy_episodes']=len(template_rows)
        status['template_successes']=sum(int(x['success']) for x in template_rows)
        client=None
        try:
            client=LocalVisionClient(url=server_url,timeout=timeout)
            status['qwen_model']=client.model
        except Exception as exc:
            status['qwen_server_error']=f'{type(exc).__name__}: {exc}'
        records=collect_grounding(model,client,envs,grounding_examples,variants,out)
        status['n_grounding_pairs']=len({r['case'] for r in records})
        status['n_qwen_grounding_calls']=sum(r['classifier'].startswith('qwen') for r in records) if client else 0
        status['n_qwen_valid_grounding_replies']=sum(int(r['valid']) for r in records if r['classifier'].startswith('qwen'))
        qwen_rows=[]
        if client is not None:
            for variant in ('original','lighting_shift'):
                for name in envs:
                    for i in range(qwen_episodes):
                        seed=status['test_seed_start']+i
                        def render(env,obs,v=variant):return appearance(render_public_rgb(env,obs),v)
                        try:
                            result=run_rgb_only(name,seed,client,
                                out/'qwen_traces'/f'{variant}_{name}_{seed}',
                                step_cap=qwen_steps,max_calls=qwen_steps,rgb_fn=render)
                            qwen_rows.append({'env':name,'seed':seed,'variant':variant,'policy':'qwen_raw_rgb',
                                              'success':int(result['success']),'steps':int(result['steps']),
                                              'invalid_actions':result.get('vlm_invalid',0),
                                              'vlm_calls':result.get('vlm_calls',0),
                                              'transport_errors':result.get('vlm_transport_errors',0)})
                        except Exception as exc:
                            qwen_rows.append({'env':name,'seed':seed,'variant':variant,'policy':'qwen_raw_rgb',
                                              'success':0,'steps':0,'invalid_actions':0,'vlm_calls':0,
                                              'transport_errors':f'{type(exc).__name__}: {exc}'})
            # Model discovery alone is not a completed Qwen evaluation: at least
            # one valid image grounding reply AND one action call must execute.
            status['qwen_completed']=bool(
                status['n_qwen_valid_grounding_replies']>0 and
                sum(int(r.get('vlm_calls',0)) for r in qwen_rows)>0)
        csv_dump(out/'QWEN_POLICY025.csv',qwen_rows)
        hybrid_rows=[]
        if client is not None:
            for variant in ('original','lighting_shift'):
                for name in envs:
                    for i in range(qwen_episodes):
                        seed=status['test_seed_start']+i
                        try:
                            hybrid_rows.append(run_hybrid_episode(name,seed,model,client,
                                out/'hybrid_traces'/f'{variant}_{name}_{seed}',steps,variant))
                        except Exception as exc:
                            hybrid_rows.append({'env':name,'seed':seed,'variant':variant,
                                'policy':'qwen_gated_template_rgb','success':0,'steps':0,
                                'qwen_calls':0,'accepted_qwen_actions':0,'invalid_qwen_actions':0,
                                'error':f'{type(exc).__name__}: {exc}'})
        csv_dump(out/'HYBRID_POLICY025.csv',hybrid_rows)
        status['n_hybrid_policy_episodes']=len(hybrid_rows)
        status['hybrid_policy_successes']=sum(int(r['success']) for r in hybrid_rows)
        status['hybrid_accepted_qwen_actions']=sum(int(r['accepted_qwen_actions']) for r in hybrid_rows)
        status['n_qwen_action_calls']=sum(int(r.get('vlm_calls',0)) for r in qwen_rows)
        status['n_qwen_policy_episodes']=len(qwen_rows)
        status['qwen_policy_successes']=sum(int(r['success']) for r in qwen_rows)
        status['qwen_multimodal_autonomy_demonstrated']=bool(qwen_rows and sum(int(r['success']) for r in qwen_rows)>0)
        groups=defaultdict(list)
        for r in records:groups[(r['variant'],r['classifier'])].append(r['correct'])
        aggregate=[{'variant':a,'classifier':b,'n':len(v),'accuracy':round(sum(v)/len(v),5)}
                   for (a,b),v in sorted(groups.items())]
        status['grounding_summary']=aggregate
        status['completed']=True
        (out/'VISION025_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
        lines=['# Stage 026 — RGB autonomy and Qwen3-VL assessment','',
               f'- Real Qwen model contacted: **{status["qwen_completed"]}**.',
               f'- Template RGB planner episodes: **{len(template_rows)}**; success: **{status["template_successes"]}**.',
               f'- Qwen RGB-only policy episodes: **{len(qwen_rows)}**; success: **{status["qwen_policy_successes"]}**.',
               f'- Guarded Qwen+RGB-template episodes: **{len(hybrid_rows)}**; success: **{status["hybrid_policy_successes"]}**, Qwen actions accepted: **{status["hybrid_accepted_qwen_actions"]}**.',
               f'- Qwen endpoint error: `{status.get("qwen_server_error")}`.',
               '', '| Variant | Classifier | Cases | Grounding accuracy |','|---|---|---:|---:|']
        for r in aggregate:lines.append(f'| {r["variant"]} | {r["classifier"]} | {r["n"]} | {r["accuracy"]:.1%} |')
        lines += ['','## Scientific boundaries','',
                  '- The RGB tile model uses supervised labels from disjoint *training* MiniGrid public symbolic observations.',
                  '- The Qwen-gated hybrid sometimes accepts VLM actions only on low-confidence template tiles; template successes are NOT Qwen-only successes.',
                  '- The tile model is specific to the known MiniGrid renderer and is NOT Qwen; its policy outcomes cannot be credited to Qwen.',
                  '- Template and Qwen arms receive only local RGB, mission and their own action histories at policy time.',
                  '- Qwen receives no private simulator state, ground-truth labels, or global route map.',
                  '- Grounding samples are class-balanced rather than a natural deployment distribution.',
                  '- Renderer lighting and palette shifts are synthetic. This is NOT external camera or cross-game generalization.',
                  '- Zero success or bad accuracy is a research result; no auto fallback success is substituted.',
                  '- No causal world-model benefits are established by this isolated perception experiment.','']
        (out/'VISION025_REPORT.md').write_text('\n'.join(lines),encoding='utf8')
        return status
    except Exception as e:
        status['blocked_reason']=f'{type(e).__name__}: {e}'
        (out/'VISION025_TRACEBACK.txt').write_text(traceback.format_exc(),encoding='utf8')
        (out/'VISION025_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
        (out/'VISION025_REPORT.md').write_text('# Stage 026 — Vision\n\nBLOCKED: '+status['blocked_reason']+'\n',encoding='utf8')
        return status
