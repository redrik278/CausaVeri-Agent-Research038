"""Two matched 42-scalar alternative predictors and 035 mixture comparator.

All 3 candidates have 21 learned scalars per gate. They use identical public
attempt, elapsed and gap histories and receive identical training observations.
Equal parameter counts and feedback do NOT imply equal expressivity or fairness
of computational budgets. The models are not identified structural causal models.
"""
from __future__ import annotations
import copy,math
from causaveri035.models import RobustMixture

GATES=('short','detour')

def sig(x):return 1./(1.+math.exp(-max(-25.,min(25.,float(x)))))
def clip(x):return max(.015,min(.985,float(x)))
def clamp(x):return max(-9.0,min(9.0,float(x)))
def hist(a,t,g):
    a=max(0,min(30,int(a)))
    t=0 if t is None or int(t)<0 else max(0,min(1000,int(t)))
    g=0 if g is None or int(g)<0 else max(0,min(1000,int(g)))
    return float(a),float(t),float(g)

def generic_features(attempts,elapsed,gap):
    a,t,g=hist(attempts,elapsed,gap)
    x=min(a/4,3);y=min(t/9,3);z=min(g/7,3)
    return (1,x,y,z,x*x/9,y*y/9,z*z/9,x*y/9,x*z/9,y*z/9,
            min(1,x*x*x/27),min(1,y*y*y/27),min(1,z*z*z/27),
            float(a>=1),float(a>=3),float(g>=3),float(g>=5),
            float(t>=4),float(t>=9),math.sin(2*math.pi*t/7),math.cos(2*math.pi*t/7))

class GenericHistory42:
    """42-parameter logistic public-history baseline (21 features per gate)."""
    def __init__(self,rate=.12,frozen=False):
        self.rate=float(rate);self.frozen=bool(frozen)
        self.weights={g:[0.]*21 for g in GATES};self.updates=0
    @property
    def parameters(self):return 42
    def parameter_vector(self):return tuple(v for g in GATES for v in self.weights[g])
    def predict(self,gate,attempts,elapsed,gap):
        if gate not in GATES:raise ValueError('invalid gate')
        f=generic_features(attempts,elapsed,gap)
        return clip(sig(sum(a*b for a,b in zip(f,self.weights[gate]))))
    def update(self,gate,attempts,elapsed,gap,outcome):
        if gate not in GATES:raise ValueError('invalid gate')
        if outcome not in (0,1,False,True):raise ValueError('binary outcome required')
        if self.frozen:return
        p=self.predict(gate,attempts,elapsed,gap)
        features=generic_features(attempts,elapsed,gap)
        for i,f in enumerate(features):
            self.weights[gate][i]=clamp(self.weights[gate][i]+self.rate*(int(outcome)-p)*f)
        self.updates+=1

class NeuralHistory42:
    """42-scalar four-unit tanh neural hazard predictor, not published RL PPO.

    Per gate: 4 inputs x 4 hidden weights (16) + 4 output weights + 1 bias.
    Hidden input includes the constant feature. No hidden biases beyond those
    learned through the constant input, counted inside the 16.
    """
    def __init__(self,rate=.12,frozen=False):
        self.rate=float(rate);self.frozen=bool(frozen)
        self.data={g:[.02*((i%5)-2) for i in range(21)] for g in GATES}
        self.updates=0
    @property
    def parameters(self):return 42
    def parameter_vector(self):return tuple(v for g in GATES for v in self.data[g])
    def _forward(self,gate,attempts,elapsed,gap):
        if gate not in GATES:raise ValueError('invalid gate')
        a,t,g=hist(attempts,elapsed,gap)
        x=(1.,min(3,a/4.),min(3,t/9.),min(3,g/7.))
        w=self.data[gate]
        h=tuple(math.tanh(sum(w[j*4+i]*x[i] for i in range(4))) for j in range(4))
        p=clip(sig(sum(h[j]*w[16+j] for j in range(4))+w[20]))
        return p,x,h
    def predict(self,gate,attempts,elapsed,gap):return self._forward(gate,attempts,elapsed,gap)[0]
    def update(self,gate,attempts,elapsed,gap,outcome):
        if gate not in GATES:raise ValueError('invalid gate')
        if outcome not in (0,1,False,True):raise ValueError('binary outcome required')
        if self.frozen:return
        p,x,h=self._forward(gate,attempts,elapsed,gap);e=int(outcome)-p
        w=self.data[gate];outputs=w[16:20].copy()
        for j in range(4):
            for i in range(4):
                w[j*4+i]=clamp(w[j*4+i]+self.rate*e*outputs[j]*(1-h[j]*h[j])*x[i])
        for j in range(4):w[16+j]=clamp(w[16+j]+self.rate*e*h[j])
        w[20]=clamp(w[20]+self.rate*e)
        self.updates+=1

def same_capacity(a,b):
    return int(a.parameters)==int(b.parameters)==len(a.parameter_vector())==len(b.parameter_vector())

def replay_pretraining(rows,repeat):
    data=sorted((r for r in rows if int(r['repeat'])==int(repeat)),
        key=lambda r:(int(r['seed']),int(r['attempt']),r['gate']))
    if not data:raise ValueError('missing original training feedback repeat')
    models={'robust42':RobustMixture(),'generic42':GenericHistory42(),
            'neural42':NeuralHistory42()}
    for row in data:
        vals=(row['gate'],int(row['attempt']),
             None if int(row['elapsed'])<0 else int(row['elapsed']),
             None if int(row['gap'])<0 else int(row['gap']),int(row['outcome']))
        for model in models.values():model.update(*vals)
    assert all(model.updates==len(data) for model in models.values())
    models['frozen42']=copy.deepcopy(models['robust42'])
    models['frozen42'].frozen=True
    models['heuristic']=None
    return models,len(data)
