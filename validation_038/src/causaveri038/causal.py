"""Closed-set interventional signatures; NOT a discovered unknown SCM.

Test actual native cloned-world actions with *locked*, previously defined rules,
without changing the benchmark's mechanics or reading hidden labels for control.
"""
from pathlib import Path
from statistics import mean
from .evidence import store

def evaluate(out,repeats=5,seeds=5):
    from causaveri037.interventions import _one
    from causaveri037.physics import FAMILIES
    from causaveri034.eval import dump_csv
    if repeats<3 or seeds<1:raise ValueError('invalid interventional protocol')
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    waits=(0,4,8)
    rows=[]
    for rep in range(repeats):
        for idx,family in enumerate(FAMILIES):
            for i in range(seeds):
                seed=382000000+rep*1000000+idx*30000+i*157
                outcomes={}
                for wait in waits:
                    r=_one(seed,family,wait,budget=160)
                    outcomes[wait]=int(r['opened'])
                    rows.append({'repeat':rep,'seed':seed,'mechanism':family,
                                 'delay_steps':wait,'second_probe_opened':r['opened'],
                                 'elapsed_actions':r['elapsed_actions'],
                                 'native_blocked_gate_actions':r['blocked_gate_actions']})
                if outcomes[0] not in (0,1):raise ValueError('bad intervention outcome')
        print(f'[038/CAUSAL] repeat {rep+1}/{repeats} complete',flush=True)
    dump_csv(out/'INTERVENTION_FINGERPRINTS038.csv',rows)
    summaries={}
    for family in FAMILIES:
        fam=[r for r in rows if r['mechanism']==family]
        summaries[family]={str(w):{'n':len([r for r in fam if r['delay_steps']==w]),
             'open_rate':mean(r['second_probe_opened'] for r in fam if r['delay_steps']==w)} for w in waits}
    effects={family:round(summaries[family]['8']['open_rate']-summaries[family]['0']['open_rate'],6) for family in FAMILIES}
    status={'completed':True,'native_intervention_trials':len(rows),
        'matched_seed_groups':len(rows)//len(waits),
        'waits':list(waits),'families':list(FAMILIES),'outcomes':summaries,
        'eight_minus_zero_effects':effects,
        'identification_claim':'closed-set intervention response characterization only',
        'formal_unknown_scm_identified':False,
        'developer_known_ground_truth_not_passed_to_policy':True,
        'not_randomized_population_trial':True,
        'candidate_families_developer_authored':True,
        'negative_controls_included':True}
    store(out/'CAUSAL038_STATUS.json',status)
    return status
