"""New procedural native MiniGrid challenge with unchanged audited agent interfaces.

Reuse SAME immutable training history as 036, not retrained PPO nor prior
mechanism episodes. If custom holdout performs poorly, report it honestly.
Models receive public map/start pose and outcome history, not physics labels.
"""
from __future__ import annotations
import json
from pathlib import Path
from statistics import mean
from unittest.mock import patch
from .physics import NewChallengeKernel,FAMILIES

POLICIES=('guarded','generic42','neural42','frozen42','heuristic')

def run_episode(seed,geometry,profile,budget,model,arm,family,babyai=False):
    from causaveri_finalval import world
    from causaveri034.native import run_episode as original_episode
    if arm not in POLICIES:raise ValueError('unsupported arm')
    original=world.make_world
    def factory(*args,**kw):return NewChallengeKernel(original(*args,**kw),geometry,family,seed)
    target='heuristic' if arm=='heuristic' else 'frozen' if arm=='frozen42' else 'guarded'
    with patch.object(world,'make_world',factory):
        result=original_episode('minigrid',seed,geometry,profile,budget,target,{'guarded':model},babyai=babyai)
    result['policy']=arm
    return result

def evaluate(out,training,repeats=5,seeds=10,budget=110,babyai_seeds=3,bootstrap=900):
    from causaveri_finalval import world
    from causaveri036.models import replay_pretraining
    from causaveri034.eval import paired_summary,aggregate_paired,dump_csv
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if repeats<3 or min(seeds,budget,bootstrap,babyai_seeds)<1:raise ValueError('invalid evaluation protocol')
    protocol={'scope':'new developer-authored procedural rule families; not external independent benchmark',
              'training_data':'immutable 034 intervention history audited in 036',
              'test_rule_families':list(FAMILIES),'repeat_clusters':repeats,
              'test_seeds_per_family_per_repeat':seeds,'budget':budget,
              'test_seed_prefix':370000000,'babyai_seed_prefix':371000000,
              'policy_models':list(POLICIES),'model_learned_scalars':42,
              'heuristic_included':True,'predeclared_before_run':True,
              'public_map_and_start_pose_available_to_all':True,
              'physics_state_or_family_id_available_to_policy':False,
              'identified_scm':False,'external_benchmark_independent':False}
    (out/'PROTOCOL037_NATIVE.json').write_text(json.dumps(protocol,indent=2)+'\n',encoding='utf8')
    models={rep:replay_pretraining(training,rep)[0] for rep in range(repeats)}
    rows=[];baby=[];traces={}
    for rep in range(repeats):
        for ix,fam in enumerate(FAMILIES):
            for i in range(seeds):
                seed=370000000+rep*1000000+ix*30000+i*179
                geom=world.layout(seed,heldout=True)
                profile=world.profile(seed,'paint_original')
                for arm in POLICIES:
                    model=None if arm=='heuristic' else models[rep]['robust42' if arm=='guarded' else arm]
                    result=run_episode(seed,geom,profile,budget,model,arm,fam)
                    trace=result.pop('trace',[])
                    result.update({'repeat':rep,'seed':seed,'family':fam,'domain':'native_minigrid_037'})
                    rows.append(result)
                    if rep==0 and i==0:traces[f'{fam}/{arm}']=trace
        for i in range(babyai_seeds):
            fam=FAMILIES[i%len(FAMILIES)]
            seed=371000000+rep*1000000+i*211
            geom=world.layout(seed,heldout=True)
            profile=world.profile(seed,'paint_original')
            for arm in POLICIES:
                model=None if arm=='heuristic' else models[rep]['robust42' if arm=='guarded' else arm]
                result=run_episode(seed,geom,profile,budget,model,arm,fam,babyai=True)
                result.pop('trace',None)
                result.update({'repeat':rep,'seed':seed,'family':fam,'domain':'modified_native_babyai_037'})
                baby.append(result)
        print(f'[037/NATIVE] repeat {rep+1}/{repeats} completed',flush=True)
    paired=paired_summary(rows,POLICIES,budget)
    bpaired=paired_summary(baby,POLICIES,budget)
    stat=aggregate_paired(paired,FAMILIES,POLICIES,bootstrap)
    baby_stat=aggregate_paired(bpaired,FAMILIES,POLICIES,bootstrap)
    dump_csv(out/'NATIVE037_EPISODES.csv',rows)
    dump_csv(out/'NATIVE037_PAIRED.csv',paired)
    dump_csv(out/'BABYAI037_EPISODES.csv',baby)
    dump_csv(out/'BABYAI037_PAIRED.csv',bpaired)
    (out/'SAMPLE_TRACES037.json').write_text(json.dumps(traces,indent=2)+'\n')
    status={'completed':True,'native_policy_episodes':len(rows),
        'native_paired_settings':len(paired),'babyai_policy_episodes':len(baby),
        'new_procedural_rule_families':list(FAMILIES),'matched_42_scalar_models':True,
        'equal_functional_capacity_or_compute':False,
        'developer_created_mechanisms':True,'independent_external_benchmark':False,
        'native_verifier_violations':sum(int(r['native_verifier_violations']) for r in rows+baby),
        'stats':stat,'babyai_stats':baby_stat,
        'policy_summary':{p:{'episodes':sum(r['policy']==p for r in rows),
            'success_rate':mean(r['success'] for r in rows if r['policy']==p),
            'mean_actions':mean(r['steps'] for r in rows if r['policy']==p)} for p in POLICIES}}
    (out/'NATIVE037_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
    lines=['# Research 037: procedural challenge on native MiniGrid','',
        f'- Native episodes {len(rows)}; modified BabyAI episodes {len(baby)}.',
        '- Mechanism programs and parameters are withheld from each model, but are **developer-created**, not external independent.',
        '- Identical immutable training-feedback histories; scalar-count matched 42 vs 42 but not identical function classes.',
        '- Map/initial pose remain known; not image-only navigation.',
        '', '| Mixture minus comparator | Penalized cost delta | 95% exploratory CI |', '|---|---:|---|']
    for comp,item in stat['comparisons'].items():
        met=item['cost_delta'];lines.append(f'| {comp} | {met["mean"]:+.4f} | {met["repeat_cluster_ci95"]} |')
    lines+=['','Scientific conclusions must include heuristic outcome, verification, and external benchmark limitation.']
    (out/'NATIVE037_REPORT.md').write_text('\n'.join(lines)+'\n')
    return status
