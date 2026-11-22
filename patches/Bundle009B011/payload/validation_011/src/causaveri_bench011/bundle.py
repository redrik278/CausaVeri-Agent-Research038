"""All-in-one 009B/010/011 evaluation. Separate stage outputs, shared training.

Policies: original symbolic baseline, verified-feedback symbolic repair, fixed-renderer
RGB repair, RGB + screened dynamics, RGB + unmasked dynamics. All policies use
identical env seeds, regimes and action budgets. VLM is an independent audit.
"""
from __future__ import annotations
import argparse,csv,json,time,traceback,sys,random
from pathlib import Path
from collections import Counter
import numpy as np
from causaveri_nav005.inventory import InventoryBeliefMap,InventoryPlanner
from causaveri_plan009.runner import train_pair,modify_delayed_doors,outcome_before,actual_effect
from causaveri_integrate010.pipeline import CoordinatorAgent
from causaveri_bench011.statistics import summarize,paired_intervals,aligned_differences

ENVIRONMENTS=('BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0','BabyAI-UnlockPickup-v0')
REGIMES=(('BabyAI-GoToRedBallGrey-v0','normal'),('BabyAI-Unlock-v0','normal'),
         ('BabyAI-Unlock-v0','delayed_door'),('BabyAI-UnlockPickup-v0','normal'),
         ('BabyAI-UnlockPickup-v0','delayed_door'))
POLICIES=('symbolic_inventory','symbolic_recovery','rgb_recovery','six_screened_rgb','six_unmasked_rgb')
STAGE_POLICIES={
 '009b':('symbolic_inventory','symbolic_recovery'),
 '010':('rgb_recovery','six_screened_rgb','six_unmasked_rgb'),
 '011':POLICIES,
}


def save_json(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,default=str),encoding='utf-8')


def save_csv(path,records):
    records=list(records);path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if not records:return
    cols=sorted({key for row in records for key in row})
    with path.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=cols);writer.writeheader();writer.writerows(records)


class OriginalBaseline:
    """Original Patch005 inventory planner; no Patch009B recovery logic."""
    def __init__(self):
        self.belief=InventoryBeliefMap();self.planner=InventoryPlanner();self.reasons=Counter()
    def act(self,obs):
        self.belief.observe(obs['image'],obs['direction'])
        action,reason=self.planner.act(self.belief,obs['mission'])
        self.reasons[reason]+=1
        return {'action':int(action),'reason':reason,'predicted_probability':None,
                'epistemic_sd':None,'unsupported':[],'model_queried':False}
    def executed(self,action):self.belief.on_action(action)
    def status(self):return {'roles':['original_inventory_planner'],
        'dynamics':{'calls':0,'cache_hits':0},'verification':{'failures':0}}
    def finish(self,env,obs):pass


def new_policy(name,models,decoder,max_model_evals):
    if name=='symbolic_inventory':return OriginalBaseline()
    if name=='symbolic_recovery':return CoordinatorAgent('symbolic',max_model_evals=max_model_evals)
    if name=='rgb_recovery':return CoordinatorAgent('rgb',decoder=decoder,max_model_evals=max_model_evals)
    if name=='six_screened_rgb':return CoordinatorAgent('rgb',decoder=decoder,
        learned_model=models['screened'],max_model_evals=max_model_evals)
    if name=='six_unmasked_rgb':return CoordinatorAgent('rgb',decoder=decoder,
        learned_model=models['unmasked'],max_model_evals=max_model_evals)
    raise ValueError('Unknown policy '+name)


def episode(environment,regime,seed,policy,models,decoder,max_steps=400,
            max_model_evals=200,env_factory=None):
    if env_factory is None:
        import gymnasium as gym
        import minigrid  # noqa: F401 registration
        env_factory=gym.make
    env=env_factory(environment)
    start=time.monotonic();traj=[];total=0.;success=0;ended=False;truncated=False
    visual_n=0;visual_correct=0;blocked=0;native_cap=None;predictions=[]
    try:
        obs,_=env.reset(seed=int(seed))
        native_cap=getattr(env.unwrapped,'max_steps',None)
        if regime=='delayed_door':
            doors=modify_delayed_doors(env,failures=2)
            if doors<1:raise RuntimeError('Delayed-door evaluation has no door')
        agent=new_policy(policy,models,decoder,max_model_evals)
        for t in range(int(max_steps)):
            if isinstance(agent,OriginalBaseline):decision=agent.act(obs)
            else:decision=agent.act(env,obs)
            act=int(decision['action']);reason=str(decision['reason'])
            if reason.startswith('deadlock_') or reason=='goal_stance_without_environment_success':
                traj.append({'t':t,'action':None,'reason':reason,'deadlock':True});break
            # Offline reference accuracy is computed AFTER the agent has already
            # chosen its action; no downstream agent ever receives this label.
            if policy in ('rgb_recovery','six_screened_rgb','six_unmasked_rgb'):
                ref=np.asarray(obs['image']);pred=np.asarray(agent.memory.belief.current_view)
                visual_n+=1;visual_correct+=int(bool(np.array_equal(ref[3,5,:],pred[3,5,:])))
            before=outcome_before(env,act)  # scoring only; never controller input
            newobs,reward,ended,truncated,_=env.step(act)
            did=actual_effect(before,env,act)  # scoring only; never controller input
            blocked+=int(act==2 and not did)
            if decision.get('predicted_probability') is not None and act in (2,3,4,5):
                predictions.append({'action':act,'predicted_probability':float(decision['predicted_probability']),
                    'adapted_probability':float(decision.get('feedback_calibrated_probability',decision['predicted_probability'])),
                    'actual_effect_offline':int(did),
                    'unsupported':bool(decision.get('unsupported'))})
            if isinstance(agent,OriginalBaseline):agent.executed(act)
            else:agent.after_execution(act)
            traj.append({'t':t,'action':act,'reason':reason,'actual_effect_scoring_only':bool(did),
                'reward':float(reward),'predicted_probability':decision.get('predicted_probability'),
                'epistemic_sd':decision.get('epistemic_sd'),'unsupported':decision.get('unsupported'),
                'adapted_probability':decision.get('feedback_calibrated_probability'),
                'model_queried':decision.get('model_queried')})
            obs=newobs;total+=float(reward)
            if ended or truncated:
                success=int(bool(ended and float(reward)>0))
                break
        agent.finish(env,obs)
        stats=agent.status();model=stats.get('dynamics',{})
        verifier=stats.get('verification',{})
        row={'environment':environment,'regime':regime,'seed':int(seed),'policy':policy,
          'success':int(success),'steps':sum(t['action'] is not None for t in traj),
          'terminated':int(bool(ended)),'truncated':int(bool(truncated)),
          'requested_cap':max_steps,'native_cap':native_cap,
          'blocked_forward':blocked,'runtime_seconds':round(time.monotonic()-start,5),
          'model_calls':int(model.get('calls',0)),'model_cache_hits':int(model.get('cache_hits',0)),
          'model_cache_size':int(model.get('cache_size',0)),
          'verified_failures':int(verifier.get('failures',0)),
          'verified_successes':int(verifier.get('successes',0)),
          'visual_n':visual_n,'visual_correct':visual_correct,
          'visual_front_accuracy':(round(visual_correct/visual_n,6) if visual_n else None),
          'observation':'RGB local image + mission + own action history' if 'rgb' in policy else 'public symbolic partial observation',
          'vlm_used_for_decision':False,'identified_scm':False,'roles':len(stats.get('roles',[])),
          'out_of_support_counts':model.get('unsupported_counts',{}),
          'prediction_count':len(predictions),
          'prediction_ood':sum(int(p['unsupported']) for p in predictions),
          'model_brier_supported':(float(np.mean([(p['predicted_probability']-p['actual_effect_offline'])**2
                                   for p in predictions if not p['unsupported']]))
                                  if any(not p['unsupported'] for p in predictions) else None),
          'adapted_brier_supported':(float(np.mean([(p['adapted_probability']-p['actual_effect_offline'])**2
                                   for p in predictions if not p['unsupported']]))
                                  if any(not p['unsupported'] for p in predictions) else None),
          'ended_by_deadlock':int(bool(traj and traj[-1].get('deadlock')))}
        return row,{'summary':row,'agent_status':stats,'trajectory':traj,'prediction_diagnostics':predictions}
    finally:env.close()


def run_stage(code,out,models,decoder,seeds,max_steps,max_model_evals,seed_start):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rows=[];trace_index={};prediction_rows=[];policies=STAGE_POLICIES[code]
    for env_id,regime in REGIMES:
        for seed in range(int(seed_start),int(seed_start)+int(seeds)):
            for policy in policies:
                row,details=episode(env_id,regime,seed,policy,models,decoder,max_steps,max_model_evals)
                rows.append(row)
                fname=f'{env_id}__{regime}__{seed}__{policy}.json'
                save_json(out/'traces'/fname,details)
                trace_index[(env_id,regime,seed,policy)]=details['trajectory']
                for sample in details.get('prediction_diagnostics',[]):
                    prediction_rows.append({'environment':env_id,'regime':regime,'seed':seed,
                                            'policy':policy,**sample})
                print(f'[{code}] {regime:12} {env_id:27} {seed} {policy:20} success={row["success"]} '
                      f'steps={row["steps"]} model_calls={row["model_calls"]} '
                      f'runtime={row["runtime_seconds"]:.2f}s',flush=True)
    sums=summarize(rows)
    baseline='symbolic_recovery' if code!='010' else 'rgb_recovery'
    pairs=paired_intervals(rows,baseline)
    checks=[]
    if code=='011':
        for env_id,regime in REGIMES:
            for seed in range(seed_start,seed_start+seeds):
                a=trace_index[(env_id,regime,seed,'six_screened_rgb')]
                b=trace_index[(env_id,regime,seed,'six_unmasked_rgb')]
                checks.append({'environment':env_id,'regime':regime,'seed':seed,
                               **aligned_differences(a,b)})
    save_csv(out/'episodes.csv',rows);save_csv(out/'summary.csv',sums)
    save_csv(out/'model_predictions.csv',prediction_rows)
    save_json(out/'paired_bootstrap.json',pairs)
    if checks:save_json(out/'screened_vs_unmasked_actions.json',checks)
    status={'stage':code,'completed':True,'episodes':len(rows),'seeds_per_environment_regime':seeds,
       'matched_evaluation':True,'test_observation_modes':sorted(set(r['observation'] for r in rows)),
       'six_functional_roles':code in ('010','011'),
       'qwen3_vl_used_for_policy':False,'rgb_is_renderer_specific_supervised':True,
       'identified_causal_graph':False,'counterfactual_scm_identified':False,
       'published_baselines_reproduced':False,'ready_for_submission':False,
       'zero_scans_added_for_model_uncertainty':True,'model_action_comparison':checks,
       'interpretation':'Do not infer causal advantages from matching model decisions or uncorrected exploratory intervals.'}
    report=['# CausaVeri-Agent — Patch '+code.upper()+' research results','',
      '**Exploratory benchmark, not journal-ready and not an identified SCM.**','',
      f'Environment/regime combinations: {len(REGIMES)}. Matched seeds per combination: {seeds}. ',
      f'Fixed action cap: {max_steps} (native MiniGrid cap also applies).','',
      '| Task | Shift | Policy | N | Success | Steps | Runtime (s) | Model calls | Visual front accuracy |',
      '|---|---|---|---:|---:|---:|---:|---:|---:|']
    for s in sums:
        vis='n/a' if s['visual_front_accuracy'] is None else f'{s["visual_front_accuracy"]:.1%}'
        report.append(f"| {s['environment']} | {s['regime']} | {s['policy']} | {s['n']} | "
           f"{s['success_rate']:.1%} | {s['mean_steps']:.1f} | {s['mean_runtime_s']:.2f} | "
           f"{s['mean_model_calls']:.1f} | {vis} |")
    report+=['','## Decision and statistical interpretation','',
       f'- Total completed episodes: {len(rows)}.',
       f'- Offline prediction-scoring rows: {len(prediction_rows)}, with {sum(p["unsupported"] for p in prediction_rows)} marked unsupported.',
       '- Per-episode unadapted and public-feedback-adapted Brier scores are in `episodes.csv`. '
       'Out-of-support predictions are excluded from those Brier summaries; no calibration certificate is implied.',
       f'- Seed-paired exploratory success/steps/latency intervals: `paired_bootstrap.json` (comparator: `{baseline}`).',
       '- Qwen3-VL never controls these policies. The RGB decoder is trained with symbolic supervision on distinct seeds.',
       '- Synthetic delayed door rejects the first two toggles. It is not native BabyAI.',
       '- All learned models are predictive screened/unmasked ensembles; neither is an identified SCM.',
       '- All five policies share the same episode seeds and action caps, but differ in observation modality; causal-screened vs unmasked shares the same modality.',
       '- `screened_vs_unmasked_actions.json` compares aligned steps. After trajectories diverge, states may be different.']
    if checks:
        differences=sum(c['action_differences'] for c in checks)
        prefixdifferences=sum(c['first_difference_at'] is not None for c in checks)
        report.append(f'- Screened vs unmasked: {differences} aligned-step action differences across {len(checks)} pairs; '
                      f'{prefixdifferences} pairs diverged before their common trace ended.')
    report+=['','## Explicit limitations','',
      '- Renderer-specific RGB decoder is not evidence of robust cross-renderer visual grounding.',
      '- VLM visual-grounding accuracy must be audited independently; its scores do not enter policy planning.',
      '- No strong published baseline replication, scale-up power analysis, or prior-art novelty audit has been completed.',
      '- Short-horizon outcome probability does not establish a stochastic individual counterfactual.',
      '- Compute and sample constraints on local Windows hardware remain; benchmark sizes are configurable.',
      '']
    name={'009b':'REPAIR009B','010':'INTEGRATION010','011':'BENCHMARK011'}[code]
    save_json(out/(name+'_STATUS.json'),status)
    (out/(name+'_REPORT.md')).write_text('\n'.join(report),encoding='utf-8')
    return status,rows


def vlm_audit(out,count=0,url='http://127.0.0.1:18888/v1/chat/completions'):
    """Independent Qwen3-VL audit, never influences online policies."""
    result={'requested_calls':count,'attempted_calls':0,'available':False,'n_correct':0,'n_evaluable':0,
            'independent_of_policy':True,'error':None}
    save_json(Path(out)/'QWEN_AUDIT_STATUS.json',result)
    if not count:return result
    try:
        from causaveri_nav006.integration import LocalFrontVLM,render_public_rgb,FRONT_CLASSES
        from PIL import Image
        import gymnasium as gym, minigrid # noqa
        client=LocalFrontVLM(url=url,timeout=65)
        result['available']=True
    except Exception as e:
        result['error']=f'Local server not available: {type(e).__name__}: {str(e)[:240]}'
        save_json(Path(out)/'QWEN_AUDIT_STATUS.json',result)
        return result
    records=[]
    for ix in range(count):
        env_id=ENVIRONMENTS[ix%len(ENVIRONMENTS)]
        env=gym.make(env_id)
        try:
            obs,_=env.reset(seed=2000000+ix)
            rgb=render_public_rgb(env,obs)
            ref=FRONT_CLASSES.get(int(obs['image'][3,5,0]),'unknown')
            imgpath=Path(out)/'qwen_images'/f'{ix:03d}.png'
            imgpath.parent.mkdir(parents=True,exist_ok=True)
            Image.fromarray(np.asarray(rgb,dtype=np.uint8)).save(imgpath)
            try:
                prediction=client.recognize_front(rgb,obs.get('mission',''))
                response=prediction.get('front_type','unknown')
                error=prediction.get('error')
                valid=bool(prediction.get('valid'))
            except Exception as e:
                response='unknown';valid=False;error=str(e)[:500]
            result['attempted_calls']+=1
            if valid:
                result['n_evaluable']+=1;result['n_correct']+=int(ref==response)
            records.append({'image':str(imgpath.name),'environment':env_id,'ref_front':ref,
                            'vlm_front':response,'valid':valid,'correct':int(ref==response and valid),
                            'error':error})
        finally:env.close()
    save_csv(Path(out)/'QWEN_AUDIT.csv',records)
    result['accuracy_valid']=(result['n_correct']/result['n_evaluable'] if result['n_evaluable'] else None)
    save_json(Path(out)/'QWEN_AUDIT_STATUS.json',result)
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description='Patch009B+010+011 one-run research bundle')
    p.add_argument('--root',required=True)
    p.add_argument('--run-name',required=True)
    p.add_argument('--pilot-seeds',type=int,default=2)
    p.add_argument('--benchmark-seeds',type=int,default=8)
    p.add_argument('--max-steps',type=int,default=400)
    p.add_argument('--train',type=int,default=400)
    p.add_argument('--structure',type=int,default=160)
    p.add_argument('--ensemble',type=int,default=3)
    p.add_argument('--rgb-train-episodes',type=int,default=14)
    p.add_argument('--max-model-evals',type=int,default=200)
    p.add_argument('--vlm-calls',type=int,default=3)
    args=p.parse_args(argv)
    if min(args.pilot_seeds,args.benchmark_seeds,args.max_steps,args.train,
           args.structure,args.ensemble,args.rgb_train_episodes,args.max_model_evals)<1:
        p.error('All counts except --vlm-calls must be >=1')
    if args.vlm_calls<0:p.error('--vlm-calls must be nonnegative')
    root=Path(args.root)
    def stage_dir(code):return root/f'validation_{code}'/'runs'/args.run_name
    status={'bundle':'009B+010+011','run':args.run_name,'stages':{},'completed':False,
            'ready_for_submission':False,'started_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
    summary_path=stage_dir('011')/'BUNDLE_STATUS.json'
    save_json(summary_path,status)
    try:
        from causaveri_causal008.simulator import simulator_smoke_test
        print('[BUNDLE/CHECK] Actual MiniGrid controlled intervention smoke test',flush=True)
        simulator_smoke_test()
        print('[BUNDLE/TRAIN] Independent screened and unmasked dynamics models',flush=True)
        screened,unmasked=train_pair(args.train,args.structure,args.ensemble,seed=6521)
        models={'screened':screened,'unmasked':unmasked}
        save_json(stage_dir('011')/'LEARNED_MODEL_GRAPHS.json',
                  {k:v.graph_report() for k,v in models.items()})
        print('[BUNDLE/TRAIN] Fixed-renderer RGB decoder, disjoint supervised training seeds',flush=True)
        from causaveri_nav007b.runner import fit_decoder
        decoder=fit_decoder(ENVIRONMENTS,seed_start=2100000,
                            episodes=args.rgb_train_episodes,steps=95)
        save_json(stage_dir('010')/'RGB_DECODER_TRAINING.json',decoder.details())
        # Each stage runs its own matched episodes and produces its own durable report.
        for code,count,seed_start in [('009b',args.pilot_seeds,3100000),
                                      ('010',args.pilot_seeds,3200000),
                                      ('011',args.benchmark_seeds,3300000)]:
            print(f'[BUNDLE/{code}] Starting {count} seeds per regime ...',flush=True)
            stage_status,_=run_stage(code,stage_dir(code),models,decoder,count,
                                      args.max_steps,args.max_model_evals,seed_start)
            status['stages'][code]={'completed':True,'episodes':stage_status['episodes'],
                'report':str(stage_dir(code)/({'009b':'REPAIR009B','010':'INTEGRATION010','011':'BENCHMARK011'}[code]+'_REPORT.md'))}
            save_json(summary_path,status)
        print('[BUNDLE/QWEN] Independent optional visual audit, no policy control',flush=True)
        status['qwen_audit']=vlm_audit(stage_dir('010'),args.vlm_calls)
        status['completed']=True
        status['finished_utc']=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
        save_json(summary_path,status)
        print('[BUNDLE/COMPLETE] Reports and statuses written under G: validation_009b/010/011/runs',flush=True)
    except Exception as exc:
        status['error']=f'{type(exc).__name__}: {str(exc)}';status['traceback']=traceback.format_exc()
        save_json(summary_path,status)
        print('[BUNDLE/FAILED] '+status['error'],file=sys.stderr,flush=True)
        raise
    return 0

if __name__=='__main__':raise SystemExit(main())
