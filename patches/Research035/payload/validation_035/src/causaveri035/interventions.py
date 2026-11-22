"""Second-probe controlled action schedules with discriminating positive controls."""
from __future__ import annotations
import json
from pathlib import Path
from statistics import mean
from collections import defaultdict
from unittest.mock import patch
from .mechanisms import GateOverlay,MECHANISMS
from .science import intervention_success
from causaveri034.eval import dump_csv,randomization_interval


def second_probe(world,odometry,recognize,seed,geom,base,budget,gate,family,wait_steps):
    original=world.make_world
    def factory(*args,**kwargs):return GateOverlay(original(*args,**kwargs),geom,family)
    with patch.object(world,'make_world',factory):
        w=world.make_world('minigrid',seed,geom,base,budget,False,False)
        pos=geom.start
        try:
            try:actions=geom.path(pos,geom.stance[gate],set())
            except RuntimeError:return None
            for action in actions:
                if w.done:return None
                w.step(action);pos=odometry(pos,action,geom,set())
            before=w.public_front();after=w.step(5)
            if recognize(before,after):
                raise RuntimeError('first toggle must be blocked in new mechanism; physics not installed')
            for _ in range(wait_steps):
                if w.done:return None
                w.step(6)
            if w.done:return None
            before=w.public_front();after=w.step(5)
            if not w.verify():raise RuntimeError('native verifier failure during intervention')
            return int(bool(recognize(before,after)))
        finally:w.close()


def run(out,repeats=5,seeds=10,budget=110,draws=700):
    from causaveri_finalval import world
    from causaveri_finalval.agents import odometry,opened_by_observation
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rows=[];families=defaultdict(list)
    for rep in range(repeats):
        for k,family in enumerate(MECHANISMS):
            for j in range(seeds):
                seed=351500000+rep*600000+k*20000+j*211
                geom=world.layout(seed,heldout=True)
                base=world.profile(seed,'paint_original')
                gate='short' if j%2==0 else 'detour'
                x=second_probe(world,odometry,opened_by_observation,seed,geom,base,budget,gate,family,0)
                y=second_probe(world,odometry,opened_by_observation,seed,geom,base,budget,gate,family,4)
                if x is None or y is None:continue
                d=y-x
                families[family].append(d)
                rows.append({'repeat':rep,'seed':seed,'family':family,'gate':gate,
                             'no_wait_second_probe':x,'wait4_second_probe':y,'wait_effect':d})
    dump_csv(out/'CONTROLLED_SECOND_PROBE035.csv',rows)
    grouped=defaultdict(list)
    for r in rows:grouped[r['repeat']].append(r['wait_effect'])
    ci=randomization_interval([mean(v) for _,v in sorted(grouped.items())],draws) if len(grouped)>=3 else None
    status={'completed':bool(rows),'families':list(MECHANISMS),'n_pairs':len(rows),
            'n_pairs_by_family':{k:len(v) for k,v in families.items()},
            'mean_wait4_minus_no_wait':round(mean(r['wait_effect'] for r in rows),6) if rows else None,
            'exploratory_cluster_ci95':ci,
            'positive_and_negative_control_pass':intervention_success(families),
            'actual_controlled_effect_observed':any(v for d in families.values() for v in d),
            'identified_structural_causal_model':False,
            'interpretation':'Randomized-seed paired potential outcomes in engineered native MiniGrid action gating; not latent discovery.'}
    (out/'INTERVENTIONS035_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
    return status
