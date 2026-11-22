"""Acceptance-first tests for an interactive, approval-gated CausaVeri demo cockpit."""
import json, sys, threading, unittest, urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agentstudio.core import FrozenEvidence
from cockpit.sim import DemoArena
from cockpit.orchestrator import MissionControl
from cockpit.web import make_cockpit_server

ROOT=Path(__file__).resolve().parents[1]

class TestArena(unittest.TestCase):
 def test_wall_collision_does_not_change_position(self):
  a=DemoArena();a.position=(1,1);a.heading=3
  before=a.position
  r=a.step(2)
  self.assertEqual(a.position,before);self.assertFalse(r['moved'])
 def test_four_step_wait_opens_cooldown_gate_only_after_retry(self):
  a=DemoArena();a.position=(8,6);a.heading=1
  p=a.step(5)
  self.assertFalse(p['gate_open']);self.assertEqual(p['intervention'],'first_probe_failed')
  for _ in range(3): a.step(7)
  self.assertFalse(a.step(5)['gate_open'])
  a.step(7);a.step(7);a.step(7);a.step(7)
  self.assertTrue(a.step(5)['gate_open'])
 def test_sim_state_has_explicit_simulated_source(self):
  a=DemoArena(); s=a.state()
  self.assertEqual(s['source'],'deterministic_local_simulator')
  self.assertNotIn('real_robot',s)

class TestOrchestration(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.ev=FrozenEvidence(ROOT/'evidence/Research038-Final-Results.zip')
 def test_execute_requires_token_and_explicit_confirmation(self):
  c=MissionControl(self.ev)
  p=c.plan('Reach the red marker')
  first=c.snapshot()['arena']['position']
  with self.assertRaises(ValueError):c.approve('bad',True)
  with self.assertRaises(ValueError):c.approve(p['token'],False)
  self.assertEqual(c.snapshot()['arena']['position'],first)
  c.approve(p['token'],True)
  with self.assertRaises(ValueError):c.approve(p['token'],True)
 def test_six_roles_produce_reasoned_outputs(self):
  c=MissionControl(self.ev)
  p=c.plan('Reach the red marker')
  self.assertEqual(len(p['agents']),6)
  self.assertTrue(all(x['reason'] for x in p['agents']))
  self.assertIn('Qwen',c.snapshot()['integration']['qwen']['label'])
 def test_batch_is_bounded_and_requires_explicit_arm(self):
  c=MissionControl(self.ev);p=c.plan('Reach red marker')
  with self.assertRaises(ValueError):c.run_batch(p['token'],25,True)
  with self.assertRaises(ValueError):c.run_batch(p['token'],10,False)
  self.assertEqual(c.snapshot()['arena']['ticks'],0)
  b=c.run_batch(p['token'],10,True)
  self.assertLessEqual(b['steps_executed'],10)
  self.assertEqual(len(c.snapshot()['events'])>0,True)
 def test_complete_mission_from_planner_without_oracle_actions(self):
  c=MissionControl(self.ev);p=c.plan('Find and reach red marker')
  for i in range(15):
   if c.snapshot()['arena']['success']:break
   b=c.run_batch(p['token'],24,True)
   if c.snapshot()['arena']['success']:break
   p=c.plan('Find and reach red marker')
  self.assertTrue(c.snapshot()['arena']['success'])
  self.assertGreater(c.snapshot()['metrics']['executed_actions'],0)
  self.assertGreater(c.snapshot()['metrics']['agent_decisions'],0)
  self.assertIn('first_probe_failed',[r.get('intervention') for r in c.snapshot()['events']])
 def test_qwen_proposal_cannot_execute_without_approval_and_safety(self):
  c=MissionControl(self.ev);c.arena.position=(1,1);c.arena.heading=3
  p=c.propose_external(2,'test model forward','Qwen3-VL')
  self.assertFalse(p['safe'])
  with self.assertRaises(ValueError):c.approve(p['token'],True)
  self.assertEqual(c.snapshot()['arena']['position'],[1,1])
  q=c.propose_external(1,'turn to inspect','Qwen3-VL')
  c.approve(q['token'],True)
  self.assertEqual(c.snapshot()['metrics']['qwen_executed'],1)
 def test_frozen_evidence_untouched(self):
  import hashlib
  src=ROOT/'evidence/Research038-Final-Results.zip'
  original=hashlib.sha256(src.read_bytes()).hexdigest()
  c=MissionControl(self.ev);p=c.plan('demo');c.approve(p['token'],True)
  self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(),original)

class TestServer(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.ev=FrozenEvidence(ROOT/'evidence/Research038-Final-Results.zip')
 def test_server_rejects_non_loopback(self):
  with self.assertRaises(ValueError):make_cockpit_server(self.ev,'0.0.0.0',0)
 def test_api_serves_ui_and_gated_execution(self):
  server=make_cockpit_server(self.ev,'127.0.0.1',0)
  t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  url='http://127.0.0.1:'+str(server.server_port)
  def post(path,obj):
   req=urllib.request.Request(url+path,data=json.dumps(obj).encode(),headers={'Content-Type':'application/json'},method='POST')
   return json.load(urllib.request.urlopen(req,timeout=3))
  try:
   self.assertIn(b'Command Center',urllib.request.urlopen(url+'/').read())
   self.assertEqual(json.load(urllib.request.urlopen(url+'/api/health'))['application'],'CausaVeri Mission Cockpit')
   s=json.load(urllib.request.urlopen(url+'/api/state'))
   self.assertEqual(s['evidence']['verified_files'],39)
   p=post('/api/mission/plan',{'mission':'Reach marker'})
   self.assertEqual(len(p['agents']),6)
   executed=post('/api/mission/approve',{'token':p['token'],'confirmed':True})
   self.assertEqual(executed['arena']['ticks'],1)
   self.assertIn('source',json.load(urllib.request.urlopen(url+'/api/summary')))
  finally:
   server.shutdown();server.server_close();t.join(timeout=2)

if __name__=='__main__': unittest.main()

# More security and attribution checks, independent of live model availability.
class TestSecurityAndAttribution(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.ev=FrozenEvidence(ROOT/'evidence/Research038-Final-Results.zip')
 def test_replaced_proposal_invalidates_old_token(self):
  c=MissionControl(self.ev)
  old=c.plan('Reach the red marker')
  new=c.plan('Reach the red marker')
  self.assertNotEqual(old['token'],new['token'])
  with self.assertRaises(ValueError):c.approve(old['token'],True)
 def test_stop_rejects_pending_action_until_replanning(self):
  c=MissionControl(self.ev)
  token=c.plan('Reach the marker')['token']
  c.stop()
  with self.assertRaises(ValueError):c.approve(token,True)
  self.assertEqual(c.snapshot()['arena']['ticks'],0)
  new=c.plan('Reach the marker')
  c.approve(new['token'],True)
  self.assertEqual(c.snapshot()['arena']['ticks'],1)
 def test_server_origin_gate_rejects_cross_site_json(self):
  import urllib.error
  server=make_cockpit_server(self.ev,'127.0.0.1',0)
  t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  try:
   url='http://127.0.0.1:'+str(server.server_port)
   req=urllib.request.Request(url+'/api/mission/plan',data=json.dumps({'mission':'move'}).encode(),
       headers={'Content-Type':'application/json','Origin':'https://evil.example'},method='POST')
   with self.assertRaises(urllib.error.HTTPError) as ctx:urllib.request.urlopen(req)
   self.assertEqual(ctx.exception.code,400)
   self.assertEqual(server.control.snapshot()['arena']['ticks'],0)
  finally:server.shutdown();server.server_close();t.join(timeout=2)
 def test_qwen_uploaded_image_review_only_does_not_create_pending_action(self):
  from unittest.mock import patch
  server=make_cockpit_server(self.ev,'127.0.0.1',0)
  t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  try:
   url='http://127.0.0.1:'+str(server.server_port)
   model_reply={'suggestion':{'action':2,'reason':'go','valid':True},'action_name':'Move forward','model':'mocked Qwen'}
   with patch('cockpit.web.qwen_propose',return_value=model_reply):
    req=urllib.request.Request(url+'/api/qwen/propose',data=json.dumps({'review_only':True}).encode(),
          headers={'Content-Type':'application/json'},method='POST')
    out=json.load(urllib.request.urlopen(req))
   self.assertIsNone(out['proposal'])
   self.assertIsNone(server.control.snapshot()['pending'])
  finally:server.shutdown();server.server_close();t.join(timeout=2)
 def test_qwen_arena_proposal_is_approval_gated(self):
  from unittest.mock import patch
  server=make_cockpit_server(self.ev,'127.0.0.1',0)
  t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  try:
   url='http://127.0.0.1:'+str(server.server_port)
   model_reply={'suggestion':{'action':1,'reason':'turn to navigate','valid':True},'action_name':'Turn right','model':'mocked Qwen'}
   with patch('cockpit.web.qwen_propose',return_value=model_reply):
    req=urllib.request.Request(url+'/api/qwen/propose',data=b'{}',headers={'Content-Type':'application/json'},method='POST')
    out=json.load(urllib.request.urlopen(req))
   self.assertEqual(server.control.snapshot()['arena']['ticks'],0)
   self.assertEqual(out['proposal']['source'],'Qwen3-VL')
   req=urllib.request.Request(url+'/api/mission/approve',data=json.dumps({'token':out['proposal']['token'],'confirmed':True}).encode(),headers={'Content-Type':'application/json'},method='POST')
   result=json.load(urllib.request.urlopen(req))
   self.assertEqual(result['arena']['ticks'],1)
   self.assertEqual(result['metrics']['qwen_executed'],1)
  finally:server.shutdown();server.server_close();t.join(timeout=2)
