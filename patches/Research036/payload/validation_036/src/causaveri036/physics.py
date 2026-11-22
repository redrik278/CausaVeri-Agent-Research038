"""Three new *researcher-designed* custom mechanism overlays on native MiniGrid.

These families have never been in 034/035, but are NOT independent external
benchmark mechanisms and cannot prove causal identification. They preserve
object identity. The planner never receives family labels.
"""
from __future__ import annotations
HELDOUT_FAMILIES=('alternating_latch','cross_gate_latch','epoch_reset')

class UnknownGateKernel:
    def __init__(self,world,geometry,family,seed):
        if family not in HELDOUT_FAMILIES:raise ValueError('invalid mechanism')
        self._world=world;self._geom=geometry;self._family=family;self._seed=int(seed)
        self._counts={'short':0,'detour':0}
        self._last={'short':None,'detour':None}
        self._blocked=0;self._allowed=0
    def __getattr__(self,key):return getattr(self._world,key)
    def _gate_facing(self):
        native=self._world.env.unwrapped
        p=tuple(int(x) for x in native.agent_pos)
        direction=int(native.agent_dir)
        return next((g for g,s in self._geom.stance.items()
                     if tuple(s)==(p[0],p[1],direction)),None)
    def _ready(self,g,clock):
        count=self._counts[g]
        if self._family=='alternating_latch':
            # Distinguishes an action-attempt effect from time-only effects.
            return count>=1 and count%2==1
        if self._family=='cross_gate_latch':
            other='detour' if g=='short' else 'short'
            return self._counts[other]>=1
        if self._family=='epoch_reset':
            # Delayed, nonstationary schedule, seeded yet reproducible.
            phase=(int(clock)+self._seed%3)%5
            return count>=1 and phase in (2,3)
        raise RuntimeError('unknown family')
    def step(self,action):
        action=int(action)
        if action!=5:return self._world.step(action)
        gate=self._gate_facing()
        if gate is None:return self._world.step(action)
        ready=self._ready(gate,self._world.steps)
        self._counts[gate]+=1
        self._last[gate]=self._world.steps
        if ready:
            self._allowed+=1;return self._world.step(5)
        self._blocked+=1
        return self._world.step(6)
