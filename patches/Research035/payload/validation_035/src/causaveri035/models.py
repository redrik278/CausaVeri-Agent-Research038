"""Two experimental competitors: 20-trainable-scalar MLP and 42-scalar mixture.

MLP20: two gates each with 3->2 weights (6), 2 hidden biases, 2 output
weights = 10 trainable scalars per gate, with sigmoid output (no output bias).
It uses the exact action/history input available to the 20-scalar generic.
This is a *small neural predictor*, NOT a published PPO or world-model agent.

RobustMixture: 034 guarded + 034 generic20, plus two per-gate mixture logits.
It has 42 trainable parameters, and is not capacity matched to either 20.
Both experts see exactly the same training and online feedback.
"""
from __future__ import annotations
import math
from causaveri034.model import GuardedHypothesisModel, Noncausal20

GATES=('short','detour')

def sigmoid(x):return 1/(1+math.exp(-max(-30,min(30,x))))
def clip(x):return max(.015,min(.985,float(x)))
def features(attempts,elapsed,gap):
    return (min(3.,max(0,int(attempts))/3),
            0 if elapsed is None or int(elapsed)<0 else min(3.,int(elapsed)/6),
            0 if gap is None or int(gap)<0 else min(3.,int(gap)/5))

class TinyMLP20:
    def __init__(self,rate=.12,frozen=False):
        self.rate=float(rate);self.frozen=bool(frozen);self.updates=0
        # Nonzero hidden state is necessary to learn feature-dependent behavior.
        self.data={g:[.1,-.12,.06,.10,.03,-.08,0.,0.,.18,-.16] for g in GATES}
    @property
    def parameters(self):return 20
    def parameter_vector(self):return tuple(x for g in GATES for x in self.data[g])
    def _forward(self,gate,attempts,elapsed,gap):
        if gate not in GATES:raise ValueError('unknown public gate')
        x=features(attempts,elapsed,gap);w=self.data[gate]
        h=(math.tanh(sum(w[j]*x[j] for j in range(3))+w[6]),
           math.tanh(sum(w[j+3]*x[j] for j in range(3))+w[7]))
        p=sigmoid(h[0]*w[8]+h[1]*w[9])
        return clip(p),x,h
    def predict(self,gate,attempts,elapsed,gap):return self._forward(gate,attempts,elapsed,gap)[0]
    def update(self,gate,attempts,elapsed,gap,opened):
        if gate not in GATES:raise ValueError('unknown public gate')
        if opened not in (0,1,False,True):raise ValueError('binary outcome required')
        if self.frozen:return
        p,x,h=self._forward(gate,attempts,elapsed,gap)
        w=self.data[gate];e=int(opened)-p
        oldout=(w[8],w[9])
        for j in range(3):
            w[j]=max(-10,min(10,w[j]+self.rate*e*oldout[0]*(1-h[0]**2)*x[j]))
            w[j+3]=max(-10,min(10,w[j+3]+self.rate*e*oldout[1]*(1-h[1]**2)*x[j]))
        w[6]=max(-10,min(10,w[6]+self.rate*e*oldout[0]*(1-h[0]**2)))
        w[7]=max(-10,min(10,w[7]+self.rate*e*oldout[1]*(1-h[1]**2)))
        w[8]=max(-10,min(10,w[8]+self.rate*e*h[0]))
        w[9]=max(-10,min(10,w[9]+self.rate*e*h[1]))
        self.updates+=1

class RobustMixture:
    def __init__(self,rate=.2,frozen=False):
        self.rate=float(rate);self.frozen=bool(frozen)
        self.causal=GuardedHypothesisModel(rate=.24,frozen=frozen)
        self.generic=Noncausal20(rate=.18,frozen=frozen)
        self.mix={'short':-2.5,'detour':-2.5}
        self.updates=0
    @property
    def parameters(self):return 42
    def parameter_vector(self):return self.causal.parameter_vector()+self.generic.parameter_vector()+tuple(self.mix[g] for g in GATES)
    def predict(self,gate,attempts,elapsed,gap):
        if gate not in GATES:raise ValueError('unknown public gate')
        w=sigmoid(self.mix[gate])
        return clip(w*self.causal.predict(gate,attempts,elapsed,gap)+(1-w)*self.generic.predict(gate,attempts,elapsed,gap))
    def update(self,gate,attempts,elapsed,gap,opened):
        if gate not in GATES:raise ValueError('unknown public gate')
        if opened not in (0,1,False,True):raise ValueError('binary outcome required')
        if self.frozen:return
        y=int(opened)
        pc=self.causal.predict(gate,attempts,elapsed,gap)
        pg=self.generic.predict(gate,attempts,elapsed,gap)
        w=sigmoid(self.mix[gate])
        p=clip(w*pc+(1-w)*pg)
        # Loss derivative for mixture logit under Bernoulli log-likelihood.
        gradient=(p-y)/(p*(1-p))*(pc-pg)*w*(1-w)
        self.mix[gate]=max(-8.,min(8.,self.mix[gate]-self.rate*gradient))
        self.causal.update(gate,attempts,elapsed,gap,y)
        self.generic.update(gate,attempts,elapsed,gap,y)
        self.updates+=1
