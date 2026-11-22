"""Managed model readiness must reach Cockpit UI and actual HTTP responses."""
import json
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import MagicMock
from agentstudio.core import FrozenEvidence
from cockpit.web import make_cockpit_server

STATIC=Path(__file__).resolve().parents[1]/'static'
EVIDENCE=Path(__file__).resolve().parents[1]/'evidence'/'Research038-Final-Results.zip'

class ManagedHttpTest(unittest.TestCase):
 def test_managed_state_is_served_by_public_local_endpoints(self):
  fake=MagicMock()
  fake.status.return_value={'connected':False,'state':'warming','detail':'Loading Qwen3-VL multimodal weights','managed':True,'automatic':True,'model':None}
  ev=FrozenEvidence(EVIDENCE)
  server=make_cockpit_server(ev,'127.0.0.1',0,qwen_manager=fake)
  thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
  try:
   base=f'http://127.0.0.1:{server.server_port}'
   with urllib.request.urlopen(base+'/api/qwen/status',timeout=2) as r: status=json.load(r)
   with urllib.request.urlopen(base+'/api/state',timeout=2) as r: state=json.load(r)
   with urllib.request.urlopen(base+'/api/health',timeout=2) as r: health=json.load(r)
   self.assertEqual(status['state'],'warming')
   self.assertEqual(state['integration']['qwen']['state'],'warming')
   self.assertFalse(health['qwen_ready'])
   fake.status.assert_called()
  finally:server.shutdown();server.server_close();thread.join(timeout=2)

 def test_visual_page_explains_automatic_qwen_loading(self):
  html=(STATIC/'index.html').read_text(encoding='utf-8')
  js=(STATIC/'app.js').read_text(encoding='utf-8')
  self.assertIn('id="qwen-supervisor"',html)
  self.assertIn('AUTO STARTING',js)
  self.assertIn("q.detail",js)
  self.assertIn('Mission Cockpit 042',html)

if __name__=='__main__':unittest.main()
