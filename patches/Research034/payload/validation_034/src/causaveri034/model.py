"""Capacity-accounted alternative world models for intervention-conditioned planning.

Each 20-scalar arm has two gates × ten trainable floating state variables.
A fixed hypothesis library encodes stronger prior structure than a feature-based
logistic model, so equal scalar counts do NOT imply equal expressive capacity.
This module never reads hidden mechanism identities or simulator physics.
"""
from __future__ import annotations
from math import exp, log

GATES=('short','detour')

def _clip(x,lo=-14.,hi=14.):return max(lo,min(hi,float(x)))
def _sigmoid(x):return 1./(1.+exp(-_clip(x,-25.,25.)))
def _prob(x):return max(.015,min(.985,float(x)))

def _hist(attempts,elapsed,gap):
    a=max(0,min(int(attempts),50))
    t=None if elapsed is None or int(elapsed)<0 else max(0,min(int(elapsed),1000))
    d=None if gap is None or int(gap)<0 else max(0,min(int(gap),1000))
    return a,t,d

def _4features(attempts,elapsed,gap):
    a,t,d=_hist(attempts,elapsed,gap)
    return (1.,min(3.,a/3.),0. if t is None else min(3.,t/6.),0. if d is None else min(3.,d/5.))

def _10features(attempts,elapsed,gap):
    a,t,d=_hist(attempts,elapsed,gap)
    # Noncausal flexible history features; no hidden mechanism observations.
    f=_4features(a,t,d)
    return f+(min(1.,(a/3.)**2),
              0. if t is None else min(1.,(t/6.)**2),
              0. if d is None else min(1.,(d/5.)**2),
              min(2.,f[1]*f[2])/2.,min(2.,f[1]*f[3])/2.,
              min(2.,f[2]*f[3])/2.)

def _hypotheses(attempts,elapsed,gap):
    a,t,d=_hist(attempts,elapsed,gap)
    return (.72,
            .80 if a>=3 else .06,
            .84 if t is not None and t>=4 else .06,
            .86 if d is not None and d>=3 else .04)

class GuardedHypothesisModel:
    """A 20-scalar gated ensemble (4+4+1+1 weights per gate).

    Parameters per gate: four generic logistic weights, four structural-hypothesis
    log weights, a learned mixing logit, and a learned error-drift EMA. The 20
    includes all learned floating states. The integer updates counter is audit
    metadata only. The structure library and hyperparameters are human chosen.
    """
    def __init__(self,rate=.24,frozen=False):
        self.rate=float(rate);self.frozen=bool(frozen)
        self.data={g:{'generic':[0.]*4,'hyp':[0.]*4,'mix':-2.6,'drift':0.} for g in GATES}
        self.updates=0
    @property
    def parameters(self):return 20
    def parameter_vector(self):
        result=[]
        for g in GATES:
            x=self.data[g];result+=list(x['generic'])+list(x['hyp'])+[x['mix'],x['drift']]
        return tuple(result)
    def _parts(self,gate,attempts,elapsed,gap):
        if gate not in GATES:raise ValueError('unknown public gate')
        x=self.data[gate];feat=_4features(attempts,elapsed,gap)
        pg=_prob(_sigmoid(sum(w*f for w,f in zip(x['generic'],feat))))
        prior=_hypotheses(attempts,elapsed,gap)
        mx=max(x['hyp']);weights=[exp(i-mx) for i in x['hyp']];s=sum(weights)
        ps=_prob(sum(q*p for q,p in zip(weights,prior))/s)
        return pg,ps,feat,prior
    def mix_weight(self,gate):
        if gate not in GATES:raise ValueError('unknown gate')
        x=self.data[gate]
        return _sigmoid(x['mix']-max(0.,x['drift'])*5.)
    def predict(self,gate,attempts,elapsed,gap):
        pg,ps,_,_=self._parts(gate,attempts,elapsed,gap)
        m=self.mix_weight(gate)
        return _prob(m*ps+(1-m)*pg)
    def update(self,gate,attempts,elapsed,gap,opened):
        if gate not in GATES:raise ValueError('unknown gate')
        if self.frozen:return
        if opened not in (0,1,False,True):raise ValueError('binary outcome required')
        y=int(opened);x=self.data[gate]
        pg,ps,features,hyp=self._parts(gate,attempts,elapsed,gap)
        # Train both experts from the same online intervention/outcome records.
        for j,f in enumerate(features):
            x['generic'][j]=_clip(x['generic'][j]+self.rate*(y-pg)*f, -10,10)
        for j,p in enumerate(hyp):
            likelihood=p if y else 1-p
            # Forget slowly to avoid overconfident assignment to a mechanism that
            # has changed during an episode; never use the hidden mechanism label.
            x['hyp'][j]=_clip(.992*x['hyp'][j]+.30*self.rate*log(max(.015,likelihood)),-12,12)
        diff=(ps-y)**2-(pg-y)**2    # Positive: structural expert worse.
        x['drift']=_clip(.92*x['drift']+.08*diff,-2.,2.)
        x['mix']=_clip(x['mix']-self.rate*diff,-8.,4.)
        self.updates+=1

class Noncausal20:
    """A matched 20-scalar flexible-history logistic model (10 per gate)."""
    def __init__(self,rate=.18,frozen=False):
        self.rate=float(rate);self.frozen=bool(frozen)
        self.data={g:[0.]*10 for g in GATES};self.updates=0
    @property
    def parameters(self):return 20
    def parameter_vector(self):return tuple(v for g in GATES for v in self.data[g])
    def predict(self,gate,attempts,elapsed,gap):
        if gate not in GATES:raise ValueError('unknown public gate')
        return _prob(_sigmoid(sum(w*f for w,f in zip(self.data[gate],_10features(attempts,elapsed,gap)))))
    def update(self,gate,attempts,elapsed,gap,opened):
        if gate not in GATES:raise ValueError('unknown public gate')
        if self.frozen:return
        if opened not in (0,1,False,True):raise ValueError('binary outcome required')
        p=self.predict(gate,attempts,elapsed,gap)
        for i,f in enumerate(_10features(attempts,elapsed,gap)):
            self.data[gate][i]=_clip(self.data[gate][i]+self.rate*(int(opened)-p)*f,-10,10)
        self.updates+=1

class LegacyGeneric8:
    """Old eight-parameter logistic reference fitted to identical training records."""
    def __init__(self,rate=.55,frozen=False):
        self.rate=float(rate);self.frozen=bool(frozen)
        self.data={g:[0.]*4 for g in GATES};self.updates=0
    @property
    def parameters(self):return 8
    def parameter_vector(self):return tuple(v for g in GATES for v in self.data[g])
    def predict(self,gate,attempts,elapsed,gap):
        if gate not in GATES:raise ValueError('unknown gate')
        return _prob(_sigmoid(sum(w*f for w,f in zip(self.data[gate],_4features(attempts,elapsed,gap)))))
    def update(self,gate,attempts,elapsed,gap,opened):
        if gate not in GATES:raise ValueError('unknown gate')
        if self.frozen:return
        p=self.predict(gate,attempts,elapsed,gap)
        for i,f in enumerate(_4features(attempts,elapsed,gap)):
            self.data[gate][i]=_clip(self.data[gate][i]+self.rate*(int(opened)-p)*f,-10,10)
        self.updates+=1
