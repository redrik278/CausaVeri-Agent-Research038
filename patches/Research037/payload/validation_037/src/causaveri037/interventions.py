"""Actual cloned-world randomized delayed-vs-immediate gate intervention.

The positive effect for cooldown_hazard is *engineered physics*, not identified
from an unknown data-generating process. Cross-probe is the negative control.
"""
from __future__ import annotations
import json
from pathlib import Path
from statistics import mean


def _one(seed,family,wait,budget=100):
    from causaveri_finalval import world
    from causaveri_finalval.agents import odometry,opened_by_observation
    from .physics import NewChallengeKernel
    geom=world.layout(seed,heldout=True)
    w=NewChallengeKernel(world.make_world('minigrid',seed,geom,
                          world.profile(seed,'paint_original'),budget,False),geom,family,seed)
    pos=geom.start;opened=set()
    try:
        for action in geom.path(pos,geom.stance['short'],opened):
            if w.done:raise RuntimeError('episode ended before intervention')
            w.step(action);pos=odometry(pos,action,geom,opened)
        if pos!=geom.stance['short']:raise RuntimeError('failed to reach first gate')
        before=w.public_front();after=w.step(5)
        if opened_by_observation(before,after):raise RuntimeError('first probe unexpectedly opened (protocol invalid)')
        for _ in range(wait):
            if w.done:raise RuntimeError('episode ended during randomized waiting')
            w.step(6)
        before=w.public_front();after=w.step(5)
        result=int(opened_by_observation(before,after))
        if not w.verify():raise RuntimeError('BabyAI object identity/native verifier failed')
        return {'opened':result,'elapsed_actions':w.steps,'blocked_gate_actions':w._blocked}
    finally:w.close()

def run(out,repeats=5,seeds=8,wait=8):
    from causaveri034.eval import dump_csv
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for rep in range(repeats):
        for i in range(seeds):
            seed=375000000+rep*300000+i*157
            for fam in ('cooldown_hazard','cross_probe'):
                immediate=_one(seed,fam,0)
                delayed=_one(seed,fam,wait)
                rows.append({'repeat':rep,'seed':seed,'mechanism':fam,
                    'immediate_opened':immediate['opened'],
                    'delayed_opened':delayed['opened'],
                    'paired_effect':delayed['opened']-immediate['opened'],
                    'immediate_actions':immediate['elapsed_actions'],
                    'delayed_actions':delayed['elapsed_actions']})
    if not rows:raise ValueError('no intervention observations')
    pos=[r for r in rows if r['mechanism']=='cooldown_hazard']
    neg=[r for r in rows if r['mechanism']=='cross_probe']
    mean_pos=mean(r['paired_effect'] for r in pos)
    mean_neg=mean(r['paired_effect'] for r in neg)
    dump_csv(out/'CONTROLLED_INTERVENTIONS037.csv',rows)
    status={'completed':True,'native_intervention_pairs':len(rows),
            'positive_control_mean_effect':mean_pos,
            'negative_control_mean_effect':mean_neg,
            'positive_control_effect_detected':mean_pos>0,
            'negative_control_unchanged':mean_neg==0,
            'true_randomized_treatment_assignment':False,
            'matched_seed_clone_comparison':True,
            'mechanism_engineered_by_developer':True,
            'independent_scm_identification':False,
            'treatment':'wait N native steps after initial failed toggle, then retry'}
    (out/'INTERVENTION037_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
    lines=['# Research 037 — Controlled real MiniGrid intervention','',
           f'- Total paired settings: **{len(rows)}**.',
           f'- Cooldown positive-control effect: **{mean_pos:+.3f}**.',
           f'- Cross-gate negative-control effect: **{mean_neg:+.3f}**.',
           '- These are matched same-seed cloned world comparisons, not randomized treatment assignment in a real population.',
           '- Effects are caused by our own custom physical gate filter and do not identify an unknown SCM.',
           '- Additional waits cost native steps; improvement in door-opening probability is not necessarily improvement in total task cost.']
    (out/'INTERVENTION037_REPORT.md').write_text('\n'.join(lines)+'\n')
    return status
