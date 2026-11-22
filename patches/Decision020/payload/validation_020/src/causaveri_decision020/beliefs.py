"""Capacity-count matched but structurally distinct models, with identical online records.

Structured prior: three explicit falsifiable hypotheses per gate (free,
failed-attempt count, elapsed-time release). Not causal discovery or a fitted SCM.
Generic prior: three logistic-history coefficients per gate; same public inputs
and online feedback budget. Equal six active scalars, NOT equal expressiveness.
"""
from __future__ import annotations
import math
from collections import defaultdict

GATES=('short','detour')

def clip(p):return min(.995,max(.005,float(p)))
def logistic(x):return 1/(1+math.exp(-max(-25,min(25,x))))

class StructuredBelief:
    def __init__(self,rate=.55,frozen=False):
        self.rate=rate;self.frozen=frozen
        self.logits={g:[math.log(.5),math.log(.25),math.log(.25)] for g in GATES}
        self.updates=0
    @property
    def parameters(self):return 6
    def posterior(self,g):
        x=self.logits[g];z=max(x);v=[math.exp(a-z) for a in x]
        return tuple(a/sum(v) for a in v)
    def hypotheses(self,attempt_before,elapsed):
        elapsed=max(0,elapsed or 0)
        return (.98, .98 if attempt_before>=3 else .02,
                .98 if attempt_before>0 and elapsed>=4 else .02)
    def predict(self,g,attempt_before,elapsed):
        return clip(sum(w*v for w,v in zip(self.posterior(g),self.hypotheses(attempt_before,elapsed))))
    def update(self,g,attempt_before,elapsed,opened):
        if self.frozen:return
        for j,p in enumerate(self.hypotheses(attempt_before,elapsed)):
            evidence=p if opened else 1-p
            self.logits[g][j]+=self.rate*math.log(max(.005,evidence))
        self.updates+=1
    def time_hypothesis(self,g):return self.posterior(g)[2]
    def expected_gate_actions(self,g,attempt_before,elapsed):
        t=max(0,elapsed or 0)
        return sum(w*n for w,n in zip(self.posterior(g),
                     (1,max(1,4-attempt_before),max(1,5-t) if attempt_before>0 else 6)))

class GenericHistoryBelief:
    def __init__(self,rate=.55,frozen=False):
        self.rate=rate;self.frozen=frozen
        self.weights={g:[0.,0.,0.] for g in GATES}
        self.updates=0
    @property
    def parameters(self):return 6
    @staticmethod
    def features(attempt_before,elapsed):
        return (1.,min(6,attempt_before)/3.,min(10,max(0,elapsed or 0))/5.)
    def predict(self,g,attempt_before,elapsed):
        return clip(logistic(sum(w*f for w,f in zip(self.weights[g],self.features(attempt_before,elapsed)))))
    def update(self,g,attempt_before,elapsed,opened):
        if self.frozen:return
        p=self.predict(g,attempt_before,elapsed)
        for j,f in enumerate(self.features(attempt_before,elapsed)):
            self.weights[g][j]=max(-10.,min(10.,self.weights[g][j]+self.rate*(opened-p)*f))
        self.updates+=1
    def time_hypothesis(self,g):return 0.
    def expected_gate_actions(self,g,attempt_before,elapsed):
        # Stationary hazard estimate. Model may use history features, but does
        # not encode explicit attempt-vs-clock counterfactual transitions.
        return min(30.,1/max(.04,self.predict(g,attempt_before,elapsed)))

class FixedHeuristic:
    parameters=0
    updates=0
    def update(self,*args):pass

class Oracle:
    parameters=0
    updates=0
    def update(self,*args):pass

def make_model(policy,rate):
    if policy=='structured':return StructuredBelief(rate)
    if policy=='generic':return GenericHistoryBelief(rate)
    if policy=='structured_frozen':return StructuredBelief(rate,frozen=True)
    if policy=='generic_frozen':return GenericHistoryBelief(rate,frozen=True)
    if policy=='retry_heuristic':return FixedHeuristic()
    if policy=='oracle':return Oracle()
    raise ValueError(policy)
