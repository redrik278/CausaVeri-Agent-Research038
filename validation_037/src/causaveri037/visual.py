"""Actual RGB-only Qwen controller and separate Qwen-semantic template hybrid.

No symbolic observation or pose is given to a decision policy. Renderer-specific
RGB template is trained on disjoint simulator RGB+symbolic pairs. All template
successes are clearly separate from Qwen-only success. This is NOT validation
on external camera images.
"""
from __future__ import annotations
import hashlib,json,csv
from pathlib import Path
from statistics import mean


def write_mixed_csv(path,rows):
    """Mixed controller rows have different evidence columns; preserve all."""
    if not rows:raise ValueError('empty visual evaluation')
    columns=list(dict.fromkeys(k for row in rows for k in row))
    with Path(path).open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=columns,extrasaction='raise')
        writer.writeheader()
        writer.writerows(rows)

def fingerprint(rgb):
    return hashlib.sha256(rgb.tobytes() if hasattr(rgb,'tobytes') else rgb).hexdigest()[:24]

def decide_step(reply,stagnant,guard=False,front_blocked=False,turn_count=0):
    """Invalid actions are no-op, never substituted with simulator truth."""
    n=reply.get('action') if isinstance(reply,dict) and reply.get('valid') else None
    invalid=type(n) is not int or n not in range(7)
    action=6 if invalid else n
    override=False
    if guard and action==2 and (stagnant>=2 or front_blocked):
        action=0 if turn_count%2==0 else 1
        override=True
    return {'action':action,'proposed':None if invalid else n,'invalid':invalid,
            'override':override,'attribution':'hybrid' if override else 'qwen_action'}

def grounded_gate(action,reply):
    """Qwen visual classification may veto an unsafe forward, not claim oracle accuracy."""
    if not isinstance(reply,dict) or not reply.get('valid'):return int(action),False
    label=str(reply.get('front_type','')).strip().lower()
    if int(action)==2 and label in ('wall','lava','blocked_wall'):
        return 0,True
    if int(action)==2 and label in ('closed_door','locked_door'):
        return 5,True
    return int(action),False

def qwen_episode(envname,seed,client,out,steps=110,guard=False):
    from causaveri_nav007.runner import make_env
    from causaveri_nav006.integration import render_public_rgb
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    env=make_env(envname)
    history=[];traj=[];stagnant=0;turns=0;proposals=0;valid=0;overrides=0;changes=0
    success=0;executed=0;errors=0;error_samples=[]
    try:
        obs,_=env.reset(seed=int(seed));mission=str(obs.get('mission',''))
        for t in range(steps):
            rgb=render_public_rgb(env,obs)
            try:reply=client.decide_action(rgb,mission,history[-12:])
            except Exception as exc:
                reply={'valid':False};errors+=1
                if len(error_samples)<3:error_samples.append(f'{type(exc).__name__}: {exc}'[:250])
            proposals+=1
            decision=decide_step(reply,stagnant,guard,turn_count=turns)
            act=decision['action'];valid+=int(not decision['invalid'])
            overrides+=int(decision['override']);turns+=int(decision['override'])
            next_obs,reward,term,trunc,_=env.step(act)
            next_rgb=render_public_rgb(env,next_obs)
            changed=fingerprint(rgb)!=fingerprint(next_rgb)
            changes+=int(changed)
            stagnant=stagnant+1 if not changed and act==2 else 0
            history.append({'action':int(act),'model_proposed':decision['proposed'],
                            'feedback':'public RGB unchanged' if not changed else 'public RGB changed',
                            'blocked_forward_streak':stagnant,
                            'was_rule_override':decision['override']})
            history=history[-12:]
            if len(traj)<120:
                traj.append({'step':t,'proposed':decision['proposed'],'action':act,
                             'override':decision['override'],'rgb_changed':changed,
                             'stuck_forward_streak':stagnant})
            executed+=1;obs=next_obs
            if term or trunc:
                success=int(bool(term and reward>0));break
        row={'controller':'qwen_rgb_with_guard' if guard else 'qwen_rgb_only',
             'env':envname,'seed':int(seed),'success':success,'steps':executed,
             'qwen_action_calls':proposals,'valid_qwen_actions':valid,
             'invalid_qwen_actions':proposals-valid,'transport_errors':errors,
             'safety_overrides':overrides,'rgb_view_changes':changes,
             'model_action_required_for_every_step':True,
             'raw_qwen_only':not guard,'symbolic_or_pose_policy_input':False}
        (out/'TRACE037.json').write_text(json.dumps({'summary':row,'trajectory':traj,
             'sample_errors':error_samples},indent=2)+'\n')
        return row
    finally:env.close()

def semantic_template_episode(envname,seed,decoder,client,out,steps=110,semantic_limit=12):
    from causaveri_nav007.runner import make_env
    from causaveri_nav006.integration import render_public_rgb
    from causaveri_nav005.inventory import InventoryBeliefMap,InventoryPlanner
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    env=make_env(envname)
    belief=InventoryBeliefMap();planner=InventoryPlanner()
    calls=0;accepted=0;trace=[];n=0;success=0;errors=0
    try:
        obs,_=env.reset(seed=int(seed));mission=str(obs.get('mission',''))
        for t in range(steps):
            rgb=render_public_rgb(env,obs)
            dec=decoder.decode(rgb)
            belief.observe(dec.image,belief.direction)
            candidate,reason=planner.act(belief,mission)
            if str(reason).startswith('deadlock') or reason=='goal_stance_without_environment_success':break
            action=int(candidate);used=False
            # Check for real Qwen semantic intervention on a controlled fraction
            # of forward actions. The Qwen output cannot access native truth.
            if client is not None and action==2 and calls<semantic_limit and t%5==0:
                try:
                    response=client.classify_front(rgb,mission,'full')
                    action,used=grounded_gate(action,response)
                except Exception:errors+=1
                calls+=1;accepted+=int(used)
            obs,reward,term,trunc,_=env.step(action)
            belief.on_action(action);n+=1
            if len(trace)<50:trace.append({'step':t,'template_action':candidate,'actual_action':action,
                                           'qwen_changed_action':used})
            if term or trunc:
                success=int(bool(term and reward>0));break
        row={'controller':'qwen_semantic_rgb_template' if client else 'renderer_rgb_template_only',
             'env':envname,'seed':int(seed),'success':success,'steps':n,
             'qwen_semantic_calls':calls,'qwen_changed_actions':accepted,
             'qwen_errors':errors,'test_time_symbolic_input':False,
             'template_uses_training_symbolic_labels':True,'raw_qwen_only':False}
        (out/'TRACE037.json').write_text(json.dumps({'summary':row,'sample_trace':trace},indent=2)+'\n')
        return row
    finally:env.close()

def run(out,root,qwen=True,auto_start=True,train_episodes=9,seeds=2,steps=110,timeout=180):
    from causaveri_nav007b.runner import fit_decoder
    from causaveri_nav007.vision import LocalVisionClient
    from causaveri_pathb.server import QwenSession
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if min(train_episodes,seeds,steps,timeout)<1:raise ValueError('invalid visual budget')
    envs=('BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0')
    decoder=fit_decoder(list(envs),93710000,train_episodes,steps=65)
    rows=[];available=False;blocker=None
    with QwenSession(root,out/'qwen_server','http://127.0.0.1:18888/v1/chat/completions',
                    auto_start=(qwen and auto_start),keep=False) if qwen else _NoServer() as session:
        available=bool(getattr(session,'ready_id',None));blocker=getattr(session,'blocker',None)
        client=None
        if available:
            try:client=LocalVisionClient(url='http://127.0.0.1:18888/v1/chat/completions',timeout=timeout)
            except Exception as exc:blocker=f'{type(exc).__name__}: {exc}'
        for envix,envname in enumerate(envs):
            for i in range(seeds):
                seed=373000000+envix*10000+i*337
                stem=f'{envix}_{seed}'
                # Equal simulator seeds, task, and step cap across four arms.
                rows.append(semantic_template_episode(envname,seed,decoder,None,
                     out/'traces'/f'{stem}_template',steps))
                if client is None:continue
                rows.append(qwen_episode(envname,seed,client,out/'traces'/f'{stem}_qwen_raw',steps,False))
                rows.append(qwen_episode(envname,seed,client,out/'traces'/f'{stem}_qwen_guard',steps,True))
                rows.append(semantic_template_episode(envname,seed,decoder,client,
                     out/'traces'/f'{stem}_semantic_hybrid',steps))
    write_mixed_csv(out/'VISUAL037_EPISODES.csv',rows)
    by={}
    for arm in sorted(set(x['controller'] for x in rows)):
        v=[x for x in rows if x['controller']==arm]
        by[arm]={'episodes':len(v),'successes':sum(int(x['success']) for x in v),
                'success_rate':mean(int(x['success']) for x in v),
                'mean_steps':mean(x['steps'] for x in v)}
    status={'completed':bool(rows) and (not qwen or any(x['controller']=='qwen_rgb_only' for x in rows)),
            'qwen_requested':qwen,'real_qwen_connected':client is not None,
            'qwen_runtime_error':blocker,'policy_summary':by,
            'qwen_only_successes':by.get('qwen_rgb_only',{}).get('successes',0),
            'qwen_only_action_calls':sum(x.get('qwen_action_calls',0) for x in rows),
            'qwen_semantic_action_changes':sum(x.get('qwen_changed_actions',0) for x in rows),
            'qwen_guard_overrides':sum(x.get('safety_overrides',0) for x in rows),
            'template_supervised_on_renderer_labels':True,
            'external_camera_generalization_tested':False,
            'qwen_alone_not_credited_for_hybrid_successes':True}
    if qwen and not status['completed']:status['blocker']='Qwen requested but no valid Qwen-only episodes executed'
    (out/'VISUAL037_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
    lines=['# Research 037 — Visual control and honest Qwen attribution','',
           '- Same native task seeds, RGB-only decision inputs and action cap across arms.',
           '- Qwen raw and Qwen+collision-memory guard are separate (rule overrides not credited to Qwen).',
           '- Renderer-trained template baseline and Qwen-semantic-gated template are different systems.',
           '- No simulator truth, pose or symbolic observations passed to policy at test time.',
           '- Qwen model output cannot substitute for external image ground truth.',
           '', '| Policy | Episodes | Successes | Mean actions |','|---|---:|---:|---:|']
    for arm,x in by.items():lines.append(f'| {arm} | {x["episodes"]} | {x["successes"]} | {x["mean_steps"]:.2f} |')
    lines+=['',f'- Qwen semantic action changes: {status["qwen_semantic_action_changes"]}.',
             f'- Rule-based action overrides: {status["qwen_guard_overrides"]}.',
             '- Neither hybrid success nor template success establishes Qwen-only autonomy.',
             '- Known MiniGrid renderer and limited tasks are not external-camera visual generalization.']
    (out/'VISUAL037_REPORT.md').write_text('\n'.join(lines)+'\n')
    return status

class _NoServer:
    ready_id=None;blocker='Qwen disabled by user'
    def __enter__(self):return self
    def __exit__(self,*a):pass
