"""One locked additional seed replication; no redesigned rules or retraining.

The mechanisms are still developer authored and the agents retain a public map.
"""
from pathlib import Path
from statistics import mean
from .evidence import store
from .stats import sensitivity

SEED_PREFIX=380000000
BABY_PREFIX=381000000

def evaluate(out,root,repeats=5,seeds=10,budget=110,babyai_seeds=3,bootstrap=2000):
    from causaveri036.main import reference
    from causaveri036.models import replay_pretraining
    from causaveri037.native import POLICIES,run_episode
    from causaveri037.physics import FAMILIES
    from causaveri_finalval import world
    from causaveri034.eval import dump_csv,paired_summary,aggregate_paired
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if repeats<3 or min(seeds,budget,babyai_seeds,bootstrap)<1:raise ValueError('Invalid locked protocol')
    training,_=reference(root)
    models={r:replay_pretraining(training,r)[0] for r in range(repeats)}
    rows=[];baby=[];samples={}
    protocol={'predeclared_seed_prefix':SEED_PREFIX,'babyai_prefix':BABY_PREFIX,
             'rule_families':list(FAMILIES),'developer_authored_rules':True,
             'replication_only_not_external_independence':True,
             'same_immutable_training_history':True,'matched_number_of_learned_scalars':42,
             'fully_matched_neural_compute':False,'known_public_map_and_start_pose':True,
             'repeats':repeats,'seeds_per_family':seeds,'budget':budget,
             'babyai_seeds_per_repeat':babyai_seeds,'arms':list(POLICIES),
             'negative_findings_are_preserved':True}
    store(out/'LOCKED_PROTOCOL038.json',protocol)
    for rep in range(repeats):
        for ix,family in enumerate(FAMILIES):
            for i in range(seeds):
                seed=SEED_PREFIX+rep*1000000+ix*30000+i*179
                geom=world.layout(seed,heldout=True)
                profile=world.profile(seed,'paint_original')
                for arm in POLICIES:
                    model=None if arm=='heuristic' else models[rep]['robust42' if arm=='guarded' else arm]
                    r=run_episode(seed,geom,profile,budget,model,arm,family)
                    trace=r.pop('trace',[])
                    r.update({'repeat':rep,'family':family,'seed':seed,'domain':'native_038_replication'})
                    rows.append(r)
                    if rep==0 and i==0:samples[f'{family}/{arm}']=trace
        for i in range(babyai_seeds):
            family=FAMILIES[i%len(FAMILIES)]
            seed=BABY_PREFIX+rep*1000000+i*211
            geom=world.layout(seed,heldout=True)
            profile=world.profile(seed,'paint_original')
            for arm in POLICIES:
                model=None if arm=='heuristic' else models[rep]['robust42' if arm=='guarded' else arm]
                r=run_episode(seed,geom,profile,budget,model,arm,family,babyai=True)
                r.pop('trace',None)
                r.update({'repeat':rep,'family':family,'seed':seed,'domain':'modified_babyai_038'})
                baby.append(r)
        print(f'[038/NATIVE] locked repeat {rep+1}/{repeats} complete',flush=True)
    paired=paired_summary(rows,POLICIES,budget)
    bpaired=paired_summary(baby,POLICIES,budget)
    stats=aggregate_paired(paired,FAMILIES,POLICIES,bootstrap)
    robustness=sensitivity(rows,('generic42','neural42','heuristic'),budget,bootstrap)
    for name,content in [('NATIVE038_EPISODES.csv',rows),('NATIVE038_PAIRED.csv',paired),
                         ('BABYAI038_EPISODES.csv',baby),('BABYAI038_PAIRED.csv',bpaired)]:
        dump_csv(out/name,content)
    store(out/'NATIVE038_ROBUSTNESS.json',robustness)
    store(out/'NATIVE038_SAMPLES.json',samples)
    result={'completed':True,'native_policy_episodes':len(rows),'native_paired_settings':len(paired),
            'babyai_policy_episodes':len(baby),'developer_authored_mechanisms':True,
            'independent_mechanism_design':False,
            'native_verifier_violations':sum(int(x.get('native_verifier_violations',0)) for x in rows+baby),
            'stats':stats,
            'policy_summary':{p:{'success_rate':mean(int(r['success']) for r in rows if r['policy']==p),
                                 'mean_actions':mean(int(r['steps']) for r in rows if r['policy']==p)}
                              for p in POLICIES},
            'robustness':robustness,
            'babyai_stats':aggregate_paired(bpaired,FAMILIES,POLICIES,bootstrap)}
    store(out/'NATIVE038_STATUS.json',result)
    return result
