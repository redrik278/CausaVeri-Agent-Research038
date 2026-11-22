"""One command orchestrates scientific validation in sequential, inspectable gates."""
from __future__ import annotations
import argparse,datetime as dt,json,sys,time,traceback
from pathlib import Path
from .core import atomic_json,run_dynamics
from .agents_eval import run_synthetic
from .external import run_external,DEFAULT_ENVS
from .literature import write_literature


def write_manuscript(out, details):
    out=Path(out);paper=out/'paper';paper.mkdir(parents=True,exist_ok=True)
    d=details.get('dynamics',{});s=details.get('synthetic',{});e=details.get('external',{})
    rows=['| Model | Test condition | MSE | Episode-level joint coverage |', '|---|---|---:|---:|']
    for name,metrics in d.get('models',{}).items():
        for cond in ('iid_heldout','jam_heldout'):
            r=metrics[cond];rows.append(f'| {name} | {cond} | {r["mse"]:.5f} | {r.get("episode_joint_state_coverage",float("nan")):.3f} |')
    srows=['| Condition | n | Success | Mean steps |','|---|---:|---:|---:|']
    for name,r in s.get('modes',{}).items():
        srows.append(f'| {name} | {r["n"]} | {r["success_rate"]:.3f} | {r["mean_steps"]:.2f} |')
    erows=['| Policy | n | Success | Mean steps |','|---|---:|---:|---:|']
    for name,r in e.get('policies',{}).items():
        erows.append(f'| {name} | {r["n"]} | {r["success_rate"]:.3f} | {r["mean_steps"]:.2f} |')
    raw=f'''# CausaVeri-Agent: Local Multimodal Agentic Planning — Validation Supplement

**STATUS: INVESTIGATIVE DRAFT. DO NOT SUBMIT WITHOUT EXPERT REVIEW.**

## Abstract (data-grounded working draft)
We report a local multimodal agent prototype and a set of separate validation experiments. The experiments include a synthetic KeyDoor environment with episode-disjoint training, calibration, and testing; explicit held-out mechanical disturbances; a predictive-dependency-screen-masked dynamics ensemble versus a matched unmasked ensemble; a synthetic closed-loop policy ablation; and an external BabyAI/MiniGrid diagnostic with local vision-language model control. The masked graph is not independently identified, and the tested external policy does not include the transferred causal world model. Results must therefore be interpreted as diagnostic rather than proof of causal reasoning improvements.

## 1. Experimental protocol
Train synthetic episode seeds {d.get('protocol',{}).get('train_seeds','unknown')}; calibration {d.get('protocol',{}).get('calibration_seeds','unknown')}; test {d.get('protocol',{}).get('test_seeds','unknown')}; mechanism-shift {d.get('protocol',{}).get('shift_seeds','unknown')}.
The synthetic world-model receives privileged offline simulator states. Online synthetic policies consume RGB-derived beliefs with optional live VLM verification; external BabyAI policies use genuine partial RGB observations and task instructions. Never combine these result groups into a single multimodal advantage claim.

## 2. Synthetic dynamics results
{chr(10).join(rows)}

The masked model uses permutation-based predictive feature screening on training transitions only. It is not a uniquely identified structural causal model. Performance on the jam-shift is measured using held-out seeds and a declared changed unlock mechanism.

## 3. Closed-loop policy comparisons (synthetic)
{chr(10).join(srows)}

The direct policy contains hand-coded grid topology. Results are NOT an unbiased comparison with general published planning agents. Memory is shared by mode within the test sequence and may create adaptation effects; the benefit must be investigated in a separate train/test experience transfer protocol.

## 4. External benchmark diagnostic
{chr(10).join(erows)}

External environments: {e.get('environment_ids','not executed')}. Policies are random, direct VLM, and VLM with a simple stagnation heuristic. **The original CausaVeri causal model, BICEP formulation and six-agent controller have not been transferred and evaluated end-to-end on BabyAI**, so the external diagnostic cannot substantiate those claims.

## 5. Scientific limitations and submission gates
- Ensemble world models are tree predictors on privileged synthetic states; intervention screening alone is not causal identification.
- Even paired bootstrap intervals do not resolve cross-dataset transfer or mechanism identifiability.
- The external environment is a diagnostic, not a validation of the FULL CausaVeri planner.
- The VLM pilot must be expanded and the model's contribution separated from reference RGB safeguards.
- Strong published methods (e.g. PETS, DreamerV3) were cited as prior work, NOT implemented here as matched baselines.
- A systematic novelty review and credible independent structural interventions remain open.
- Manuscript acceptance, rank and publication status are not guaranteed.

## 6. Reproducibility
All numeric outputs: `../dynamics`, `../synthetic`, and `../external`. Each episode retains seed and mode. See `VALIDATION_STATUS.json` for exact completed gates and blockers.

## 7. Verified literature starting points
See `LITERATURE_STARTER.md`. This is a reading list, not a completed systematic survey.
'''
    (paper/'VALIDATION_MANUSCRIPT_DRAFT.md').write_text(raw,encoding='utf-8')
    return str(paper/'VALIDATION_MANUSCRIPT_DRAFT.md')


def run_step(name,call,out,manifest):
    started=time.monotonic();print(f'\n==== {name} ====',flush=True)
    try:
        result=call()
        manifest[name]={'status':'completed','seconds':round(time.monotonic()-started,2),'result_file_written':True}
        atomic_json(out/'RUN_STATUS.json',manifest)
        return result
    except Exception as exc:
        manifest[name]={'status':'failed','seconds':round(time.monotonic()-started,2),'error':repr(exc)}
        atomic_json(out/'RUN_STATUS.json',manifest)
        raise


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--project',required=True)
    p.add_argument('--run-id',default='validation-'+dt.datetime.now().strftime('%Y%m%d-%H%M%S'))
    p.add_argument('--eval-seeds',type=int,default=24)
    p.add_argument('--train-episodes',type=int,default=60)
    p.add_argument('--calibration-episodes',type=int,default=22)
    p.add_argument('--test-episodes',type=int,default=30)
    p.add_argument('--live-vlm-seeds',type=int,default=2)
    p.add_argument('--minigrid-seeds',type=int,default=2)
    p.add_argument('--minigrid-steps',type=int,default=35)
    p.add_argument('--no-external',action='store_true',help='engineering test only; external benchmark left incomplete')
    p.add_argument('--no-live-vlm',action='store_true',help='engineering test only; real VLM test left incomplete')
    args=p.parse_args()
    for val in [args.eval_seeds,args.train_episodes,args.calibration_episodes,args.test_episodes,args.minigrid_seeds,args.minigrid_steps]:
        if val<1:raise SystemExit('All sample counts must be >= 1')
    if args.train_episodes<10 or args.calibration_episodes<5 or args.test_episodes<5:raise SystemExit('Too few episodes for model training/calibration/test')
    root=Path(args.project).resolve()
    if not (root/'src'/'causaveri_research').exists():raise SystemExit('Existing CausaVeri-Agent installation required; cannot locate original source.')
    out=root/'validation_002'/'runs'/args.run_id
    if out.exists():raise SystemExit('Run ID already exists: '+str(out))
    out.mkdir(parents=True)
    manifest={'started_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'parameters':vars(args),'stages':{}}
    details={}
    try:
        details['literature']=run_step('curated_prior_work',lambda:write_literature(out/'paper'),out,manifest['stages'])
        details['dynamics']=run_step('disjoint_dynamics_calibration_shift',lambda:run_dynamics(out/'dynamics',train_episodes=args.train_episodes,calibration_episodes=args.calibration_episodes,test_episodes=args.test_episodes),out,manifest['stages'])
        details['synthetic']=run_step('synthetic_ablation_live_vlm',lambda:run_synthetic(out/'synthetic',out/'dynamics',eval_seeds=args.eval_seeds,vlm_seeds=0 if args.no_live_vlm else args.live_vlm_seeds),out,manifest['stages'])
        if not args.no_external:
            details['external']=run_step('external_babyai_diagnostic',lambda:run_external(out/'external',seeds=args.minigrid_seeds,max_steps=args.minigrid_steps),out,manifest['stages'])
        else: details['external']={}
        ready={
            'original_14_pipeline_stages_completed_previously':True,
            'episode_disjoint_dynamics_evaluation':True,
            'synthetic_intervention_shift_evaluated':True,
            'matched_noncausal_dynamics_baseline':True,
            'synthetic_closed_loop_ablations':True,
            'external_babyai_diagnostic':not args.no_external,
            'external_full_causal_agent_transfer':False,
            'sufficient_multi_environment_replication':False,
            'independently_identified_causal_graph':False,
            'matched_strong_published_baselines':False,
            'systematic_2026_novelty_review':False,
            'perception_probabilities_calibrated':False,
            'high_impact_Q1_submission_ready':False,
        }
        atomic_json(out/'VALIDATION_STATUS.json',ready)
        atomic_json(out/'RESULTS_INDEX.json',{'run_folder':str(out),'files':['dynamics/dynamics_validation.json','dynamics/dynamics_results.csv','synthetic/synthetic_summary.json','external/minigrid_summary.json','paper/LITERATURE_STARTER.md','paper/VALIDATION_MANUSCRIPT_DRAFT.md','VALIDATION_STATUS.json']})
        manuscript=run_step('evidence_grounded_manuscript',lambda:write_manuscript(out,details),out,manifest['stages'])
        manifest['completed_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
        atomic_json(out/'RUN_STATUS.json',manifest)
        print('\n[COMPLETE] Validation workflow executed. THIS IS NOT SUBMISSION-READY.',flush=True)
        print('Manuscript:',manuscript,flush=True)
        print('Readiness:',out/'VALIDATION_STATUS.json',flush=True)
    except Exception as exc:
        print('[FAILURE] Scientific pipeline stopped at a real error; previous results were preserved. '+repr(exc),file=sys.stderr)
        traceback.print_exc();raise

if __name__=='__main__':main()
