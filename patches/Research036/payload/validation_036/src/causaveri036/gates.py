"""Predeclared honest scientific gates. No discovery certified by code execution."""
from __future__ import annotations
from statistics import mean
import random

def cluster_interval(values,draws=1000,seed=36011):
    if len(values)<3:raise ValueError('at least three independent train repeats required')
    if not 100<=draws<=100000:raise ValueError('bootstrap draws must be 100..100000')
    mu=[mean(v) for v in values.values() if v]
    if len(mu)!=len(values):raise ValueError('empty cluster')
    rng=random.Random(seed)
    bootstrap=sorted(mean(rng.choices(mu,k=len(mu))) for _ in range(draws))
    return [round(bootstrap[int(.025*(draws-1))],6),round(bootstrap[int(.975*(draws-1))],6)]

def require_neural_fairness(meta):
    # A multi-seed neural *hazard predictor* is not an end-to-end published PPO.
    return bool(meta.get('same_task') and meta.get('same_observations') and meta.get('same_budget')
       and meta.get('published_algorithm_replication') and meta.get('identical_action_interface')
       and meta.get('independent_seeds') and meta.get('checkpoint_provenance'))

def decide(evidence):
    def negative(ci):return isinstance(ci,(list,tuple)) and len(ci)==2 and ci[1]<0
    flags={
       'stronger_than_equal_scalar_generic':negative(evidence.get('cost_ci')),
       'better_than_frozen':negative(evidence.get('frozen_ci')),
       'fresh_native_mechanisms_executed':bool(evidence.get('native_episodes',0)),
       'qwen_raw_autonomy_demonstrated':bool(evidence.get('qwen_only_success',0)>0),
       'external_image_generalization_verified':bool(evidence.get('external_verified')),
       'published_neural_baseline_truly_matched':bool(evidence.get('neural_fair')),
       'structural_causal_model_identified':bool(evidence.get('identified_scm')),
    }
    return {**flags,'all_supported':all(flags.values())}
