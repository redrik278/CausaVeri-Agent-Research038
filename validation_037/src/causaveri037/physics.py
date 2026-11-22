"""Procedural gate-rule challenges on REAL native MiniGrid states.

The 4 rule programs and seed-derived parameters are developer-created, *not*
independent outside benchmarks. Mechanism family/seed-derived parameters are
never passed to learner or planner; only outcomes of public actions are.
Native door objects are NOT replaced, preserving the BabyAI verifier identity.
"""
from __future__ import annotations
import hashlib

FAMILIES=('cooldown_hazard','cross_probe','pulse_hold','two_cause')

def rule_config(family,seed):
    if family not in FAMILIES:raise ValueError('unsupported challenge')
    key=hashlib.sha256(f'037:{family}:{int(seed)}'.encode()).digest()
    return {'seed':int(seed),'digest':key.hex()[:12],
            'gap_threshold':2+key[0]%3,'cross_threshold':1+key[1]%2,
            'period':5+key[2]%3,'phase':key[3]%4,'elapsed_threshold':3+key[4]%4,
            'success_chance':.45+.1*(key[5]%3)}

class NewChallengeKernel:
    """Physical action filter: a rejected toggle is a true native wait action."""
    def __init__(self,world,geometry,family,seed):
        self._world=world;self._geom=geometry;self._family=family
        self._cfg=rule_config(family,seed)
        self._counts={'short':0,'detour':0}
        self._last={'short':None,'detour':None}
        self._first={'short':None,'detour':None}
        self._blocked=0;self._allowed=0
    def __getattr__(self,name):return getattr(self._world,name)
    def _gate(self):
        env=self._world.env.unwrapped
        pos=tuple(int(x) for x in env.agent_pos)
        direction=int(env.agent_dir)
        return next((g for g,s in self._geom.stance.items()
                     if tuple(s)==(pos[0],pos[1],direction)),None)
    def _ready(self,gate,clock):
        c=self._counts[gate];other='detour' if gate=='short' else 'short'
        cfg=self._cfg
        if self._family=='cooldown_hazard':
            return c>=1 and self._last[gate] is not None and (clock-self._last[gate])>=cfg['gap_threshold']
        if self._family=='cross_probe':
            return c>=1 and self._counts[other]>=cfg['cross_threshold']
        if self._family=='pulse_hold':
            return c>=1 and (clock+cfg['phase'])%cfg['period'] in (0,1)
        if self._family=='two_cause':
            return (c>=2 and self._counts[other]>=1 and self._first[gate] is not None
                    and clock-self._first[gate]>=cfg['elapsed_threshold'])
        raise RuntimeError('invalid family')
    def step(self,action):
        action=int(action)
        if action!=5:return self._world.step(action)
        gate=self._gate()
        if gate is None:return self._world.step(action)
        now=int(self._world.steps)
        ready=self._ready(gate,now)
        if self._first[gate] is None:self._first[gate]=now
        self._counts[gate]+=1;self._last[gate]=now
        if ready:
            self._allowed+=1
            return self._world.step(5)
        self._blocked+=1
        return self._world.step(6)
