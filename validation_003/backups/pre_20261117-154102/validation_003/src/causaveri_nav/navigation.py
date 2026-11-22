"""Local-observation-only spatial memory and orientation-aware planning.

Input must be the NORMAL MiniGrid symbolic partial observation (7x7x3), which is
part of the public agent observation space. No simulator global map/agent_pos is
read in this module. This is a structured-observation baseline; NOT evidence of
successful VLM perception or independently identified causal modeling.
"""
from __future__ import annotations
import heapq, re
from collections import Counter
from dataclasses import dataclass
import numpy as np

# minigrid/core/constants.py public stable encoding for the pinned 2.x series
UNSEEN, EMPTY, WALL, FLOOR, DOOR, KEY, BALL, BOX, GOAL, LAVA, AGENT = range(11)
OBJECTS={'key':KEY, 'ball':BALL, 'box':BOX, 'door':DOOR}
COLORS={'red':0,'green':1,'blue':2,'purple':3,'yellow':4,'grey':5}
DIR=((1,0),(0,1),(-1,0),(0,-1))
PASSABLE={EMPTY,FLOOR,GOAL,AGENT}

@dataclass(frozen=True)
class Tile:
    typ:int
    color:int=0
    state:int=0

class BeliefMap:
    def __init__(self):
        self.pos=(0,0)
        self.direction=0
        self.tiles:dict[tuple[int,int],Tile]={}
        self.visits=Counter()
        self.visits[self.pos]+=1
        self.steps=0
        self.carrying_key=False
        self.current_view=None
        self._front=Tile(UNSEEN)
        self._prev_action=None
        self.blocked=Counter()
        self.pickup_attempts=0
        self.toggle_attempts=0

    def observe(self, image, direction):
        arr=np.asarray(image)
        if arr.ndim!=3 or arr.shape[-1]!=3 or arr.shape[0]%2!=1:
            raise ValueError('Expected odd square symbolic MiniGrid partial observation with 3 channels')
        if arr.shape[0]!=arr.shape[1]:
            raise ValueError('Only square partial observations supported')
        self.current_view=arr
        self.direction=int(direction)
        n=arr.shape[0]; half=n//2
        dx,dy=DIR[self.direction]; rx,ry=-dy,dx
        for yy in range(n):
            for xx in range(n):
                obj,col,st=map(int,arr[xx,yy,:]) # MiniGrid: first axis is x
                if obj==UNSEEN:continue
                wx=self.pos[0]+dx*(n-1-yy)+rx*(xx-half)
                wy=self.pos[1]+dy*(n-1-yy)+ry*(xx-half)
                self.tiles[(wx,wy)]=Tile(obj,col,st)
        # Tile in front of agent at (half,n-2) in the egocentric view.
        self._front=Tile(*map(int,arr[half,n-2,:]))
        self.tiles[self.pos]=Tile(EMPTY)

    def front_pos(self):
        dx,dy=DIR[self.direction]
        return self.pos[0]+dx,self.pos[1]+dy

    def front(self): return self._front

    def on_action(self, action):
        action=int(action)
        front=self._front
        if action==0:self.direction=(self.direction-1)%4
        elif action==1:self.direction=(self.direction+1)%4
        elif action==2:
            if front.typ in PASSABLE or (front.typ==DOOR and front.state==0):
                self.pos=self.front_pos()
                self.visits[self.pos]+=1
            else:self.blocked[(self.pos,self.direction)]+=1
        elif action==3:
            self.pickup_attempts+=1
            if front.typ==KEY and not self.carrying_key:
                # This remains a prediction until corroborated by the next view.
                self.carrying_key=True
                self.tiles.pop(self.front_pos(),None)
        elif action==4:
            self.carrying_key=False
        elif action==5:
            self.toggle_attempts+=1
            if front.typ==DOOR and (front.state==1 or (front.state==2 and self.carrying_key)):
                self.tiles[self.front_pos()]=Tile(DOOR,front.color,0)
        self._prev_action=action
        self.steps+=1

    def walkable(self,pos):
        tile=self.tiles.get(pos)
        return tile is not None and (tile.typ in PASSABLE or (tile.typ==DOOR and tile.state==0))

class MissionPlanner:
    def __init__(self, model=None):
        self.model=model

    @staticmethod
    def goal(mission):
        text=str(mission).lower()
        verb='pickup' if 'pick up' in text else 'open' if 'open' in text or 'unlock' in text else 'goto'
        matches=re.findall(r'(red|green|blue|purple|yellow|grey)\s+(ball|box|key|door)',text)
        pair=matches[0] if matches else (None,None)
        return verb,pair

    def _success_cost(self,tile,carrying_key):
        if self.model is None:return 0.
        p=self.model.forward_probability(tile,carrying_key)
        return 2.0*(1.0-max(0.05,min(p,1.0)))

    def _shortest(self, m:BeliefMap):
        start=(m.pos[0],m.pos[1],m.direction)
        dist={start:0.};path={start:()};heap=[(0.,0,start)];tie=1
        while heap:
            cost,_,state=heapq.heappop(heap)
            if cost>dist[state]+1e-8:continue
            x,y,d=state
            candidates=[((x,y,(d-1)%4),0,1.),((x,y,(d+1)%4),1,1.)]
            dx,dy=DIR[d];nxt=(x+dx,y+dy)
            if m.walkable(nxt):
                tile=m.tiles[nxt]
                candidates.append(((nxt[0],nxt[1],d),2,1.+self._success_cost(tile,m.carrying_key)))
            for nxt_state,act,delta in candidates:
                new=cost+delta
                if new+1e-8<dist.get(nxt_state,float('inf')):
                    dist[nxt_state]=new;path[nxt_state]=path[state]+(act,)
                    heapq.heappush(heap,(new,tie,nxt_state));tie+=1
        return dist,path

    def _target(self,m:BeliefMap,mission):
        verb,pair=self.goal(mission)
        color_name,obj_name=pair
        obj_type=OBJECTS.get(obj_name)
        col=COLORS.get(color_name)
        if verb=='open':
            # An unlocked but closed door needs no key.
            unlocked_closed=[(p,t) for p,t in m.tiles.items() if t.typ==DOOR and t.state==1]
            if unlocked_closed:return 'toggle',unlocked_closed
            # For locked doors, first search for a suitable key.
            if not m.carrying_key:
                candidates=[(p,t) for p,t in m.tiles.items() if t.typ==KEY and (col is None or t.color==col)]
                if not candidates:candidates=[(p,t) for p,t in m.tiles.items() if t.typ==KEY]
                return 'pickup',candidates
            return 'toggle',[(p,t) for p,t in m.tiles.items() if t.typ==DOOR and t.state!=0]
        if verb=='pickup':
            return 'pickup',[(p,t) for p,t in m.tiles.items() if t.typ==obj_type and (col is None or t.color==col)]
        return 'goto',[(p,t) for p,t in m.tiles.items() if t.typ==obj_type and (col is None or t.color==col)]

    def act(self,m:BeliefMap,mission):
        if m.current_view is None:raise ValueError('Call observe first')
        dist,paths=self._shortest(m)
        operation,targets=self._target(m,mission)
        choices=[]
        for target,_ in targets:
            for d,(dx,dy) in enumerate(DIR):
                pose=(target[0]-dx,target[1]-dy,d)
                if pose in dist:
                    # Attain stance facing target, then perform interaction.
                    choices.append((dist[pose],len(paths[pose]),pose))
        if choices:
            _,_,pose=min(choices)
            plan=paths[pose]
            if plan:return int(plan[0]),'navigate_to_'+operation
            front=m.front()
            if operation=='pickup' and front.typ in (KEY,BALL,BOX):return 3,'pickup_target'
            if operation=='toggle' and front.typ==DOOR:return 5,'toggle_target'
            # GoTo success is triggered by facing the target, and "done" is unused.
            # We should have succeeded on the preceding orientation action.
            return 0,'already_facing_target_check_termination'
        # Explore reachable frontiers. An unobserved front tile is valuable;
        # penalize repeatedly visiting the same location/heading.
        best=None
        for pose,travel_cost in dist.items():
            x,y,d=pose;dx,dy=DIR[d];front=(x+dx,y+dy)
            if front in m.tiles:continue
            revisits=m.visits[(x,y)]
            ranking=(travel_cost+0.6*revisits+3*m.blocked.get(((x,y),d),0),len(paths[pose]),pose)
            if best is None or ranking<best[0]:best=(ranking,paths[pose])
        if best is not None:
            if best[1]:return int(best[1][0]),'explore_frontier'
            # Front tile unseen at current pose: rotate to reveal further view;
            # on next turn planning will refresh after a new observation.
            return 0,'explore_scan_left'
        # No reachable frontier. An explicit fallback is logged as incomplete.
        return 1,'no_reachable_frontier'
