"""Matched-capacity intervention outcome learners and clearly labeled references.

Inputs: gate identity, public material, public load; nuisance paint intentionally
excluded for *both* primary arms. Identical initial evidence and update budgets.
Main comparison varies only update locality, not feature count.
"""
from __future__ import annotations
from collections import defaultdict
from math import sqrt,log
import random

GATES=('short','detour')
MATERIALS=('steel','wood','glass')
LOADS=('low','high')
KEYS=tuple((g,m,l) for g in GATES for m in MATERIALS for l in LOADS)


def key(gate, context):
    return gate,context['material'],context['load']


def train_records(n_per_cell, seed):
    """Intervention-balanced, disjoint-seed Bernoulli training observations.

    This deliberately stylized training distribution is NOT claimed to be
    native MiniGrid physics; test outcomes come from actual MiniGrid interactions.
    """
    if n_per_cell < 1: raise ValueError('Need positive examples per cell')
    rng=random.Random(seed)
    data=[]
    for k in KEYS:
        gate,material,load=k
        p=(.56 if gate=='short' else .85)+{'steel':.05,'wood':-.06,'glass':-.10}[material]
        if load=='high':p-=.33 if gate=='short' else .025
        for _ in range(n_per_cell): data.append((k,int(rng.random()<p)))
    return data


class FeedbackModel:
    """12 active intercepts each; both arms see exactly the same records.

    local: feedback updates one gate/material/load cell.
    diffuse: half of update is shared over cells for the same gate.
    Neither variant identifies an SCM.
    """
    def __init__(self, data, variant='local', rate=.4, frozen=False):
        if variant not in ('local','diffuse'):raise ValueError('variant')
        if not 0<rate<=1:raise ValueError('rate')
        self.variant=variant;self.rate=rate;self.frozen=frozen
        self.counts={k:[0,0] for k in KEYS};self.bias={k:0. for k in KEYS}
        for k,v in data:
            if k not in self.counts or v not in (0,1):raise ValueError('training data')
            self.counts[k][0]+=int(v);self.counts[k][1]+=1
        self.updates=0
    @property
    def parameters(self):return len(self.bias)
    def predict(self,k):
        if k not in self.counts:raise ValueError('unsupported key: no silent fallback')
        wins,n=self.counts[k]
        return min(.999,max(.001,(wins+2)/(n+4)+self.bias[k]))
    def update(self,k,y):
        if k not in self.counts or y not in (0,1):raise ValueError('feedback')
        if self.frozen:return
        err=float(y)-self.predict(k)
        if self.variant=='local': weights={k:1.}
        else:
            subset=[q for q in KEYS if q[0]==k[0]]
            weights={q:.5/len(subset) for q in subset}
            weights[k]+=.5
        assert abs(sum(weights.values())-1)<1e-10
        for q,w in weights.items():self.bias[q]=max(-.99,min(.99,self.bias[q]+self.rate*w*err))
        self.updates+=1


class EmpiricalReference:
    """Simple tabular model-based receding-horizon baseline, Dyna-*inspired*.

    Not Sutton's complete Dyna-Q implementation and not published replication.
    """
    def __init__(self,data):
        self.counts={k:[2.,4.] for k in KEYS}
        for k,y in data:self.counts[k][0]+=y;self.counts[k][1]+=1
        self.updates=0
    def predict(self,k):
        a,n=self.counts[k];return a/n
    def update(self,k,y):
        self.counts[k][0]+=y;self.counts[k][1]+=1;self.updates+=1


class UCBReference(EmpiricalReference):
    """Cost-aware confidence bonus inspired by UCB1, not exact UCB1 theorem."""
    def __init__(self,data):super().__init__(data);self.time=1
    def predict(self,k):
        a,n=self.counts[k]
        self.time+=1
        return min(.999,a/n+.35*sqrt(2*log(max(2,self.time))/n))


class ThompsonReference(EmpiricalReference):
    """Beta posterior route sampling inspired by Thompson sampling."""
    def __init__(self,data,seed):super().__init__(data);self.rng=random.Random(seed)
    def predict(self,k):
        a,n=self.counts[k];return min(.999,max(.001,self.rng.betavariate(a,n-a)))


def make_model(policy,data,seed,rate):
    if policy=='local':return FeedbackModel(data,'local',rate)
    if policy=='diffuse':return FeedbackModel(data,'diffuse',rate)
    if policy=='local_frozen':return FeedbackModel(data,'local',rate,True)
    if policy=='model_based_reference':return EmpiricalReference(data)
    if policy=='ucb_style':return UCBReference(data)
    if policy=='thompson_style':return ThompsonReference(data,seed)
    if policy in ('shortest','oracle'):return None
    raise ValueError(policy)
