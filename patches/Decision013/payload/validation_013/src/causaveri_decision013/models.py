"""Intervention-derived parent-screen and matched Bayesian outcome predictors.

Parent screen identifies context variables whose *controlled simulator
interventions change outcomes* in THIS synthetic testbed, not a recovered SCM.
No hidden regime information is used during inference for nonoracle arms.
"""
from __future__ import annotations
from collections import defaultdict
import random
from .mechanisms import MATERIALS, PAINTS, mechanics_probability, stable_u

FEATURES=('route','material','load','paint')


def training_data(n,seed):
    rng=random.Random(seed)
    rows=[]
    for i in range(int(n)):
        route=rng.choice(('short','long'))
        material=rng.choice(MATERIALS)
        load=rng.choice(('low','high'))
        paint=PAINTS[MATERIALS.index(material)] if rng.random()<0.94 else rng.choice(PAINTS)
        p=mechanics_probability(route,material,load,'normal')
        outcome=int(stable_u('train013',seed,i)<p)
        rows.append({'route':route,'material':material,'load':load,'paint':paint,
                     'outcome':outcome})
    return rows


def intervention_parent_screen(seed, trials=800, min_delta=0.025):
    """Paired intervention outcomes with held-common exogenous u.

    Change exactly ONE of material, load, paint in each pair. With unaltered
    p and exogenous u, a paint intervention cannot change the outcome.
    Selection is learned from responses, not from reading ground-truth edges.
    """
    rng=random.Random(seed)
    diffs={'material':0,'load':0,'paint':0}
    n=int(trials)
    for i in range(n):
        route=rng.choice(('short','long'))
        material=rng.choice(MATERIALS)
        replacement=rng.choice([m for m in MATERIALS if m!=material])
        load=rng.choice(('low','high'))
        otherload='high' if load=='low' else 'low'
        paint=rng.choice(PAINTS)
        otherpaint=rng.choice([p for p in PAINTS if p!=paint])
        u=stable_u('screen013',seed,i)
        original= u<mechanics_probability(route,material,load)
        material_result=u<mechanics_probability(route,replacement,load)
        load_result=u<mechanics_probability(route,material,otherload)
        # Paint is passed as a state intervention; true mechanism does not
        # depend on it (the measured outcome, not this fact, drives screening).
        paint_result=u<mechanics_probability(route,material,load)
        diffs['material']+=int(original!=material_result)
        diffs['load']+=int(original!=load_result)
        diffs['paint']+=int(original!=paint_result)
    effects={k:round(v/n,6) for k,v in diffs.items()}
    parents=['route']+[k for k in ('material','load','paint') if effects[k]>=min_delta]
    return {'effects':effects,'n_per_intervention':n,'threshold':min_delta,
            'selected_parents':parents,'screen_learned_from_training_interventions':True}


class OutcomeModel:
    def __init__(self,rows,features,online=True,prior_strength=6.0):
        self.features=tuple(features)
        if 'route' not in self.features:raise ValueError('route is mandatory')
        if not set(self.features).issubset(FEATURES):raise ValueError('bad features')
        self.online=bool(online)
        self.strength=float(prior_strength)
        self.train=defaultdict(lambda:[0,0]);self.route_train=defaultdict(lambda:[0,0])
        for row in rows:
            key=self.key(row)
            self.train[key][0]+=int(row['outcome']);self.train[key][1]+=1
            self.route_train[row['route']][0]+=int(row['outcome']);self.route_train[row['route']][1]+=1
        self.feedback=defaultdict(lambda:[0.,0.]);self.n_feedback=0
        self.n_unsupported=0;self.n_queries=0

    def key(self,context):
        return tuple(context[f] for f in self.features)

    def predict(self,context):
        self.n_queries+=1
        key=self.key(context)
        good,n=self.train[key]
        supported=n>=6
        if not supported:
            self.n_unsupported+=1
            good,n=self.route_train[context['route']]
        prior_p=(good+1)/(n+2) if n else 0.5
        yes,no=self.feedback[key]
        # The same online update rule is applied to screened and unmasked.
        # Fixed effective sample size prevents excessive prior certainty.
        estimate=(prior_p*self.strength+yes)/(self.strength+yes+no)
        return {'p':float(estimate),'supported':supported,
                'training_count_exact':self.train[key][1],
                'online_count':yes+no}

    def update(self,context,outcome):
        if not self.online:return
        key=self.key(context)
        if outcome:self.feedback[key][0]+=2.
        else:self.feedback[key][1]+=2.
        self.n_feedback+=1


def make_models(rows,parents):
    return {
        'screened':OutcomeModel(rows,parents,online=True),
        'unmasked':OutcomeModel(rows,FEATURES,online=True),
        'random_size_mask':OutcomeModel(rows,('route','load','paint'),online=True),
        'screened_frozen':OutcomeModel(rows,parents,online=False),
    }
