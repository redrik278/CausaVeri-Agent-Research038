"""Conservative paired-block reporting; analysis is descriptive/exploratory.

Independent training repeats, not individual episodes, are the resampling unit
for repeat-cluster uncertainty. Deterministic sub-seeds are not independent
training replicates. No significance claims when CI crosses zero.
"""
from __future__ import annotations
import random
from collections import defaultdict
from statistics import mean


def paired_blocks(rows,policies,budget):
    if not rows or not policies:raise ValueError('need observations and required policies')
    groups=defaultdict(dict)
    for r in rows:
        key=(r['repeat'],r['family'],r['seed'])
        if r['policy'] in groups[key]:raise ValueError('duplicate arm in matched setting')
        groups[key][r['policy']]=r
    result=[]
    for (rep,family,seed),arms in sorted(groups.items()):
        if set(arms)!=set(policies):raise ValueError(f'unmatched arms at {rep}/{family}/{seed}')
        row={'repeat':rep,'family':family,'seed':seed}
        for arm in policies:
            x=arms[arm];row[f'{arm}_cost']=float(x['steps'])+(2*budget if not int(x['success']) else 0)
            row[f'{arm}_steps']=float(x['steps'])
            row[f'{arm}_success']=int(x['success'])
        for comp in ('generic','frozen','heuristic'):
            if comp in arms and 'structured' in arms:
                row[f'cost_delta_{comp}']=row['structured_cost']-row[f'{comp}_cost']
                row[f'success_delta_{comp}']=row['structured_success']-row[f'{comp}_success']
        result.append(row)
    return result


def cluster_interval(rows, field, draws=1000, seed=2026025):
    blocks=defaultdict(list)
    for r in rows:
        if field not in r:raise KeyError(field)
        blocks[r['repeat']].append(float(r[field]))
    if len(blocks)<3:raise ValueError('need >=3 independent training repeats')
    vals=[mean(x) for x in blocks.values()]
    rng=random.Random(seed);sampling=[]
    for _ in range(int(draws)):
        sampling.append(mean(rng.choices(vals,k=len(vals))))
    sampling.sort()
    return [round(sampling[int(.025*(len(sampling)-1))],5),round(sampling[int(.975*(len(sampling)-1))],5)]


def evaluate_gate(metrics,evidence):
    """Not automatic certification: pure, conservative evidence flag."""
    def definitely_positive(ci):return isinstance(ci,list) and len(ci)==2 and ci[0]>0
    def definitely_negative(ci):return isinstance(ci,list) and len(ci)==2 and ci[1]<0
    success=definitely_positive(metrics.get('success_ci'))
    cost=definitely_negative(metrics.get('cost_ci'))
    frozen=definitely_negative(metrics.get('frozen_ci'))
    return {'generalization_better_than_generic':success or cost,
            'online_adaptation_better_than_frozen':frozen,
            'matched_neural':bool(evidence.get('matched_neural')),
            'rgb_autonomy':bool(evidence.get('rgb_autonomy')),
            'all_supported':bool((success or cost) and frozen and evidence.get('matched_neural') and evidence.get('rgb_autonomy'))}
