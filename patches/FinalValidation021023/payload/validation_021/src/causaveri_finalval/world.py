"""Native MiniGrid and native BabyAI route-choice task with fresh held-out mechanisms.

BabyAI uses the library's GoToRedBallNoDists mission and original red-ball
object/verifier. The installed gates intervene on native Door.toggle in place.
No simulator state, hidden physics, or object identities enter policy decisions.
Known initial pose + action odometry, and a public route map still simplify vision.
"""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from hashlib import sha256
from types import MethodType

DIR=((1,0),(0,1),(-1,0),(0,-1))
GATES=('short','detour')
FAMILIES=('shift_attempt','shift_clock','ood_cooldown','ood_stochastic','ood_switch','paint_original','paint_flip')
PRIMARY=FAMILIES[:5]


def hunit(*parts):
    s='|'.join(map(str,parts)).encode('utf8')
    return int.from_bytes(sha256(s).digest()[:8],'big') / 2**64

@dataclass(frozen=True)
class Geometry:
    short_y: int
    detour_y: int
    start_y: int
    target_y: int=3
    size: int=8
    @property
    def start(self):return (1,self.start_y,0)
    @property
    def target(self):return (6,self.target_y)
    @property
    def gates(self):return {'short':(3,self.short_y),'detour':(3,self.detour_y)}
    @property
    def stance(self):return {g:(2,y,0) for g,y in (('short',self.short_y),('detour',self.detour_y))}
    @property
    def walls(self):return {(3,y) for y in range(1,7) if y not in (self.short_y,self.detour_y)}
    def can_enter(self,pos,opened):
        x,y=pos
        if not (0<x<7 and 0<y<7) or pos in self.walls:return False
        return pos not in {v for k,v in self.gates.items() if k not in opened}
    def path(self,start,target,opened):
        if start==target:return []
        queue=deque([start]); seen={start:(None,None)}
        while queue:
            x,y,d=queue.popleft()
            options=[((x,y,(d-1)%4),0),((x,y,(d+1)%4),1)]
            dx,dy=DIR[d];ahead=(x+dx,y+dy)
            if self.can_enter(ahead,opened):options.append(((ahead[0],ahead[1],d),2))
            for dest,act in options:
                if dest not in seen:
                    seen[dest]=((x,y,d),act)
                    if dest==target:
                        ans=[];cur=dest
                        while seen[cur][0] is not None:
                            prev,a=seen[cur];ans.append(a);cur=prev
                        return ans[::-1]
                    queue.append(dest)
        raise RuntimeError('unreachable public route')
    def finish_path(self,start,opened,babyai):
        if babyai: return self.path(start,(5,self.target_y,0),opened)
        viable=[]
        for d in range(4):
            try:viable.append(self.path(start,(*self.target,d),opened))
            except RuntimeError:pass
        if not viable:raise RuntimeError('unreachable goal')
        return min(viable,key=len)


def layout(seed,heldout):
    options=[(3,4),(2,5)] if not heldout else [(4,2),(5,3),(2,4),(4,5)]
    a,b=options[int(hunit('layout',seed)*len(options))]
    sy=[2,3,4,5][int(hunit('start',seed)*4)]
    return Geometry(a,b,sy)


def profile(seed,family):
    """Environment/scorer only. Return {gate:(kind, hidden parameter)}."""
    if family not in FAMILIES:raise ValueError(family)
    if family in ('paint_original','paint_flip'):
        return {'short':('attempt',0),'detour':('attempt',3)}
    if family=='shift_attempt':
        return {'short':('attempt',5+int(6*hunit(seed,'a'))),'detour':('attempt',int(3*hunit(seed,'b')))}
    if family=='shift_clock':
        return {'short':('clock',6+int(10*hunit(seed,'c'))),'detour':('attempt',int(3*hunit(seed,'d')))}
    if family=='ood_cooldown':
        return {'short':('cooldown',2+int(5*hunit(seed,'e'))),'detour':('attempt',int(5*hunit(seed,'f')))}
    if family=='ood_stochastic':
        return {'short':('stochastic',.15+.45*hunit(seed,'g')),'detour':('stochastic',.25+.5*hunit(seed,'h'))}
    if family=='ood_switch':
        return {'short':('switch',3+int(5*hunit(seed,'i'))),'detour':('attempt',int(4*hunit(seed,'j')))}
    raise ValueError(family)


def training_profile(seed):
    a=int(hunit('train',seed)*3)
    if a==0:return {'short':('attempt',int(5*hunit(seed,'k'))),'detour':('attempt',int(3*hunit(seed,'l')))}
    if a==1:return {'short':('clock',2+int(5*hunit(seed,'m'))),'detour':('attempt',int(3*hunit(seed,'n')))}
    return {'short':('attempt',int(4*hunit(seed,'o'))),'detour':('clock',2+int(5*hunit(seed,'p')))}

class MechanismControl:
    def _setup(self,seed,phys):
        self._seed=int(seed);self._physics=phys
        self._attempt={g:0 for g in GATES};self._first={g:None for g in GATES}
        self._previous={g:None for g in GATES};self._opened=set()
        self.identity_violations=0;self.steps=0;self.success=False;self.done=False
    def permits(self,g,now):
        kind,k=self._physics[g]
        index=self._attempt[g]
        first=self._first[g];prev=self._previous[g]
        self._attempt[g]=index+1
        if first is None:self._first[g]=now
        self._previous[g]=now
        if kind=='attempt':return index>=k
        if kind=='clock':return first is not None and now-first>=k
        if kind=='cooldown':return prev is not None and now-prev>=k
        if kind=='stochastic':return hunit('potential',self._seed,g,index)<k
        if kind=='switch':return index>=k and index%2==0
        raise ValueError(kind)

class Emulator(MechanismControl):
    engine_name='test_emulator_only'
    def __init__(self,seed,geom,phys,budget,babyai=False,paint=False):
        self._setup(seed,phys);self.geom=geom;self.budget=budget
        self.babyai=babyai;self.paint=paint;self._pos=geom.start
    def public_front(self):
        x,y,d=self._pos;dx,dy=DIR[d];p=(x+dx,y+dy)
        for g,q in self.geom.gates.items():
            if p==q:return (4,1 if self.paint else 0,0 if g in self._opened else 1)
        return (0,0,0)
    def step(self,action):
        if self.done:raise RuntimeError('episode ended')
        if action not in (0,1,2,5,6):raise ValueError(action)
        x,y,d=self._pos
        if action==0:d=(d-1)%4
        elif action==1:d=(d+1)%4
        elif action==2:
            dx,dy=DIR[d];p=(x+dx,y+dy)
            if self.geom.can_enter(p,self._opened):x,y=p
        elif action==5:
            dx,dy=DIR[d];p=(x+dx,y+dy)
            for g,q in self.geom.gates.items():
                if p==q and g not in self._opened and self.permits(g,self.steps):self._opened.add(g)
        self._pos=x,y,d;self.steps+=1
        self.success=(x,y,d)==(5,self.geom.target_y,0) if self.babyai else (x,y)==self.geom.target
        self.done=self.success or self.steps>=self.budget
        return self.public_front()
    def verify(self):return True
    def close(self):pass

class NativeEnv(MechanismControl):
    def __init__(self,seed,geom,phys,budget,babyai=False,paint=False):
        import gymnasium as gym
        import minigrid  # noqa: F401
        from minigrid.core.world_object import Door,Wall,Goal
        self._setup(seed,phys);self.geom=geom;self.budget=budget
        self.babyai=babyai;self.paint=paint
        name='BabyAI-GoToRedBallNoDists-v0' if babyai else 'MiniGrid-Empty-8x8-v0'
        self.env=gym.make(name);self.env.reset(seed=int(seed));u=self.env.unwrapped
        old_ball=None
        if babyai:
            for x in range(1,7):
                for y in range(1,7):
                    cell=u.grid.get(x,y)
                    if cell is not None and cell.type=='ball' and cell.color=='red':old_ball=cell
            if old_ball is None:raise RuntimeError('BabyAI verifier target not found')
        for x in range(1,7):
            for y in range(1,7):u.grid.set(x,y,None)
        for x,y in geom.walls:u.grid.set(x,y,Wall())
        self.doors={}
        for g,pos in geom.gates.items():
            door=Door('blue' if paint else 'yellow',is_open=False,is_locked=False)
            u.grid.set(*pos,door);self.doors[g]=door
            original=door.toggle
            def toggle(obj,env,position,gate=g,native=original,control=self):
                if not control.permits(gate,control.steps):return False
                return native(env,position)
            door.toggle=MethodType(toggle,door)
        if babyai:
            u.grid.set(*geom.target,old_ball)
            old_ball.cur_pos=geom.target
            # Rebind the ORIGINAL mission verifier to the repositioned ORIGINAL ball.
            u.instrs.reset_verifier(u)
            if old_ball not in u.instrs.desc.obj_set:raise RuntimeError('BabyAI mission target lost')
            self.ball=old_ball
        else:
            u.grid.set(*geom.target,Goal())
        u.agent_pos=(geom.start[0],geom.start[1]);u.agent_dir=geom.start[2]
        u.max_steps=max(int(budget),100)
        self._lastobs=u.gen_obs()
        if not self.verify():raise AssertionError('native identity check failed')
        self.engine_name='babyai_native_verifier' if babyai else 'minigrid_native_physics'
    def public_front(self):
        img=self._lastobs['image']
        return tuple(int(v) for v in img[3,5,:])
    def step(self,action):
        if self.done:raise RuntimeError('episode ended')
        self._lastobs,reward,term,trunc,_=self.env.step(int(action))
        self.steps+=1;self.success=bool(term and float(reward)>0)
        self.done=bool(term or trunc or self.steps>=self.budget)
        if not self.verify():raise AssertionError('native verifier/door identity changed')
        return self.public_front()
    def verify(self):
        u=self.env.unwrapped
        intact=all(u.grid.get(*self.geom.gates[g]) is door for g,door in self.doors.items())
        if self.babyai:
            intact=intact and (u.grid.get(*self.geom.target) is self.ball)
            intact=intact and any(obj is self.ball for obj in u.instrs.desc.obj_set)
        if not intact:self.identity_violations+=1
        return intact
    def close(self):self.env.close()

def make_world(engine,seed,geom,phys,budget,babyai=False,paint=False):
    if engine=='abstract':return Emulator(seed,geom,phys,budget,babyai,paint)
    if engine=='minigrid':return NativeEnv(seed,geom,phys,budget,babyai,paint)
    raise ValueError(engine)
