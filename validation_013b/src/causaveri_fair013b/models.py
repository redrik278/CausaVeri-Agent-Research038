"""Support-matched hierarchical beta models for the Patch 013 route sandbox.

Crucial repair: all arms pool the same route/material/load training counts.
The unmasked arm *adds* a smoothed paint conditional instead of falling back
all the way to route when a rare paint/material combination is encountered.
We do NOT claim these models have equal parameter count or identify an SCM.
"""
from __future__ import annotations
from collections import defaultdict

BASE=('route','material','load')
FULL=('route','material','load','paint')

class HierarchicalPredictor:
    def __init__(self,rows,include_paint=False,online=True,shrinkage=28.,feedback_weight=2.,prior_strength=6.):
        self.include_paint=bool(include_paint);self.online=bool(online)
        self.shrinkage=float(shrinkage);self.feedback_weight=float(feedback_weight)
        self.prior_strength=float(prior_strength)
        if min(self.shrinkage,self.feedback_weight,self.prior_strength)<=0:raise ValueError('Positive hyperparameters required')
        self.base_train=defaultdict(lambda:[0.,0.]);self.full_train=defaultdict(lambda:[0.,0.])
        for r in rows:
            self.base_train[self.base_key(r)][0]+=float(r['outcome'])
            self.base_train[self.base_key(r)][1]+=1.
            self.full_train[self.full_key(r)][0]+=float(r['outcome'])
            self.full_train[self.full_key(r)][1]+=1.
        self.base_online=defaultdict(lambda:[0.,0.]);self.full_online=defaultdict(lambda:[0.,0.])
        self.n_queries=0;self.n_unsupported=0;self.n_feedback=0
    @staticmethod
    def base_key(d):return tuple(d[x] for x in BASE)
    @staticmethod
    def full_key(d):return tuple(d[x] for x in FULL)
    def predict(self,d):
        self.n_queries+=1
        b=self.base_key(d);f=self.full_key(d)
        yes,n=self.base_train[b];good,count=self.base_online[b]
        base=(yes+1+self.feedback_weight*good)/(n+2+self.feedback_weight*count)
        yfull,nfull=self.full_train[f]
        fgood,fcount=self.full_online[f]
        fine=(yfull+base*self.prior_strength+self.feedback_weight*fgood)/(nfull+self.prior_strength+self.feedback_weight*fcount)
        # The shrinkage coefficient is fixed before evaluating any test episode.
        weight=(nfull+self.feedback_weight*fcount)/(nfull+self.feedback_weight*fcount+self.shrinkage)
        p=base if not self.include_paint else (1-weight)*base+weight*fine
        supported=n>=6
        self.n_unsupported+=not supported
        return {'p':max(0.001,min(0.999,float(p))),'supported':bool(supported),
                'shared_parent_count':int(n),'paint_exact_count':int(nfull),
                'paint_weight':round(weight,6) if self.include_paint else 0.0,
                'feedback_count':int(count)}
    def update(self,d,outcome):
        if not self.online:return
        b=self.base_key(d);f=self.full_key(d)
        self.base_online[b][0]+=int(bool(outcome));self.base_online[b][1]+=1.
        self.full_online[f][0]+=int(bool(outcome));self.full_online[f][1]+=1.
        self.n_feedback+=1
