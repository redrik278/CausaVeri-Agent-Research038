"""Preregistered gates: computational completion != research superiority."""
from __future__ import annotations
from statistics import mean
from random import Random

def repeat_cluster_interval(by_repeat,draws=1200,seed=37001):
    if len(by_repeat)<3:raise ValueError('at least three independent training repeats required')
    values=[mean(v) for v in by_repeat.values() if v]
    if len(values)!=len(by_repeat):raise ValueError('empty independent repeat')
    r=Random(seed)
    x=sorted(mean(r.choices(values,k=len(values))) for _ in range(draws))
    return [round(x[int(.025*(len(x)-1))],6),round(x[int(.975*(len(x)-1))],6)]

def decide(cost_ci,qwen_only,external_independent,fair_published_ppo,identified_scm=False,external_mechanisms=False):
    def win(name):
        ci=cost_ci.get(name)
        return isinstance(ci,(list,tuple)) and len(ci)==2 and ci[1]<0
    flags={'better_than_capacity_count_matched_generic':win('generic42'),
           'better_than_simple_heuristic':win('heuristic'),
           'better_than_frozen':win('frozen42'),
           'qwen_only_autonomy_demonstrated':bool(qwen_only),
           'external_image_provenance_independently_verified':bool(external_independent),
           'published_ppo_observation_and_budget_fair':bool(fair_published_ppo),
           'structural_causal_model_identified':bool(identified_scm),
           'externally_independent_mechanisms':bool(external_mechanisms)}
    flags['better_than_both_generic_and_heuristic']=flags['better_than_capacity_count_matched_generic'] and flags['better_than_simple_heuristic']
    flags['all_supported']=all(flags.values())
    return flags
