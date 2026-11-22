import sys, unittest, tempfile, zipfile, shutil, json, os, urllib.request, threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agentstudio.core import FrozenEvidence, diagnose, parse_qwen_reply, inspect_claims, validate_observations
from agentstudio.server import make_server, qwen_propose, _handoff
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'evidence'/'Research038-Final-Results.zip'

class FrozenTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.ev=FrozenEvidence(EVIDENCE)
 def test_all_39_freeze_hashes(self):
  v=self.ev.verify();self.assertEqual(v['checked'],39);self.assertEqual(v['failed'],[])
 def test_evidence_not_scientific_fully_approved(self):
  s=self.ev.summary();self.assertEqual(s['execution_complete'],True);self.assertEqual(s['scientific_verdict'],'NO_GO_FOR_ALL_ORIGINAL_CLAIMS')
  self.assertEqual(s['native']['guarded']['successes'],200);self.assertEqual(s['native']['generic42']['successes'],200)
 def test_reference_rates_are_from_real_300_interventions(self):
  self.assertEqual(len(self.ev.interventions),300)
  self.assertEqual(self.ev.rates['cooldown_hazard'][4],1)
  self.assertEqual(self.ev.rates['cross_probe'][8],0)
 def test_cooldown_diagnosis_positive_wait4(self):
  result=diagnose(self.ev,[{'wait':4,'opened':True}]);self.assertEqual(result['top_mechanism'],'cooldown_hazard')
  self.assertGreater(result['posterior']['cooldown_hazard'],.65)
 def test_identifiability_not_overclaimed_for_negative(self):
  r=diagnose(self.ev,[{'wait':0,'opened':False},{'wait':4,'opened':False},{'wait':8,'opened':False}]);self.assertEqual(r['identification_level'],'closed_set_diagnostic_only')
  self.assertAlmostEqual(r['posterior']['cross_probe'],r['posterior']['two_cause'],places=8)
 def test_input_validation_and_limit(self):
  with self.assertRaises(ValueError):validate_observations([{'wait':3,'opened':True}])
  with self.assertRaises(ValueError):validate_observations([{'wait':4,'opened':1}])
  with self.assertRaises(ValueError):validate_observations([{'wait':0,'opened':False}]*41)
 def test_ask_evidence_has_source_anchors(self):
  result=inspect_claims(self.ev,'qwen external camera')
  self.assertTrue(result['matches']);self.assertIn('source',result['matches'][0])
  self.assertIn('NO_GO',result['verdict'])
 def test_raw_qwen_output_parser_rejects_out_of_range(self):
  self.assertEqual(parse_qwen_reply('{"action":2,"reason":"advance"}')['action'],2)
  self.assertIsNone(parse_qwen_reply('{"action":12}')['action'])
  self.assertIsNone(parse_qwen_reply('no json') ['action'])
  self.assertIsNone(parse_qwen_reply('{"action":true}')['action'])
 def test_archive_mutation_is_caught(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'bad.zip'
   with zipfile.ZipFile(EVIDENCE) as src,zipfile.ZipFile(p,'w') as dst:
    for x in src.infolist():
     dat=src.read(x.filename)
     if x.filename.endswith('CLAIM_MATRIX038.csv'):dat=b'corrupt evidence'
     dst.writestr(x,dat)
   with self.assertRaises(ValueError):FrozenEvidence(p)
 def test_live_qwen_rejects_nonimage_and_offline(self):
  with self.assertRaises(ValueError):qwen_propose({'mission':'go forward','image_base64':'not a real image'})
  image=b'\x89PNG\r\n\x1a\n'+b'fake-data-for-validation'
  import base64
  payload={'mission':'navigate','image_base64':base64.b64encode(image).decode(),'history':[]}
  with patch('agentstudio.server.qwen_status',return_value={'connected':False,'model':None}):
   with self.assertRaises(ConnectionError):qwen_propose(payload)
 def test_handoff_is_traceable_and_not_manuscript(self):
  text=_handoff(self.ev,{'observations':[{'wait':4,'opened':True}],
                           'approved_actions':[{'action':0}], 'question':'Qwen reliability'})
  self.assertIn('Source:',text)
  self.assertIn('not executed',text)
  self.assertIn('not** new scientific validation',text)
 def test_server_loopback_required(self):
  with self.assertRaises(ValueError):make_server(self.ev,'0.0.0.0',0)
 def test_web_server_live_api(self):
  server=make_server(self.ev,'127.0.0.1',0)
  t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  try:
   url='http://127.0.0.1:'+str(server.server_port)
   h=json.loads(urllib.request.urlopen(url+'/api/health').read())
   self.assertEqual(h['application'],'CausaVeri Agent Studio')
   request=urllib.request.Request(url+'/api/diagnose',data=json.dumps({'observations':[{'wait':4,'opened':True}]}).encode(),headers={'Content-Type':'application/json'},method='POST')
   out=json.loads(urllib.request.urlopen(request).read());self.assertEqual(out['top_mechanism'],'cooldown_hazard')
   self.assertIn(b'CausaVeri',urllib.request.urlopen(url+'/').read())
  finally:
   server.shutdown();server.server_close();t.join(timeout=2)

if __name__=='__main__':unittest.main()
