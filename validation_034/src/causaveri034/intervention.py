"""Paired native physical interventions on public action timing.

This identifies effects of a controlled action schedule IN THIS SIMULATOR, not
an independently learned structural causal graph or latent-confounder model.
"""
from __future__ import annotations
from pathlib import Path
import json
from statistics import mean
from collections import defaultdict
from .eval import randomization_interval,dump_csv


def run_wait_intervention(world,odometry,recognize,seed,geom,phys,budget,gate,wait_steps):
    w=world.make_world('minigrid',seed,geom,phys,budget,False,False)
    pos=geom.start
    try:
        try:actions=geom.path(pos,geom.stance[gate],set())
        except RuntimeError:return None
        for action in actions:
            if w.done:return None
            w.step(action);pos=odometry(pos,action,geom,set())
        for _ in range(wait_steps):
            if w.done:return None
            w.step(6)
        if w.done:return None
        a=w.public_front()
        b=w.step(5)
        if not w.verify():raise RuntimeError('door identity verifier violation during intervention')
        return int(bool(recognize(a,b)))
    finally:w.close()


def run_interventions(out,repeats=5,seeds=10,budget=110):
    from causaveri_finalval import world
    from causaveri_finalval.agents import odometry,opened_by_observation
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for rep in range(repeats):
        for family in ('shift_clock','ood_cooldown','ood_stochastic'):
            if family not in world.FAMILIES:continue
            for i in range(seeds):
                seed=98500000+rep*200000+('shift_clock','ood_cooldown','ood_stochastic').index(family)*5000+i*127
                geom=world.layout(seed,heldout=True);phys=world.profile(seed,family)
                gate='short' if i%2==0 else 'detour'
                a=run_wait_intervention(world,odometry,opened_by_observation,seed,geom,phys,budget,gate,0)
                b=run_wait_intervention(world,odometry,opened_by_observation,seed,geom,phys,budget,gate,4)
                if a is None or b is None:continue
                rows.append({'repeat':rep,'family':family,'seed':seed,'gate':gate,
                             'outcome_no_wait':a,'outcome_wait_4':b,'controlled_diff':b-a})
    dump_csv(out/'CONTROLLED_INTERVENTIONS034.csv',rows)
    by_rep=defaultdict(list)
    for r in rows:by_rep[r['repeat']].append(r['controlled_diff'])
    if len(by_rep)>=3:
        ci=randomization_interval([mean(v) for _,v in sorted(by_rep.items())],draws=600)
    else:ci=None
    status={'completed':bool(rows),'n_matched_interventions':len(rows),
            'mean_wait_minus_no_wait':mean(x['controlled_diff'] for x in rows) if rows else None,
            'repeat_cluster_ci95':ci,
            'controlled_schedule_effect_in_simulator':True,
            'identified_full_structural_causal_model':False,
            'randomized_holdout_split':'newly declared fixed seed space; both schedules run per matched seed',
            'interpretation':'Paired potential outcomes in controlled simulator, not latent causal discovery.'}
    (out/'INTERVENTION034_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf8')
    return status
