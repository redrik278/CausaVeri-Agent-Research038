"""CausaVeri consolidated audit / original-upstream-PPO / real RGB-VLM pipeline."""
from __future__ import annotations
import argparse,datetime,hashlib,json,os,platform,sys,traceback
from pathlib import Path
from . import audit,neural,vision

def write(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,default=str)+'\n',encoding='utf8')

def main(args):
    root=Path(args.project_root);runid=args.run_id or 'upgrade024-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    out=root/'validation_024'/'runs'/runid;out.mkdir(parents=True,exist_ok=True)
    stat={'patch':'024','run_id':runid,'completed':False,'all_requested_tracks_completed':False,
          'mode':args.mode,'environment':{'python':sys.version,'platform':platform.platform()},
          'stages':{},'scientific_claim_gate':'NO_GENERAL_CAUSAL_SUPERIORITY',
          'manual_review_required':True}
    write(out/'UPGRADE024_STATUS.json',stat)
    stages=['audit','neural','vision'] if args.mode=='all' else [args.mode]
    for name in stages:
        print('[024/START]',name,flush=True)
        try:
            if name=='audit':res=audit.audit(root/'validation_024'/'evidence',out/'audit')
            elif name=='neural':res=neural.run(out/'neural',str(root/'.venv'/'Scripts'/'python.exe'),
                              root,allow_network=args.allow_network,frames=args.neural_frames,
                              eval_episodes=args.neural_eval_episodes,seeds=args.neural_seeds)
            elif name=='vision':res=vision.run(out/'vision',args.vlm_url,seeds=args.grounding_seeds,
                        grounding_images=args.grounding_examples,action_steps=args.vlm_action_steps,
                        timeout=args.vlm_timeout,action_episodes=args.vlm_episodes)
            else:raise ValueError(name)
            stat['stages'][name]={'completed':True if name=='audit' else bool(res.get('completed')),
                                  'result_file':name+'/'+('AUDIT024_STATUS.json' if name=='audit'
                                   else 'NEURAL024_STATUS.json' if name=='neural' else 'VISION024_STATUS.json'),
                                  'blocked_reason':res.get('blocked_reason')}
            print('[024/RESULT]',name,stat['stages'][name]['completed'],flush=True)
        except Exception as exc:
            stat['stages'][name]={'completed':False,'exception':f'{type(exc).__name__}: {exc}',
                                  'traceback':traceback.format_exc()[-5000:]}
            print('[024/ERROR]',name,stat['stages'][name]['exception'],flush=True)
        write(out/'UPGRADE024_STATUS.json',stat)
    stat['all_requested_tracks_completed']=all(v['completed'] for v in stat['stages'].values()) and len(stat['stages'])==len(stages)
    stat['completed']=stat['all_requested_tracks_completed']
    lines=['# CausaVeri-Agent — Stage 024 combined methodology / neural PPO / Qwen assessment','',
        '| Track | Completed | Interpretation |','|---|---|---|']
    descriptions={'audit':'Historical raw-data and confidence-interval reconciliation',
         'neural':'Unmodified upstream neural PPO on standard MiniGrid/BabyAI tasks, NOT matched modified benchmark',
         'vision':'Real local Qwen3-VL public RGB grounding and image-only action policy'}
    for s in stages:
        v=stat['stages'][s]
        lines.append(f'| {s} | {v["completed"]} | {descriptions[s]} |')
        if v.get('blocked_reason') or v.get('exception'):lines.append('  - '+str(v.get('blocked_reason') or v.get('exception')))
    lines+=['','**Science gate: NO GENERAL CAUSAL SUPERIORITY** until genuinely positive and reproducible held-out evidence exists.',
             'This package does not reproduce the BabyAI 1.1 paper protocol; original upstream PPO training is a *separate* neural algorithm evaluation.',
             'A passed software test, successful model download, or completed VLM query is not proof of visual generalization.',
             'Published-standard PPO results cannot be directly ranked against modified CausaVeri door-mechanism episodes.',
             '', 'Please upload UPGRADE024_STATUS.json, audit/AUDIT024_REPORT.md, neural/NEURAL024_REPORT.md, vision/VISION024_REPORT.md.',
             'If a stage was blocked, upload its corresponding STATUS.json and console log.']
    (out/'UPGRADE024_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    write(out/'UPGRADE024_STATUS.json',stat)
    print('[024/OUTPUT]',out,flush=True)
    print('[024/GATE]',stat['scientific_claim_gate'],flush=True)
    return 0 if stat['completed'] else 2

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--project-root',required=True)
    parser.add_argument('--run-id',default=None)
    parser.add_argument('--mode',choices=['all','audit','neural','vision'],default='all')
    parser.add_argument('--allow-network',action='store_true')
    parser.add_argument('--neural-frames',type=int,default=80000)
    parser.add_argument('--neural-eval-episodes',type=int,default=40)
    parser.add_argument('--neural-seeds',type=int,default=1)
    parser.add_argument('--vlm-url',default='http://127.0.0.1:18888/v1/chat/completions')
    parser.add_argument('--grounding-examples',type=int,default=12)
    parser.add_argument('--grounding-seeds',type=int,default=2)
    parser.add_argument('--vlm-action-steps',type=int,default=15)
    parser.add_argument('--vlm-episodes',type=int,default=2)
    parser.add_argument('--vlm-timeout',type=int,default=180)
    opts=parser.parse_args()
    if not (1000<=opts.neural_frames<=10000000 and 1<=opts.neural_eval_episodes<=2000
        and 1<=opts.neural_seeds<=10 and 1<=opts.grounding_examples<=100
        and 1<=opts.grounding_seeds<=20 and 1<=opts.vlm_action_steps<=300
        and 1<=opts.vlm_episodes<=20 and 10<=opts.vlm_timeout<=600):
        parser.error('Parameters outside validated bounds')
    raise SystemExit(main(opts))
