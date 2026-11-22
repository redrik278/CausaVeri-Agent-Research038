"""Conservative evidential gates: no inference from successful code execution."""
from __future__ import annotations
from collections import defaultdict

def select_heldout_rows(rows,families):
    allowed=set(families)
    return [r for r in rows if r['family'] in allowed]

def intervention_success(x):
    needed={'refractory_wait','pulse_window','cross_gate_probe'}
    if set(x)!=needed or any(not x[k] for k in needed):return False
    # Must detect and preserve an experimental effect in both controls, and
    # must find no schedule effect in the cross-gate negative-control family.
    return (all(any(v>0 for v in x[k]) for k in ('refractory_wait','pulse_window'))
            and all(v==0 for v in x['cross_gate_probe']))

def scientific_gate(x):
    ci=x.get('native_ci');frozen=x.get('frozen_ci')
    flags={
        'better_than_generic':bool(ci and len(ci)==2 and ci[1]<0),
        'better_than_frozen':bool(frozen and len(frozen)==2 and frozen[1]<0),
        'new_physics_experiment':bool(x.get('novel_family_episodes',0)>0),
        'mechanism_intervention_effect':bool(x.get('mechanism_effect_observed')),
        'visually_integrated':bool(x.get('integrated_rgb')),
        'qwen_only_task_success':bool(x.get('raw_qwen_success',0)>0),
        'external_visual_sources_verified':bool(x.get('external_verified')),
        'published_neural_fully_matched':bool(x.get('neural_matched')),
        'structural_causal_identified':bool(x.get('causal_identified')),
    }
    return {**flags,'all_goals':all(flags.values())}
