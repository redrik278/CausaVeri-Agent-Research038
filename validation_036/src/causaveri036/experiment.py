"""Native MiniGrid/BabyAI tests of a 42-vs-42 parameter comparison.

This new experiment does NOT rerun earlier 034/035 trials. The three custom
mechanisms were designed by this project after reviewing 035; not an
independent outside benchmark. Environment physics runs in native MiniGrid;
models receive only public action histories and public map/pose, not labels.
"""
from __future__ import annotations
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from unittest.mock import patch
from causaveri034.eval import paired_summary,aggregate_paired,dump_csv
from .models import replay_pretraining
from .physics import UnknownGateKernel,HELDOUT_FAMILIES

POLICIES=('guarded','generic42','neural42','frozen42','heuristic')

def episode(seed,geometry,profile,budget,model,arm,family,babyai=False,decoder=None):
    from causaveri_finalval import world
    from causaveri034.native import run_episode
    original=world.make_world
    def engine_factory(*args,**kwargs):
        return UnknownGateKernel(original(*args,**kwargs),geometry,family,seed)
    if arm not in POLICIES:raise ValueError('unexpected policy')
    target='heuristic' if arm=='heuristic' else ('frozen' if arm=='frozen42' else 'guarded')
    with patch.object(world,'make_world',engine_factory):
        output=run_episode('minigrid',seed,geometry,profile,budget,target,
            {'guarded':model},babyai=babyai,
            decoder=decoder)
    output['policy']=arm
    return output

def evaluate(out,training,repeats=5,seeds=10,budget=110,draws=900,babyai_seeds=3):
    from causaveri_finalval import world
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if repeats<3 or min(seeds,budget,babyai_seeds,draws)<1:raise ValueError('invalid evaluation sizes')
    config={'repeats':repeats,'seeds':seeds,'budget':budget,'draws':draws,
       'families':list(HELDOUT_FAMILIES),'policy_arms':list(POLICIES),
       'source':'Phase2 public training record, sha256 checked by existing 035 logic',
       'new_seed_prefix':360000000,'same_scalar_count_strictly_for': ['guarded','generic42','neural42'],
       'metrics':'steps + 2*budget on failures, paired success, repeat-cluster descriptive bootstrap',
       'agent_map_access':'fixed public route map / known start pose',
       'family_definitions_independently_devised_outside_project':False,
       'never_use_test_family_or_hidden_kernel_state_as_policy_input':True}
    (out/'PROTOCOL036.json').write_text(json.dumps(config,indent=2)+'\n',encoding='utf8')
    train={};train_counts={};records=[];baby=[];trace_sample={}
    for rep in range(repeats):train[rep],train_counts[rep]=replay_pretraining(training,rep)
    for rep in range(repeats):
        for j,family in enumerate(HELDOUT_FAMILIES):
            for i in range(seeds):
                seed=360000000+rep*500000+j*20000+i*179
                geometry=world.layout(seed,heldout=True)
                physics=world.profile(seed,'paint_original')
                for arm in POLICIES:
                    r=episode(seed,geometry,physics,budget,train[rep][arm if arm!='guarded' else 'robust42'],arm,family)
                    sample=r.pop('trace')
                    r.update({'repeat':rep,'seed':seed,'family':family,'domain':'native_custom_minigrid036'})
                    records.append(r)
                    if rep==0 and i==0:trace_sample[f'{family}/{arm}']=sample
        for i in range(babyai_seeds):
            family=HELDOUT_FAMILIES[i%len(HELDOUT_FAMILIES)]
            seed=361000000+rep*500000+i*191
            geometry=world.layout(seed,heldout=True);physics=world.profile(seed,'paint_original')
            for arm in POLICIES:
                r=episode(seed,geometry,physics,budget,train[rep][arm if arm!='guarded' else 'robust42'],arm,family,babyai=True)
                r.pop('trace')
                r.update({'repeat':rep,'seed':seed,'family':family,'domain':'modified_native_babyai036'})
                baby.append(r)
        print(f'[036/NATIVE] Native repeat {rep+1}/{repeats} complete',flush=True)
    paired=paired_summary(records,POLICIES,budget)
    bpaired=paired_summary(baby,POLICIES,budget)
    mini=aggregate_paired(paired,HELDOUT_FAMILIES,POLICIES,draws)
    babystats=aggregate_paired(bpaired,HELDOUT_FAMILIES,POLICIES,draws)
    dump_csv(out/'NATIVE036_EPISODES.csv',records)
    dump_csv(out/'NATIVE036_PAIRED.csv',paired)
    dump_csv(out/'BABYAI036_EPISODES.csv',baby)
    dump_csv(out/'BABYAI036_PAIRED.csv',bpaired)
    (out/'SAMPLE_TRACES036.json').write_text(json.dumps(trace_sample,indent=2)+'\n',encoding='utf8')
    policy_summaries={}
    for p in POLICIES:
        v=[r for r in records if r['policy']==p]
        policy_summaries[p]={'n':len(v),'success_rate':mean(x['success'] for x in v),
                             'mean_steps':mean(x['steps'] for x in v)}
    status={'completed':True,'native_episode_rows':len(records),'babyai_episode_rows':len(baby),
        'matched_primary_settings':len(paired),'training_feedback_counts_by_repeat':train_counts,
        'same_parameter_count_for_main_three_models':True,
        'learning_hyperparameters_matched':False,'structural_function_classes_matched':False,
        'heldout_from_previous_035_family_definitions':True,
        'externally_independent_benchmark':False,
        'native_identity_verifier_violations':sum(r['native_verifier_violations'] for r in records+ baby),
        'mechanism_family_identity_supplied_to_model':False,
        'identified_structural_causal_model':False,
        'mini':mini,'babyai':babystats,'policy_summaries':policy_summaries}
    (out/'NATIVE036_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
    lines=['# Research 036 — parameter-count matched native mechanism evaluation','',
        f'- Native MiniGrid episodes: {len(records)}; modified BabyAI episodes: {len(baby)}.',
        f'- Three 42-learned-scalar models receive exactly the same pretrained public feedback: {train_counts}.',
        '- Evaluator/physics sees mechanism family; models and planner do not.',
        '- Each arm receives a public known map/starting pose; this is **not** autonomous map-free vision.',
        '- The custom families were developed by this project, and should not be called independently designed benchmarks.',
        '- Equal scalar count does not imply matching functional capacity, wall-clock compute or learning rates.',
        '', '| Mixture42 minus comparator | Penalized cost Δ | Exploratory 95% repeat CI | Success Δ |','|---|---:|---|---:|']
    for arm,x in mini['comparisons'].items():
        cost=x['cost_delta'];success=x['success_delta']['mean']
        lines.append(f'| {arm} | {cost["mean"]:+.3f} | {cost["repeat_cluster_ci95"]} | {success:+.4f} |')
    lines+=['','This experiment cannot claim real-world causal identification or external-domain generalization.']
    (out/'NATIVE036_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    return status
