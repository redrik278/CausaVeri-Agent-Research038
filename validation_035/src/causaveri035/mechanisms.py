"""Predeclared NEW mechanism families over native MiniGrid gate actions.

The underlying MiniGrid environment still executes every actual action; a gate
that is not ready converts the user's attempted `toggle` to native `done/no-op`
(action 6). The same original door object and native verifier are retained.
This is controlled custom simulator physics, NOT a new native MiniGrid task,
observational causal discovery, or externally independent natural-world physics.

No planner receives mechanism name/state. Wrapper reads native pose only to
implement the physics (not to choose a policy action).
"""
from __future__ import annotations

MECHANISMS=('refractory_wait','pulse_window','cross_gate_probe')


class GateOverlay:
    def __init__(self,world,geometry,family):
        if family not in MECHANISMS:raise ValueError('unrecognized mechanism family')
        self._world=world
        self._geom=geometry
        self._family=family
        self.attempts={'short':0,'detour':0}
        self.first={'short':None,'detour':None}
        self.last={'short':None,'detour':None}
        self.blocked_attempts=0
        self.unblocked_attempts=0

    def __getattr__(self,name):return getattr(self._world,name)

    def _facing_gate(self):
        e=self._world.env.unwrapped
        pose=tuple(int(v) for v in e.agent_pos)
        direction=int(e.agent_dir)
        for gate,stance in self._geom.stance.items():
            if len(stance)==3 and tuple(stance)==(pose[0],pose[1],direction):return gate
        return None

    def _ready(self,gate,clock):
        count=self.attempts[gate]
        previous=self.last[gate]
        first=self.first[gate]
        if count==0:return False
        gap=clock-previous if previous is not None else 0
        elapsed=clock-first if first is not None else 0
        if self._family=='refractory_wait':return gap>=4
        if self._family=='pulse_window':return 4<=elapsed%7<=5
        if self._family=='cross_gate_probe':
            other='detour' if gate=='short' else 'short'
            return self.attempts[other]>=1
        raise AssertionError('unreachable physics family')

    def step(self,action):
        if int(action)!=5:return self._world.step(action)
        gate=self._facing_gate()
        if gate is None:return self._world.step(action)
        now=self._world.steps
        ready=self._ready(gate,now)
        if self.first[gate] is None:self.first[gate]=now
        self.last[gate]=now
        self.attempts[gate]+=1
        if ready:
            self.unblocked_attempts+=1
            return self._world.step(action)
        self.blocked_attempts+=1
        # Explicit custom action-gate condition. No door identity changes.
        return self._world.step(6)
