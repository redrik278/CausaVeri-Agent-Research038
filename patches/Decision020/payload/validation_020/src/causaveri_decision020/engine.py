"""Identity-preserving real MiniGrid doors and a separate test-only emulator.

All gate geometry uses the Stage 015 fixed public map. Mechanism profiles are
constructed and scored by the environment only, never supplied to a learner.
Navigation uses privileged agent location and the public fixed map, not VLM.
"""
from __future__ import annotations
from types import MethodType
from causaveri_prepub.lab import (SIZE,START,GOAL,GATE_POS,WALLS,DIRS,passable,
    public_context as base_context)

REGIMES=('attempt_short','clock_short','attempt_detour','load_switch','paint_control','paint_negative','mixed_unseen')
GATES=('short','detour')

def context(seed,regime):
    if regime not in REGIMES:raise ValueError(regime)
    ctx=base_context(seed,'paint_flip_only' if regime=='paint_negative' else 'short_jam')
    return ctx

def mechanism_profile(seed,regime,ctx):
    """SCORER-ONLY hidden profiles; never call from non-oracle policy code."""
    free=('attempt',0)
    if regime=='attempt_short':return {'short':('attempt',7),'detour':free}
    if regime=='clock_short':return {'short':('clock',6),'detour':free}
    if regime=='attempt_detour':return {'short':free,'detour':('attempt',7)}
    if regime=='load_switch':return {'short':('attempt',5) if ctx['load']=='high' else free,'detour':('attempt',1)}
    if regime in ('paint_control','paint_negative'):return {'short':free,'detour':('attempt',1)}
    if regime=='mixed_unseen':return {'short':('clock',9),'detour':('attempt',3)}
    raise ValueError(regime)

class _Dynamics:
    def _init(self,seed,regime,budget,ctx):
        self.profile=mechanism_profile(seed,regime,ctx)
        self.first_toggle={g:None for g in GATES}
        self.attempts={g:0 for g in GATES}
        self.steps=0;self.budget=budget;self.done=False;self.success=False
        self.opportunities=[]

    def _gate_allows(self,g,time_before_action):
        kind,k=self.profile[g]
        self.attempts[g]+=1
        if self.first_toggle[g] is None:self.first_toggle[g]=time_before_action
        if kind=='attempt':return self.attempts[g]>k
        if kind=='clock':return time_before_action-self.first_toggle[g]>=k
        raise ValueError('unknown mechanism')

class FakeEngine(_Dynamics):
    engine_name='abstract_debug_only'
    def __init__(self,seed,regime,budget,ctx):
        self._init(seed,regime,budget,ctx)
        self.state=START;self.opened=set()
    def step(self,act):
        if self.done:raise ValueError('episode completed')
        if act not in (0,1,2,5,6):raise ValueError('invalid action')
        x,y,d=self.state;fresh=[]
        if act==0:d=(d-1)%4
        if act==1:d=(d+1)%4
        if act==2:
            dx,dy=DIRS[d];p=(x+dx,y+dy)
            if passable(p,self.opened):x,y=p
        if act==5:
            dx,dy=DIRS[d];p=(x+dx,y+dy)
            for g,gpos in GATE_POS.items():
                if gpos==p and g not in self.opened and self._gate_allows(g,self.steps):
                    self.opened.add(g);fresh.append(g)
        self.state=(x,y,d);self.steps+=1
        self.success=(x,y)==GOAL
        self.done=self.success or self.steps>=self.budget
        return {'opened_new':tuple(fresh),'success':self.success,'done':self.done}
    def verify(self):return True
    def close(self):pass

class MiniGridEngine(_Dynamics):
    engine_name='minigrid_actual_physics'
    def __init__(self,seed,regime,budget,ctx):
        import gymnasium as gym
        import minigrid  # noqa: F401; registers environments
        from minigrid.core.world_object import Door,Goal,Wall
        self._init(seed,regime,budget,ctx)
        self.env=gym.make('MiniGrid-Empty-8x8-v0')
        u=self.env.unwrapped
        self.env.reset(seed=int(seed))
        if u.grid.get(6,6) is not None:u.grid.set(6,6,None)
        for p in WALLS:
            if p[0] not in (0,7) and p[1] not in (0,7):u.grid.set(*p,Wall())
        self.doors={}
        for gate,pos in GATE_POS.items():
            door=Door('yellow',is_open=False,is_locked=False)
            u.grid.set(*pos,door);self.doors[gate]=door
            native=door.toggle
            def wrapped(obj,env,position,gate_name=gate,original=native,control=self):
                # Assesses action count and elapsed native MiniGrid time, without
                # replacing the object or breaking any verifier identity.
                if not control._gate_allows(gate_name,control.steps):return False
                return original(env,position)
            door.toggle=MethodType(wrapped,door)
            if u.grid.get(*pos) is not door:raise AssertionError('door identity not preserved')
        u.grid.set(*GOAL,Goal())
        u.agent_pos=(START[0],START[1]);u.agent_dir=START[2]
        u.max_steps=max(budget,100)
        self.budget=int(budget)
    @property
    def state(self):
        u=self.env.unwrapped
        return int(u.agent_pos[0]),int(u.agent_pos[1]),int(u.agent_dir)
    @property
    def opened(self):return {g for g,obj in self.doors.items() if obj.is_open}
    def step(self,act):
        if self.done:raise ValueError('episode completed')
        if act not in (0,1,2,5,6):raise ValueError('invalid action')
        before=self.opened
        _,reward,term,trunc,_=self.env.step(int(act))
        self.steps+=1
        self.success=bool(term and float(reward)>0)
        self.done=bool(term or trunc or self.steps>=self.budget)
        if not self.verify():raise AssertionError('door identity corrupted')
        return {'opened_new':tuple(sorted(self.opened-before)),'success':self.success,'done':self.done}
    def verify(self):
        u=self.env.unwrapped
        return all(u.grid.get(*GATE_POS[g]) is obj for g,obj in self.doors.items())
    def close(self):self.env.close()

def make_engine(kind,seed,regime,budget,ctx):
    if kind=='minigrid':return MiniGridEngine(seed,regime,budget,ctx)
    if kind=='abstract':return FakeEngine(seed,regime,budget,ctx)
    raise ValueError('unknown engine')
