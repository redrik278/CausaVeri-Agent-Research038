"""Six transparent functional agents connected to an approval-gated local simulator."""
from __future__ import annotations
import secrets,time,threading
from .sim import DemoArena,DIRECTIONS,ACTION_NAMES
from agentstudio.core import diagnose

ROLES=('Vision','Planner','Mechanism','Safety','Executor','Auditor')

class MissionControl:
 def __init__(self,evidence):
  self.evidence=evidence;self.arena=DemoArena();self.lock=threading.RLock()
  self.mission='Reach the red marker beyond the gate';self.pending=None
  self.events=[];self.observations=[];self.planned=0;self.executed=0
  self.qwen_executed=0;self.stopped=False
 def _event(self,kind,text,**extra):
  row={'index':len(self.events)+1,'at':time.strftime('%H:%M:%S'),'type':kind,'message':text,**extra}
  self.events.append(row)
  if len(self.events)>300:self.events=self.events[-300:]
  return row
 def _next(self):
  a=self.arena
  if a.goal_reached:return (6,'Red marker reached; end navigation')
  path=a.shortest_path()
  if len(path)<2:return (7,'No route to the target; hold position')
  neighbor=path[1];delta=(neighbor[0]-a.position[0],neighbor[1]-a.position[1])
  direction=DIRECTIONS.index(delta)
  if a.heading!=direction:
   turn=(direction-a.heading)%4
   return ((1 if turn in (1,2) else 0), 'Rotate toward next waypoint '+str(neighbor))
  if neighbor==a.GATE and not a.gate_open:
   if not a.gate_armed:return 5,'Probe closed gate to activate cooldown'
   if a.wait_count<4:return 7,'Wait for gate cooldown; observed waits '+str(a.wait_count)+'/4'
   return 5,'Retry the gate following four observed wait actions'
  return (2,'Advance along shortest permitted simulator route')
 def _safety(self,action):
  if action==2 and not self.arena.passable(self.arena.ahead()):
   return False,'Blocked cell immediately ahead; execution vetoed'
  if action==5 and self.arena.ahead()!=self.arena.GATE:
   return False,'No valid interactive gate directly ahead'
  if self.arena.ticks>=240:return False,'240-action demonstration limit reached'
  return True,'Action permitted in local demo arena'
 def _proposal(self,action,reason,source):
  safe,safety_reason=self._safety(action)
  diagnosis=diagnose(self.evidence,self.observations)
  path=self.arena.shortest_path()
  agent_rows=[
   {'name':'Vision','state':'SIMULATION','reason':'Reads '+str(len(self.arena.visible()))+' simulator-visible cells (not a physical camera)'},
   {'name':'Planner','state':'READY','reason':reason if source=='planner' else 'Waypoint path has '+str(len(path))+' nodes; external proposal reviewed'},
   {'name':'Mechanism','state':'CLOSED SET','reason':'Frozen intervention posterior favors '+diagnosis['top_mechanism']+'; next informative wait '+str(diagnosis['next_probe']['wait'])},
   {'name':'Safety','state':'PASS' if safe else 'VETO','reason':safety_reason},
   {'name':'Executor','state':'AWAITING APPROVAL','reason':'No simulator action until explicit human approval'},
   {'name':'Auditor','state':'READY','reason':'Append attributed action log; Research 038 remains immutable'}]
  self.planned+=1
  self.pending={'token':secrets.token_urlsafe(20),'action':action,'name':ACTION_NAMES[action],
                'reason':str(reason)[:400],'source':source,'safe':safe,'safety_reason':safety_reason,
                'agents':agent_rows,'planned_at_tick':self.arena.ticks}
  self._event('proposal',source+' proposed '+ACTION_NAMES[action],source=source,action=action,safe=safe)
  return dict(self.pending)
 def plan(self,mission):
  with self.lock:
   if not isinstance(mission,str) or not 1<=len(mission.strip())<=400:raise ValueError('Mission needs 1–400 characters')
   self.mission=mission.strip();self.stopped=False
   action,reason=self._next()
   return self._proposal(action,reason,'planner')
 def propose_external(self,action,reason,source='Qwen3-VL'):
  with self.lock:
   if type(action)!=int or action not in range(7):raise ValueError('External model action must be integer 0–6')
   if source!='Qwen3-VL':raise ValueError('External model attribution must be Qwen3-VL')
   return self._proposal(action,str(reason)[:400],source)
 def _execute_pending(self):
  item=self.pending
  if item is None:raise ValueError('No pending action to execute')
  if not item['safe']:raise ValueError('Safety agent vetoed this action; no execution occurred')
  if self.stopped:raise ValueError('Mission stopped; plan again before execution')
  if item['planned_at_tick']!=self.arena.ticks:raise ValueError('Proposal is stale; replan')
  result=self.arena.step(item['action'])
  self.executed+=1
  if item['source']=='Qwen3-VL':self.qwen_executed+=1
  self._event('executed',result['message'],source=item['source'],action=item['action'],
              intervention=result['intervention'],success=result['success'])
  if result['intervention']=='first_probe_failed':self.observations.append({'wait':0,'opened':False})
  if result['intervention']=='delayed_retry_opened':self.observations.append({'wait':4,'opened':True})
  self.pending=None
  return result
 def approve(self,token,confirmed):
  with self.lock:
   if confirmed is not True:raise ValueError('Explicit human confirmation is required')
   if not isinstance(token,str) or not self.pending or not secrets.compare_digest(token,self.pending['token']):
    raise ValueError('Invalid or already-used approval token')
   self._execute_pending()
   return self.snapshot()
 def run_batch(self,token,max_steps,confirmed):
  with self.lock:
   if type(max_steps)!=int or not 1<=max_steps<=24:raise ValueError('Batch must be 1–24 steps')
   if confirmed is not True:raise ValueError('Explicit human batch authorization required')
   if not isinstance(token,str) or not self.pending or not secrets.compare_digest(token,self.pending['token']):
    raise ValueError('Invalid or already-used approval token')
   count=0
   while count<max_steps:
    if self.pending is None:
     action,reason=self._next()
     self._proposal(action,reason,'planner')
    if not self.pending['safe']:break
    self._execute_pending();count+=1
    if self.arena.goal_reached or self.stopped:break
   s=self.snapshot();s['steps_executed']=count
   return s
 def stop(self):
  with self.lock:
   self.pending=None;self.stopped=True;self._event('stop','Operator stopped mission; pending approvals invalidated')
   return self.snapshot()
 def reset(self,confirmed):
  with self.lock:
   if confirmed is not True:raise ValueError('Reset requires explicit confirmation')
   self.arena.reset();self.pending=None;self.stopped=False;self.observations=[]
   self._event('reset','Local simulator reset; frozen evidence unchanged')
   return self.snapshot()
 def manual(self,action,confirmed):
  with self.lock:
   if confirmed is not True:raise ValueError('Manual teleoperation requires confirmation')
   if type(action)!=int or action not in ACTION_NAMES:raise ValueError('Unknown simulator action')
   prop=self._proposal(action,'Human selected manual simulator command','manual')
   if not prop['safe']:raise ValueError(prop['safety_reason'])
   self._execute_pending();return self.snapshot()
 def snapshot(self):
  with self.lock:
   return {'application':'CausaVeri Mission Cockpit',
           'arena':self.arena.state(),'mission':self.mission,'pending':self.pending,
           'events':self.events[-80:],'observations':list(self.observations),
           'mechanism':diagnose(self.evidence,self.observations),
           'metrics':{'agent_decisions':self.planned,'executed_actions':self.executed,
                      'qwen_executed':self.qwen_executed,'intervention_observations':len(self.observations)},
           'integration':{'robot':{'connected':False,'label':'No robot / ROS bridge connected'},
                          'qwen':{'connected':False,'label':'Qwen3-VL at localhost:18888 (optional)'},
                          'evidence':{'verified':True,'label':'Research 038 · SHA-256 freeze verified'}},
           'evidence':{'run_id':self.evidence.status['run_id'],'verified_files':self.evidence.checks['checked'],
                       'verdict':self.evidence.status['scientific_verdict']},
           'mode':'LOCAL SIMULATOR — NOT A REAL ROBOT', 'stopped':self.stopped}
