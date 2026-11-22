"""New, preregistered custom MiniGrid mechanism-family evaluation.

The exact same custom physics and public map are presented to each policy.
The family label is used only by the simulator, evaluator and final reports;
it is never passed into model.predict / model.update / choose.
"""
from __future__ import annotations
import copy,json,random
from pathlib import Path
from collections import defaultdict
from statistics import mean
from unittest.mock import patch
from .mechanisms import GateOverlay,MECHANISMS
from .models import TinyMLP20,RobustMixture
from causaveri034.eval import train_models,paired_summary,aggregate_paired,dump_csv

POLICIES=('guarded','generic20','mlp20','guarded20','frozen','heuristic')
# 'guarded' is the new 42-parameter robust mixture; 'guarded20' is original
# Stage034 20-parameter model. Frozen is a clone of the new 42-parameter model.

def training_ensemble(records,rep):
    # Identical recorded public outcome history for all candidate models.
    old,info=train_models(records,rep)
    mlp=TinyMLP20();robust=RobustMixture()
    rows=sorted((r for r in records if int(r['repeat'])==rep),
        key=lambda r:(int(r['seed']),int(r['attempt']),r['gate']))
    for r in rows:
        kw=(r['gate'],int(r['attempt']),
            int(r['elapsed']) if int(r['elapsed'])>=0 else None,
            int(r['gap']) if int(r['gap'])>=0 else None,int(r['outcome']))
        mlp.update(*kw);robust.update(*kw)
    if len(rows)!=mlp.updates or mlp.updates!=robust.updates:
        raise RuntimeError('pretraining feedback mismatch')
    return {'guarded':robust,'generic20':old['generic20'],'mlp20':mlp,
            'guarded20':old['guarded'],'frozen':robust,'heuristic':None},len(rows)


def episode_with_overlay(seed,geom,profile,budget,model,arm,family,
                         babyai=False,decoder=None,variant='original',client=None,qwen_calls=3):
    from causaveri_finalval import world
    from causaveri034.native import run_episode
    real_factory=world.make_world
    def overlay_factory(*args,**kwargs):
        return GateOverlay(real_factory(*args,**kwargs),geom,family)
    args={'guarded': 'guarded', 'generic20':'guarded','mlp20':'guarded',
          'guarded20':'guarded','frozen':'frozen','heuristic':'heuristic',
          'rgb_guarded':'rgb_guarded','rgb_generic20':'rgb_guarded',
          'rgb_qwen_guarded':'rgb_qwen_guarded'}
    if arm not in args:raise ValueError(f'unknown evaluation arm {arm}')
    # One model object at a time: the legacy policy's model lookup is reused
    # without modifying any of the previous project's code or results.
    fitted={'guarded':model}
    with patch.object(world,'make_world',overlay_factory):
        x=run_episode('minigrid',seed,geom,profile,budget,args[arm],fitted,
                    babyai=babyai,decoder=decoder,variant=variant,
                    client=client,qwen_calls_limit=qwen_calls)
    x['policy']=arm
    return x


def run(out,training,repeats=5,seeds=10,budget=110,draws=900,babyai_seeds=3):
    from causaveri_finalval import world
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if repeats<3 or min(seeds,budget,babyai_seeds,draws)<1:raise ValueError('invalid scientific budget')
    rows=[];baby=[];traces={};counts={};trained={}
    for rep in range(repeats):
        trained[rep],counts[rep]=training_ensemble(training,rep)
    status={'completed':False,'family_names':list(MECHANISMS),
        'new_mechanism_definitions_introduced_in_this_package':True,
        'mechanism_families_not_in_earlier_034_benchmark':True,
        'independent_of_research_development_process':False,
        'custom_native_action_gate_overlay':True,
        'native_simulator_engine':'minigrid','native_door_identity_preserved':True,
        'prior_training_records_reused':True,'train_model_parameters':{
            'guarded':42,'generic20':20,'mlp20':20,'guarded20':20,'frozen':42,
            'heuristic':0},'same_number_trainable_parameters_all_arms':False,
        'pretrained_feedback_counts':counts,'policy_access':'known map and starting pose, public history/outcomes'}
    (out/'NEW_MECHANISMS035_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
    for rep in range(repeats):
        for idx,family in enumerate(MECHANISMS):
            for i in range(seeds):
                seed=350000000+rep*500000+idx*20000+i*173
                geom=world.layout(seed,heldout=True)
                base=world.profile(seed,'paint_original')
                for arm in POLICIES:
                    result=episode_with_overlay(seed,geom,base,budget,trained[rep][arm],arm,family)
                    trace=result.pop('trace')
                    result.update({'repeat':rep,'family':family,'seed':seed,
                         'domain':'MiniGrid-custom-035','physics_overlay':family})
                    rows.append(result)
                    if rep==0 and i==0:traces[f'{family}/{arm}']=trace
        for i in range(babyai_seeds):
            family=MECHANISMS[i%len(MECHANISMS)]
            seed=365000000+rep*500000+i*193
            geom=world.layout(seed,heldout=True)
            base=world.profile(seed,'paint_original')
            for arm in POLICIES:
                result=episode_with_overlay(seed,geom,base,budget,trained[rep][arm],arm,family,babyai=True)
                result.pop('trace');result.update({'repeat':rep,'family':family,'seed':seed,
                                            'domain':'BabyAI-modified-035'})
                baby.append(result)
        print(f'[035/MECH] Training repeat {rep+1}/{repeats} evaluated',flush=True)
    paired=paired_summary(rows,POLICIES,budget)
    summary=aggregate_paired(paired,MECHANISMS,POLICIES,draws)
    baby_paired=paired_summary(baby,POLICIES,budget)
    baby_stats=aggregate_paired(baby_paired,MECHANISMS,POLICIES,draws)
    dump_csv(out/'NOVEL035_EPISODES.csv',rows)
    dump_csv(out/'NOVEL035_BABYAI_EPISODES.csv',baby)
    dump_csv(out/'NOVEL035_PAIRED.csv',paired)
    dump_csv(out/'NOVEL035_BABYAI_PAIRED.csv',baby_paired)
    (out/'NOVEL035_TRACE_SAMPLES.json').write_text(json.dumps(traces,indent=2)+'\n')
    status.update({'completed':True,'n_episode_rows':len(rows),'n_modified_babyai_rows':len(baby),
        'n_matched_settings':len(paired),'mini':summary,'babyai':baby_stats,
        'frozen_versus_structured_model_valid':True,
        'mlp_neural_predictor_not_published_ppo_agent':True,
        'scm_causal_identification':False})
    (out/'NEW_MECHANISMS035_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
    lines=['# Research 035: novel custom mechanism families (native MiniGrid engine)','',
     f'- New held-out mechanisms evaluated: {list(MECHANISMS)}',
     f'- Native custom-task episodes: {len(rows)}; modified BabyAI: {len(baby)}.',
     '- The physics gate converts disallowed toggles into native no-op, without replacing doors.',
     '- This is a controlled **custom simulator intervention**, not identified real-world SCM.',
     '- Mechanism design was informed by earlier cooldown failures, so it is not independently conceived research.',
     '- Public map/pose still available; source Phase2 training records remain unchanged.',
     '- Guarded means **42-scalar robust mixture**, not the prior 20-scalar guarded model.',
     '- A 20-scalar hand-written MLP shares observation/outcome history and is NOT published PPO.',
     '', '| Mixture minus comparator | Mean penalized cost (negative better) | Exploratory repeat CI |',
     '|---|---:|---|']
    for comparator,metrics in summary['comparisons'].items():
        d=metrics['cost_delta'];lines.append(f'| {comparator} | {d["mean"]:+.3f} | {d["repeat_cluster_ci95"]} |')
    lines+=['','## Interpretation','','Do not claim superior causal planning unless matched comparisons, ablations, and independent mechanism families support it.','']
    (out/'NEW_MECHANISMS035_REPORT.md').write_text('\n'.join(lines),encoding='utf8')
    return status
