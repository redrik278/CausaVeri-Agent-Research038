"""Photo-derived semantic scene model (NOT metric SLAM), with safe backend and UI."""
import base64
import json
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agentstudio.core import FrozenEvidence
from cockpit.web import make_cockpit_server

ROOT=Path(__file__).resolve().parents[1]
SAMPLE={'objects':[
 {'id':'sofa','name':'sofa','category':'furniture','x':0.72,'y':0.69,'depth':'near','confidence':'medium'},
 {'id':'painting','name':'painting','category':'decor','x':0.52,'y':0.21,'depth':'far','confidence':'low'},
], 'walkable_areas':['Visible floor in lower center, partly occluded'],
   'relationships':[{'subject':'painting','relation':'above','object':'sofa'}],
   'scene_summary':'Living room with visible sofa and wall art',
   'uncertainties':['No verified floor dimensions','Unseen space behind camera']}
class PhotoWorldTest(unittest.TestCase):
 def test_extract_json_from_fenced_qwen_reply_without_fabricating_facts(self):
  from cockpit.photo_world import parse_scene_response
  parsed=parse_scene_response('```json\n'+json.dumps(SAMPLE)+'\n```')
  self.assertEqual(parsed['objects'][0]['name'],'sofa')
  self.assertEqual(parsed['coordinate_system'],'image_relative_not_metric')
  self.assertEqual(parsed['objects'][0]['x'],0.72)
  self.assertEqual(parsed['geometry_status'],'unverified_approximate')
  self.assertNotIn('walls',parsed)
 def test_rejects_wrong_coordinates_and_maliciously_long_content(self):
  from cockpit.photo_world import parse_scene_response
  bad=dict(SAMPLE);bad['objects']=[dict(SAMPLE['objects'][0],x=5)]
  with self.assertRaises(ValueError):parse_scene_response(json.dumps(bad))
  with self.assertRaises(ValueError):parse_scene_response('x'*100000)
 def test_limits_objects_and_relationships_to_detected_ids(self):
  from cockpit.photo_world import parse_scene_response
  bad=dict(SAMPLE);bad['relationships']=[{'subject':'phantom','relation':'on','object':'sofa'}]
  parsed=parse_scene_response(json.dumps(bad))
  self.assertEqual(parsed['relationships'],[])
  self.assertLessEqual(len(parsed['objects']),12)
 def test_uploaded_photo_endpoint_does_not_create_executable_simulator_proposal(self):
  from cockpit.web import make_cockpit_server
  ev=FrozenEvidence(ROOT/'evidence/Research038-Final-Results.zip')
  server=make_cockpit_server(ev,'127.0.0.1',0)
  t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  try:
   with patch('cockpit.web.qwen_scene_map',return_value={'model':'local-qwen','scene':{'objects':SAMPLE['objects'],'coordinate_system':'image_relative_not_metric'},'proposal':None}):
    body={'image_base64':base64.b64encode(b'\x89PNG\r\n\x1a\n' + b'0'*100).decode(),'mission':'Analyze objects'}
    req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/api/photo/world-model',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'},method='POST')
    result=json.load(urllib.request.urlopen(req,timeout=3))
   self.assertIsNone(result['proposal'])
   self.assertEqual(result['scene']['coordinate_system'],'image_relative_not_metric')
   self.assertIsNone(server.control.snapshot()['pending'])
   self.assertEqual(server.control.snapshot()['metrics']['executed_actions'],0)
  finally:server.shutdown();server.server_close();t.join(timeout=3)
 def test_ui_has_two_separate_world_modes_and_photo_renderer(self):
  html=(ROOT/'static/index.html').read_text(encoding='utf-8')
  js=(ROOT/'static/app.js').read_text(encoding='utf-8')
  self.assertIn('id="photo-world"',html)
  self.assertIn('id="photo-world-canvas"',html)
  self.assertIn('id="world-mode-photo"',html)
  self.assertIn('id="world-mode-sim"',html)
  self.assertIn('api/photo/world-model',js)
  self.assertIn('drawPhotoWorld',js)
 def test_evidence_archive_byte_identical(self):
  import hashlib
  ev=ROOT/'evidence/Research038-Final-Results.zip'
  self.assertEqual(hashlib.sha256(ev.read_bytes()).hexdigest(),'46e9dd9ec4a4f7a444f6512f9e4604636a7b60c0bd9085ad4e5de66f8059d861')

if __name__=='__main__':unittest.main()
