"""Explicitly simulated grid arena. No real robot, ROS, SLAM or physical camera involved."""
from __future__ import annotations
from collections import deque

DIRECTIONS=((0,-1),(1,0),(0,1),(-1,0))
ACTION_NAMES={0:'Turn left',1:'Turn right',2:'Move forward',3:'Pick up',4:'Drop',5:'Toggle gate',6:'Done',7:'Wait one step'}

class DemoArena:
 W,H=18,13
 GATE=(9,6)
 GOAL=(14,3)
 START=(3,9)
 def __init__(self):
  self.walls={(x,y) for x in range(self.W) for y in range(self.H) if x in (0,self.W-1) or y in (0,self.H-1)}
  self.walls|={(9,y) for y in range(1,self.H-1) if y!=6}
  self.walls|={(5,y) for y in range(2,6)}
  self.walls|={(12,9),(13,9),(13,10)}
  self.obstacles={(7,9),(14,9)}
  self.reset()
 def reset(self):
  self.position=self.START;self.heading=0
  self.ticks=0;self.gate_open=False;self.gate_armed=False;self.wait_count=0
  self.goal_reached=False;self.blocked_forwards=0
  self.last_action='Ready';self.last_event='Simulation initialized'
 def passable(self,pos,allow_gate=False):
  x,y=pos
  return 0<=x<self.W and 0<=y<self.H and pos not in self.walls and pos not in self.obstacles and (pos!=self.GATE or self.gate_open or allow_gate)
 def ahead(self):
  dx,dy=DIRECTIONS[self.heading];x,y=self.position
  return (x+dx,y+dy)
 def step(self,action):
  if type(action)!=int or action not in ACTION_NAMES:raise ValueError('Action ID must be an integer from 0 to 7')
  if self.ticks>=240:raise ValueError('Demo reached its 240-action limit. Reset to continue.')
  self.ticks+=1
  event='';moved=False;intervention=None
  if action==0:self.heading=(self.heading-1)%4;event='Turned left'
  elif action==1:self.heading=(self.heading+1)%4;event='Turned right'
  elif action==2:
   target=self.ahead()
   if self.passable(target):
    self.position=target;moved=True;event='Moved to '+str(target)
   else:
    self.blocked_forwards+=1;event='Forward blocked by simulator geometry'
  elif action==5:
   if self.ahead()!=self.GATE:event='No gate in front: interaction ineffective'
   elif self.gate_open:event='Gate already open'
   elif not self.gate_armed:
    self.gate_armed=True;self.wait_count=0
    intervention='first_probe_failed';event='First gate probe failed; cooldown starts'
   elif self.wait_count<4:
    self.wait_count=0;intervention='premature_retry_failed'
    event='Retry too early; wait count reset'
   else:
    self.gate_open=True;intervention='delayed_retry_opened';event='Gate opened following delayed probe'
  elif action==7:
   if self.gate_armed and not self.gate_open:self.wait_count+=1
   event='Waited one simulator step'
  elif action==6:event='Done signal recorded; no robot action'
  else:event='Object manipulation is not enabled in this demo arena'
  if self.position==self.GOAL:self.goal_reached=True
  self.last_action=ACTION_NAMES[action];self.last_event=event
  return {'action':action,'name':ACTION_NAMES[action], 'moved':moved,
          'gate_open':self.gate_open,'success':self.goal_reached,'intervention':intervention,
          'message':event,'ticks':self.ticks}
 def shortest_path(self):
  origin=self.position;goal=self.GOAL;queue=deque([origin]);previous={origin:None}
  while queue:
   pos=queue.popleft()
   if pos==goal:break
   for dx,dy in DIRECTIONS:
    other=(pos[0]+dx,pos[1]+dy)
    if other not in previous and self.passable(other,allow_gate=True):
     previous[other]=pos;queue.append(other)
  if goal not in previous:return []
  path=[];cur=goal
  while cur is not None:
   path.append(cur);cur=previous[cur]
  return path[::-1]
 def visible(self):
  """Simulator-derived simplified forward-field descriptors, not real RGB inference."""
  x,y=self.position;dx,dy=DIRECTIONS[self.heading]
  cells=[]
  for d in range(1,6):
   p=(x+dx*d,y+dy*d)
   kind=('wall' if p in self.walls else 'door' if p==self.GATE and not self.gate_open else
         'obstacle' if p in self.obstacles else 'goal' if p==self.GOAL else 'floor')
   cells.append({'distance':d,'kind':kind})
   if kind in ('wall','door','obstacle'):break
  return cells
 def state(self):
  path=self.shortest_path()
  return {'source':'deterministic_local_simulator','width':self.W,'height':self.H,
          'walls':[list(p) for p in sorted(self.walls)],
          'obstacles':[list(p) for p in sorted(self.obstacles)],
          'gate':list(self.GATE),'goal':list(self.GOAL),'position':list(self.position),
          'heading':self.heading,'ticks':self.ticks,'gate_open':self.gate_open,
          'gate_armed':self.gate_armed,'wait_count':self.wait_count,
          'success':self.goal_reached,'visible':self.visible(),'route':[list(p) for p in path],
          'telemetry':{'speed':'0.0 m/s (discrete demo)','battery_percent':round(max(0,100-.09*self.ticks),1),
                       'blocked_forward':self.blocked_forwards,'distance_to_goal_cells':max(0,len(path)-1),
                       'heading_degrees':self.heading*90,'last_action':self.last_action}}
