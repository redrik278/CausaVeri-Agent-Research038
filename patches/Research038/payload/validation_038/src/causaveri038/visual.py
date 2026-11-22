"""One final stock Farama BabyAI RGB-only challenge, no environment oracle.

Tasks are published Farama tasks rather than developer gate-rule families.
Treat task success as RGB navigation, NOT mechanism generalization or real-camera.
"""
from pathlib import Path
from statistics import mean
from .evidence import store

OFFICIAL_TASKS=('BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0','BabyAI-GoToDoor-v0')

def evaluate(out,root,qwen=True,auto_start=True,seeds=2,steps=110,timeout=180):
    from causaveri037.visual import qwen_episode,write_mixed_csv
    from causaveri_pathb.server import QwenSession
    from causaveri_nav007.vision import LocalVisionClient
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if min(seeds,steps,timeout)<1:raise ValueError('positive visual budgets required')
    store(out/'VISUAL038_PROTOCOL.json',{'official_farama_babyai_tasks':OFFICIAL_TASKS,
        'qwen_raw_and_guard_are_separate':True,'known_map_policy_input':False,
        'official_tasks_external_authored':True,'external_camera_images':False,
        'seed_prefix':383000000,'per_task_seeds':seeds,'max_steps':steps,
        'same_seed_two_controllers':True,'qwen_only_action_authority':True})
    if not qwen:
        status={'completed':True,'state':'NOT_EVALUATED_QWEN_DISABLED','qwen_only_successes':0,
            'official_task_results':None,'independent_mechanism_claim':False}
        store(out/'VISUAL038_STATUS.json',status);return status
    rows=[];failure=[];server_status=None
    with QwenSession(root,out/'server','http://127.0.0.1:18888/v1/chat/completions',auto_start=auto_start,keep=False) as session:
        if not session.ready_id:
            status={'completed':True,'state':'MODEL_UNAVAILABLE','blocker':str(session.blocker),
                'qwen_only_successes':0,'independent_mechanism_claim':False}
            store(out/'VISUAL038_STATUS.json',status)
            return status
        client=LocalVisionClient(url='http://127.0.0.1:18888/v1/chat/completions',timeout=timeout)
        for task_index,env in enumerate(OFFICIAL_TASKS):
            for i in range(seeds):
                seed=383000000+task_index*10000+i*337
                stem=f'{task_index}_{seed}'
                for guard in (False,True):
                    variant='qwen_guard' if guard else 'qwen_raw'
                    try:
                        row=qwen_episode(env,seed,client,out/'traces'/f'{stem}_{variant}',steps,guard)
                        row['official_farama_task']=True
                        rows.append(row)
                    except Exception as exc:
                        failure.append({'task':env,'seed':seed,'controller':variant,
                                        'error':f'{type(exc).__name__}: {exc}'[:220]})
            print(f'[038/VISUAL] stock task {task_index+1}/{len(OFFICIAL_TASKS)} evaluated',flush=True)
    if rows:write_mixed_csv(out/'VISUAL038_EPISODES.csv',rows)
    by={}
    for arm in sorted(set(r['controller'] for r in rows)):
        v=[r for r in rows if r['controller']==arm]
        by[arm]={'episodes':len(v),'successes':sum(int(r['success']) for r in v),
                 'success_rate':mean(int(r['success']) for r in v),
                 'mean_actions':mean(int(r['steps']) for r in v)}
    status={'completed':True,'state':'EVALUATED' if rows and not failure else 'PARTIAL_WITH_ERRORS',
        'model_connected':True,'qwen_only_successes':by.get('qwen_rgb_only',{}).get('successes',0),
        'qwen_only_episodes':by.get('qwen_rgb_only',{}).get('episodes',0),
        'qwen_only_action_calls':sum(r.get('qwen_action_calls',0) for r in rows if r['controller']=='qwen_rgb_only'),
        'policy_summary':by,'task_failures':failure,
        'rgb_only_qwen_no_pose_or_symbolic_state':True,
        'real_world_camera_claim':False,'independent_mechanism_claim':False}
    store(out/'VISUAL038_STATUS.json',status)
    return status
