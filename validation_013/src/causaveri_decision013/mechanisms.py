"""Transparent finite-horizon route mechanism sandbox (NOT native MiniGrid).

Every policy sees the SAME generated public decision contexts. Hidden regimes,
mechanism parameters and paired exogenous draws are inaccessible through the
public observation. Each gate must be traversed via a short, long or safe path.
A failed risky traversal incurs a deterministic emergency-bypass penalty.

The exogenous draws are keyed by (seed, gate_index, route), so different
policies share potential outcomes even when their histories/actions differ.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import random

MATERIALS = ('steel','wood','glass')
PAINTS = ('red','blue','gray')
FAMILIES = ('paint_flip_only','short_jam','long_jam','load_penalty')
ACTIONS = ('short','long','safe')
COST_SUCCESS = {'short':2, 'long':4, 'safe':6}
COST_FAILURE = {'short':10, 'long':8, 'safe':6}


def stable_u(*parts) -> float:
    key='|'.join(str(p) for p in parts).encode('utf-8')
    return int.from_bytes(hashlib.sha256(key).digest()[:8],'big') / 2**64


def mechanics_probability(action, material, load, mode='normal') -> float:
    if action=='safe':return 1.0
    if action not in ('short','long'): raise ValueError('Unknown route')
    if material not in MATERIALS or load not in ('low','high'):
        raise ValueError('Invalid causal context')
    table={'short':{'steel':0.90,'wood':0.32,'glass':0.66},
           'long':{'steel':0.68,'wood':0.88,'glass':0.52}}
    prob=table[action][material]-(0.14 if load=='high' else 0.0)
    if mode=='short_jam' and action=='short' and material in ('steel','glass'):
        prob-=0.67
    elif mode=='long_jam' and action=='long' and material in ('wood','steel'):
        prob-=0.68
    elif mode=='load_penalty' and load=='high':
        prob-=0.52
    elif mode not in ('normal','short_jam','long_jam','load_penalty'):
        raise ValueError('Unknown mechanism')
    return max(0.03,min(0.97,prob))


def sample_paint(rng, material, reverse=False, independent=False):
    if independent:return rng.choice(PAINTS)
    ix=MATERIALS.index(material)
    if reverse: ix=(ix+1)%3
    return PAINTS[ix] if rng.random()<0.94 else rng.choice(PAINTS)


@dataclass(frozen=True)
class RouteGate:
    index:int
    load:str
    short_material:str
    long_material:str
    short_paint:str
    long_paint:str
    # No true probability or regime exposed to policies.

    def public(self):
        return {'index':self.index, 'load':self.load,
                'short':{'material':self.short_material,'paint':self.short_paint},
                'long':{'material':self.long_material,'paint':self.long_paint},
                'safe':{'known_cost':6}}

    def context(self, action):
        return {'route':action,'material':getattr(self,action+'_material'),
                'load':self.load,'paint':getattr(self,action+'_paint')}


class RouteWorld:
    def __init__(self, seed, family, budget=40, n_gates=8, switch_at=4):
        if family not in FAMILIES and family!='normal':raise ValueError('Unknown family')
        if not 0<switch_at<n_gates:raise ValueError('Invalid switch')
        self.seed=int(seed);self.family=family;self.budget=int(budget)
        self.n_gates=int(n_gates);self.switch_at=int(switch_at)
        self.index=0;self.cost=0;self.history=[]
        rng=random.Random(self.seed)
        self.gates=[]
        for i in range(n_gates):
            sm=rng.choice(MATERIALS); lm=rng.choice(MATERIALS)
            load=rng.choice(('low','high'))
            reverse=i>=switch_at and family!='normal'
            self.gates.append(RouteGate(i,load,sm,lm,
                         sample_paint(rng,sm,reverse=reverse),
                         sample_paint(rng,lm,reverse=reverse)))

    def _mode(self, index):
        if index<self.switch_at or self.family in ('normal','paint_flip_only'):
            return 'normal'
        return self.family

    def public_observation(self):
        if self.index>=self.n_gates:return None
        return {**self.gates[self.index].public(),
                'remaining_budget':self.budget-self.cost,
                'remaining_gates':self.n_gates-self.index}

    def counterfactual(self, action, gate_index=None):
        """Oracle/evaluation only. NEVER pass output to nonoracle policy."""
        i=self.index if gate_index is None else gate_index
        if action=='safe':return {'success':True,'cost':6,'p_true':1.0}
        if action not in ('short','long'):raise ValueError('Unknown action')
        gate=self.gates[i]
        context=gate.context(action)
        p=mechanics_probability(action,context['material'],context['load'],self._mode(i))
        ok=stable_u('route013',self.seed,i,action)<p
        return {'success':bool(ok),'cost':COST_SUCCESS[action] if ok else COST_FAILURE[action],
                'p_true':p}

    def step(self,action):
        if self.index>=self.n_gates:raise RuntimeError('Episode already done')
        if action not in ACTIONS:raise ValueError('Unknown action')
        outcome=self.counterfactual(action)
        self.cost+=outcome['cost']
        self.history.append({'gate':self.index,'action':action,'success':int(outcome['success']),
                             'cost':outcome['cost'],'total_cost':self.cost})
        self.index+=1
        return {'action':action,'success':int(outcome['success']),'cost':outcome['cost'],
                'total_cost':self.cost,'done':self.index>=self.n_gates,
                'budget_exceeded':self.cost>self.budget}

    def result(self):
        if self.index!=self.n_gates:raise RuntimeError('Episode not finished')
        return {'completed':int(self.cost<=self.budget),'total_cost':self.cost,
                'budget':self.budget,'gates':self.n_gates}
