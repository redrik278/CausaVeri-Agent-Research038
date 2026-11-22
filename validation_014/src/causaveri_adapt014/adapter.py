"""Transparent fixed-capacity adaptive Bernoulli models.

Each comparison uses identical keys, training counts, initialization, update
budget and number of free parameters. The experimental variable is how much
one observed outcome updates other *related* mechanism cells. This is an
intervention-structured inductive bias, not identification of a causal graph.
"""
from collections import defaultdict
from math import isfinite

ROUTES=('short','long')
MATERIALS=('steel','wood','glass')
LOADS=('low','high')
ROUTE_CELLS=tuple((r,m,l) for r in ROUTES for m in MATERIALS for l in LOADS)
DOOR_STATES=(0,1,2)
CARRY_STATES=(0,1)
DOOR_CELLS=tuple((s,c) for s in DOOR_STATES for c in CARRY_STATES)


def route_key(d):
    return (d['route'],d['material'],d['load'])


def babyai_key(door_state, carrying_key):
    return (int(door_state),int(bool(carrying_key)))


class EqualCapacityAdapter:
    """Tabular intercept per cell; same active number of parameters for both arms.

    local: all evidence assigned to exact intervention-relevant cell.
    diffuse: 50% exact cell, 50% uniformly over comparable cells sharing the
             first feature. Updates are normalized to identical total mass.
    frozen: same probabilities, no online feedback.

    Training data: (context_tuple, binary outcome). No simulator hidden mode.
    Both models use the *same* training records. The fixed 2/2 pseudocount
    smoothing and update rate are common, chosen before evaluation.
    """
    def __init__(self, keys, training=(), kind='local', online=True, rate=0.38, prior=4.):
        if kind not in ('local','diffuse'):raise ValueError('kind')
        if not keys or len(set(keys))!=len(keys):raise ValueError('unique nonempty keys required')
        if rate<=0 or rate>1 or prior<=0:raise ValueError('invalid hyperparameter')
        self.keys=tuple(keys);self.kind=kind;self.online=bool(online)
        self.rate=float(rate);self.prior=float(prior)
        self.counts={k:[0.,0.] for k in self.keys}
        for k,y in training:
            if k not in self.counts:raise ValueError(f'Unknown training context {k}')
            if int(y) not in (0,1) or float(y)!=int(y):raise ValueError('non-binary outcome')
            self.counts[k][0]+=float(y);self.counts[k][1]+=1.
        self.delta={k:0. for k in self.keys}
        self.updates=0;self.predictions=0

    @property
    def n_parameters(self):return len(self.delta)

    def predict(self,key):
        if key not in self.counts:raise ValueError(f'unseen key {key}; no fallback permitted')
        self.predictions+=1
        wins,n=self.counts[key]
        base=(wins+self.prior*0.5)/(n+self.prior)
        p=base+self.delta[key]
        return max(.001,min(.999,p))

    def update(self,key,outcome):
        if key not in self.counts:raise ValueError(f'Unknown feedback context {key}')
        if outcome not in (0,1,False,True):raise ValueError('nonbinary feedback')
        if not self.online:return
        # Caller must update only after observing a public outcome, never by
        # consulting simulator potential outcomes or hidden mechanism labels.
        err=float(outcome)-self.predict(key)
        if self.kind=='local':weights={key:1.}
        else:
            similar=[k for k in self.keys if k[0]==key[0]]
            weights={key:.5}
            for k in similar:weights[k]=weights.get(k,0.)+.5/len(similar)
        assert abs(sum(weights.values())-1.)<1e-9
        for k,w in weights.items():
            self.delta[k]+=self.rate*err*w
            self.delta[k]=max(-.99,min(.99,self.delta[k]))
        self.updates+=1

    def details(self):
        return {'variant':self.kind,'online':self.online,'n_parameters':self.n_parameters,
                'n_feedback_updates':self.updates,'n_predictions':self.predictions,
                'n_training_observations':int(sum(v[1] for v in self.counts.values())),
                'min_training_support':int(min(v[1] for v in self.counts.values())),
                'free_parameter_count_equal_by_construction':True}
