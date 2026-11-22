"""Defensible, mechanically grounded evidence gates. Never self-certify provenance."""

def _win(native,arm):
    try:
        c=native['stats']['comparisons'][arm]['cost_delta']['repeat_cluster_ci95']
        return native['completed'] and isinstance(c,(tuple,list)) and len(c)==2 and c[1]<0
    except (KeyError,IndexError,TypeError):return False

def assess(native,visual,external,fairness):
    """Independent external provenance and a published PPO are NEVER auto-certified."""
    native=native or {};visual=visual or {};external=external or {};fairness=fairness or {}
    gates={
       'computational_native_completed':bool(native.get('completed')),
       'better_than_generic42_repeat_CI':_win(native,'generic42'),
       'better_than_simple_heuristic_repeat_CI':_win(native,'heuristic'),
       'better_than_frozen_repeat_CI':_win(native,'frozen42'),
       'no_native_verifier_violations':native.get('native_verifier_violations')==0 if native.get('completed') else False,
       'qwen_only_autonomy_observed':bool(visual.get('qwen_only_successes',0)>0),
       'qwen_unlock_reliable':False, # no extensive preregistered independent reliability demonstration
       'external_camera_verified':False, # requires external human provenance review
       'externally_independent_mechanism_design':False, # only developer-designed rule families evaluated
       'formal_unknown_SCM_identified':False,
       'published_ppo_information_and_compute_matched':False,
    }
    gates['internal_planning_gate']=all(gates[k] for k in (
       'computational_native_completed','better_than_generic42_repeat_CI',
       'better_than_simple_heuristic_repeat_CI','better_than_frozen_repeat_CI',
       'no_native_verifier_violations'))
    gates['full_original_objectives_supported']=all(v for k,v in gates.items() if k!='internal_planning_gate')
    gates['any_remaining_external_evidence']=not gates['external_camera_verified'] or not gates['published_ppo_information_and_compute_matched']
    return gates
