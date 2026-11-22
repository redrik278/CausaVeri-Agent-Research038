"""Same Patch020 model class and learned weight arrays in MiniGrid and BabyAI.

Tabular Q-learning and Dyna-Q controls use canonical TD and model-replay
updates, not published BabyAI neural checkpoint replications.
"""
from __future__ import annotations
import copy,random
from collections import defaultdict
from causaveri_decision020.beliefs import StructuredBelief,GenericHistoryBelief
from .world import GATES

POLICIES=('structured','generic','structured_frozen','q_learning','dyna_q','retry_heuristic','oracle')
DEPLOYABLE=POLICIES[:-1]

class TabularRL:
    """Q-learning, optionally with Dyna-Q's uniformly sampled model replay."""
    def __init__(self,seed,dyna=False,alpha=.25,gamma=.95,planning_steps=8):
        self.rng=random.Random(seed);self.dyna=dyna
        self.alpha=alpha;self.gamma=gamma;self.planning_steps=planning_steps
        self.q=defaultdict(lambda: [0.,0.])
        self.transition_model={};self.real_updates=0;self.planning_updates=0
    @property
    def parameters(self):return len(self.q)*2
    def td(self,state,act,reward,next_state,terminal):
        a=GATES.index(act)
        future=0. if terminal else max(self.q[next_state])
        target=reward+self.gamma*future
        self.q[state][a]+=self.alpha*(target-self.q[state][a])
    def update(self,state,act,reward,next_state,terminal):
        self.td(state,act,reward,next_state,terminal)
        self.transition_model[(state,act)]=(reward,next_state,terminal)
        self.real_updates+=1
        if self.dyna:
            keys=list(self.transition_model)
            for _ in range(self.planning_steps):
                s,a=self.rng.choice(keys)
                r,ns,done=self.transition_model[(s,a)]
                self.td(s,a,r,ns,done);self.planning_updates+=1
    def choose(self,state,steps):
        a,b=self.q[state]
        if a==b:return 'short' if steps['short']<=steps['detour'] else 'detour'
        return 'short' if a>b else 'detour'
    def __deepcopy__(self,memo):
        v=type(self)(0,self.dyna,self.alpha,self.gamma,self.planning_steps)
        v.q=defaultdict(lambda:[0.,0.],{k:x[:] for k,x in self.q.items()})
        v.transition_model=copy.deepcopy(self.transition_model,memo)
        v.real_updates=self.real_updates;v.planning_updates=self.planning_updates
        v.rng.setstate(self.rng.getstate())
        return v


def init_models(seed,rate):
    return {'structured':StructuredBelief(rate),
            'generic':GenericHistoryBelief(rate),
            'q_learning':TabularRL(seed,dyna=False),
            'dyna_q':TabularRL(seed,dyna=True)}


def frozen_copy(model):
    m=copy.deepcopy(model)
    m.frozen=True
    return m


def state_key(attempts,first,now):
    return (min(5,attempts['short']),min(5,attempts['detour']),
        0 if first['short'] is None else min(3,(now-first['short'])//3),
        0 if first['detour'] is None else min(3,(now-first['detour'])//3))


def predicted_gate_cost(model,g,n,elapsed):
    return model.expected_gate_actions(g,n,elapsed)


def choose(geom,position,opened,attempts,first,now,policy,model,oracle_phys=None,babyai=False):
    """Only oracle receives oracle_phys. No other policy sees hidden physics."""
    route={}; estimates={}
    for g in GATES:
        try:
            nav=len(geom.path(position,geom.stance[g],opened))
            finish=len(geom.finish_path(geom.stance[g],opened|{g},babyai))
        except RuntimeError:
            route[g]=float('inf');continue
        elapsed=None if first[g] is None else max(0,now-first[g])
        if policy=='oracle':
            if oracle_phys is None:raise ValueError('oracle hidden profile required')
            kind,k=oracle_phys[g]
            if kind=='attempt':estimate=max(1,k+1-attempts[g])
            elif kind=='clock':estimate=(k+2 if elapsed is None else max(0,k-elapsed)+1)
            else:estimate=2.5 # intentionally imperfect oracle in unseen types
        elif policy=='retry_heuristic':estimate=1. if attempts[g]<(3 if g=='short' else 2) else 17.
        elif isinstance(model,TabularRL):estimate=1.
        else:
            estimate=predicted_gate_cost(model,g,attempts[g],elapsed)
            estimate+=max(0,attempts[g]-4)*1.5
        estimates[g]=estimate
        route[g]=nav+finish+estimate
    if isinstance(model,TabularRL):
        selected=model.choose(state_key(attempts,first,now),route)
    else:selected=min(GATES,key=lambda g:(route.get(g,float('inf')),g!='short'))
    if route.get(selected,float('inf'))==float('inf'):raise RuntimeError('no accessible gate')
    if position!=geom.stance[selected]:return selected,'move',route
    if policy=='oracle' and oracle_phys[selected][0]=='clock' and first[selected] is not None:
        if now-first[selected]<oracle_phys[selected][1]:return selected,'wait',route
    if isinstance(model,StructuredBelief) and attempts[selected]>=1:
        delta=now-first[selected] if first[selected] is not None else 0
        if model.time_hypothesis(selected)>.36 and delta<5:
            return selected,'wait',route
    return selected,'toggle',route


def odometry(position,act,geom,opened):
    x,y,d=position
    if act==0:d=(d-1)%4
    elif act==1:d=(d+1)%4
    elif act==2:
        dx,dy=((1,0),(0,1),(-1,0),(0,-1))[d]
        if geom.can_enter((x+dx,y+dy),opened):x+=dx;y+=dy
    return (x,y,d)


def opened_by_observation(before,after):
    # BabyAI/MiniGrid public egocentric 7x7x3 front observation.
    if before[0]!=4:return False
    return after[0]!=before[0] or (before[2]!=0 and after[2]==0)
