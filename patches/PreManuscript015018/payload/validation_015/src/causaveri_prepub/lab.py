"""Two-door *actual MiniGrid* routing experiment and a marked test-only emulator.

The map is fixed and known. Route policy sees only public task context,
chosen door, and observed toggle outcome; navigation uses privileged position
and heading as a localization aid. This isolates route-choice learning and
MUST NOT be called RGB-only or causal-world-model discovery.

Original Door objects are wrapped in-place; no grid cell identity replacement.
"""
from __future__ import annotations
from collections import deque
from types import MethodType
import hashlib

# 8x8 MiniGrid-Empty base. No doors on perimeter; barrier x=3 and two gates.
SIZE=8
START=(1,3,0)
GOAL=(6,3)
GATE_POS={'short':(3,3),'detour':(3,4)}
STANCE={'short':(2,3,0),'detour':(2,4,0)}
WALLS={(x,0) for x in range(SIZE)}|{(x,SIZE-1) for x in range(SIZE)}|{(0,y) for y in range(SIZE)}|{(SIZE-1,y) for y in range(SIZE)}|{(3,y) for y in range(1,7) if y not in (3,4)}
DIRS=((1,0),(0,1),(-1,0),(0,-1))
REGIMES=('short_jam','detour_jam','load_penalty','paint_flip_only')


def public_context(seed,regime):
    """Public metadata fixed before the run; no hidden failure count included."""
    material=('steel','wood','glass')[(seed//7)%3]
    load=('low','high')[(seed//11)%2]
    # Paint is an irrelevant nuisance feature; reverse its mapping in control.
    paint=('red' if seed%2 else 'blue')
    if regime=='paint_flip_only':paint='red' if paint=='blue' else 'blue'
    return {'material':material,'load':load,'paint':paint}


def hidden_delays(seed,regime,context):
    """Only environment construction/oracle may call this function."""
    if regime=='short_jam':return {'short':100,'detour':0}
    if regime=='detour_jam':return {'short':0,'detour':100}
    if regime=='load_penalty':return {'short':100 if context['load']=='high' else 0,'detour':1}
    if regime=='paint_flip_only':return {'short':0,'detour':1}
    raise ValueError('unknown regime')


def passable(p,opened):
    if not (0<=p[0]<SIZE and 0<=p[1]<SIZE) or p in WALLS:return False
    for gate,pos in GATE_POS.items():
        if p==pos and gate not in opened:return False
    return True


def plan_path(start,target,opened):
    """Shortest orientation-aware sequence of MiniGrid left/right/forward actions."""
    if start==target:return []
    todo=deque([start]);seen={start:(None,None)}
    while todo:
        s=todo.popleft();x,y,d=s
        candidates=[((x,y,(d-1)%4),0),((x,y,(d+1)%4),1)]
        dx,dy=DIRS[d];q=(x+dx,y+dy)
        if passable(q,opened):candidates.append(((q[0],q[1],d),2))
        for ns,act in candidates:
            if ns not in seen:
                seen[ns]=(s,act)
                if ns==target:
                    out=[];cur=ns
                    while seen[cur][0] is not None:
                        old,a=seen[cur];out.append(a);cur=old
                    return list(reversed(out))
                todo.append(ns)
    raise RuntimeError('No route from public fixed map')


def goal_path(state,opened):
    candidates=[(*GOAL,d) for d in range(4)]
    plans=[]
    for dest in candidates:
        try:plans.append(plan_path(state,dest,opened))
        except RuntimeError:pass
    if not plans:raise RuntimeError('Goal unreachable')
    return min(plans,key=len)


class FakeEngine:
    """Deterministic emulator for offline code tests ONLY, never scientific scores."""
    engine_name='abstract_debug_only'
    def __init__(self,seed,regime,budget,ctx):
        self.state=START;self.remaining=hidden_delays(seed,regime,ctx)
        self.opened=set();self.toggles={'short':0,'detour':0}
        self.steps=0;self.budget=budget;self.done=False;self.success=False
    def step(self,action):
        if self.done:raise ValueError('episode already done')
        x,y,d=self.state
        before=set(self.opened)
        if action==0:d=(d-1)%4
        elif action==1:d=(d+1)%4
        elif action==2:
            dx,dy=DIRS[d];p=(x+dx,y+dy)
            if passable(p,self.opened):x,y=p
        elif action==5:
            dx,dy=DIRS[d];p=(x+dx,y+dy)
            for gate,gp in GATE_POS.items():
                if p==gp:
                    self.toggles[gate]+=1
                    if self.remaining[gate]>0:self.remaining[gate]-=1
                    else:self.opened.add(gate)
        else:raise ValueError('invalid action')
        self.state=x,y,d;self.steps+=1
        self.success=(x,y)==GOAL
        self.done=self.success or self.steps>=self.budget
        return {'opened_new':tuple(sorted(self.opened-before)), 'done':self.done, 'success':self.success}
    def close(self):pass


class MiniGridEngine:
    """Actual MiniGrid physics; door callbacks installed on original instances."""
    engine_name='minigrid_actual_physics'
    def __init__(self,seed,regime,budget,ctx):
        import gymnasium as gym
        import minigrid
        from minigrid.core.world_object import Door,Goal
        self.env=gym.make('MiniGrid-Empty-8x8-v0')
        u=self.env.unwrapped
        self.env.reset(seed=int(seed))
        # Original EmptyEnv goal is removed; the registered Gym environment and
        # native step()/reward()/termination semantics remain in force.
        if u.grid.get(6,6) is not None:u.grid.set(6,6,None)
        for p in WALLS:
            if p[0] not in (0,7) and p[1] not in (0,7):
                from minigrid.core.world_object import Wall
                u.grid.set(*p,Wall())
        self.doors={}
        lags=hidden_delays(seed,regime,ctx)
        for gate,pos in GATE_POS.items():
            door=Door('yellow',is_open=False,is_locked=False)
            u.grid.set(*pos,door)
            self.doors[gate]=door
            origin_toggle=door.toggle
            count={'remaining':lags[gate],'attempted':0}
            # Positional self binding respects Door.toggle signature.
            def wrapped(obj,env,position,prior=origin_toggle,counts=count):
                counts['attempted']+=1
                if counts['remaining']>0:
                    counts['remaining']-=1;return False
                return prior(env,position)
            door.toggle=MethodType(wrapped,door)
            if u.grid.get(*pos) is not door:raise AssertionError('Door identity changed')
        u.grid.set(*GOAL,Goal())
        u.agent_pos=(START[0],START[1]);u.agent_dir=START[2]
        u.max_steps=max(int(budget),100)
        self.budget=int(budget);self.steps=0;self.done=False;self.success=False
        self.toggles={'short':0,'detour':0}
    @property
    def state(self):
        u=self.env.unwrapped
        return int(u.agent_pos[0]),int(u.agent_pos[1]),int(u.agent_dir)
    @property
    def opened(self):
        return {name for name,d in self.doors.items() if d.is_open}
    def step(self,action):
        if self.done:raise ValueError('episode ended')
        before=self.opened
        x,y,d=self.state
        if action==5:
            dx,dy=DIRS[d];p=(x+dx,y+dy)
            for name,pos in GATE_POS.items():
                if pos==p:self.toggles[name]+=1
        obs,reward,term,truncated,info=self.env.step(int(action))
        self.steps+=1
        self.success=bool(term and float(reward)>0)
        self.done=bool(term or truncated or self.steps>=self.budget)
        for name,d in self.doors.items():
            if self.env.unwrapped.grid.get(*GATE_POS[name]) is not d:
                raise AssertionError('Grid/door identity corruption')
        return {'opened_new':tuple(sorted(self.opened-before)), 'done':self.done, 'success':self.success}
    def close(self):self.env.close()


def make_engine(engine,seed,regime,budget,ctx):
    if engine=='minigrid':return MiniGridEngine(seed,regime,budget,ctx)
    if engine=='abstract':return FakeEngine(seed,regime,budget,ctx)
    raise ValueError('invalid engine')
