"""Regression cases from live Qwen3-VL schema failures; no synthetic objects may be invented."""
import json
import base64
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cockpit import photo_world

class Recovery044Tests(unittest.TestCase):
 def test_live_empty_objects_no_longer_throws(self):
  # Exact failure reported by the user's screenshot.
  o=photo_world.parse_scene_recoverable('{"scene_summary":"A visible living room","objects":[]}')
  self.assertEqual(o['objects'],[])
  self.assertEqual(o['extraction_status'],'unstructured')

 def test_scene_wrapper_and_percent_position(self):
  o=photo_world.parse_scene_recoverable(json.dumps({'scene':{'visible_objects':[
      {'label':'sofa','position':{'x':'73%','y':'64%'},'depth':'near'},
      {'label':'wall art','position':[.48,.25]}], 'description':'Sofa and wall art'}}))
  self.assertEqual(o['extraction_status'],'mapped')
  self.assertEqual(o['objects'][0]['x'],.73)
  self.assertEqual(o['objects'][1]['y'],.25)

 def test_missing_position_stays_unknown_and_is_not_fabricated(self):
  o=photo_world.parse_scene_recoverable('{"objects":["sofa", "chair"]}')
  self.assertEqual(o['extraction_status'],'unlocalized')
  self.assertEqual(o['objects'][0]['x'],None)
  self.assertEqual(o['objects'][0]['y'],None)

 def test_plain_text_object_list_is_unlocated(self):
  o=photo_world.parse_scene_recoverable('Visible objects: sofa, table, painting.')
  self.assertEqual(len(o['objects']),3)
  self.assertEqual(o['extraction_status'],'unlocalized')

 def test_arbitrary_prose_does_not_invent_objects(self):
  o=photo_world.parse_scene_recoverable('This image shows an indoor scene. I cannot estimate positions.')
  self.assertEqual(o['objects'],[])
  self.assertIn('indoor',o['scene_summary'])

 def test_invalid_numeric_world_coordinates_are_not_plotted(self):
  o=photo_world.parse_scene_recoverable('{"objects":[{"name":"sofa","x":52,"y":67}]}')
  self.assertEqual(o['objects'][0]['x'],None)
  self.assertEqual(o['objects'][0]['y'],None)
  self.assertEqual(o['extraction_status'],'unlocalized')

 def test_initial_empty_response_gets_one_repair_retry(self):
  first={'choices':[{'message':{'content':'{"objects":[],"scene_summary":"A room"}'}}]}
  second={'choices':[{'message':{'content':json.dumps({'objects':[{'name':'sofa','x':.6,'y':.7}]})}}]}
  from unittest.mock import MagicMock
  class DummyResponse:
   def __init__(self,v):self.value=v
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def read(self,n=None):return json.dumps(self.value).encode()
  responses=[DummyResponse(first),DummyResponse(second)]
  def urlopen(req,timeout=None):return responses.pop(0)
  body={'image_base64':base64.b64encode(b'\xff\xd8\xff'+b'a'*40).decode(), 'mission':'Describe room'}
  with patch.object(photo_world,'qwen_status',return_value={'connected':True,'model':'qwen-test'}),patch.object(photo_world.urllib.request,'urlopen',side_effect=urlopen) as mock:
   result=photo_world.qwen_scene_map(body)
  self.assertEqual(mock.call_count,2)
  self.assertEqual(result['scene']['objects'][0]['name'],'sofa')
  self.assertEqual(result['scene']['extraction_status'],'mapped')
  self.assertIsNone(result['proposal'])

 def test_second_invalid_reply_returns_graceful_partial_model_not_error(self):
  first={'choices':[{'message':{'content':'Visible objects: sofa, wall art'}}]}
  second={'choices':[{'message':{'content':'Unable to place these objects in image-relative coordinates'}}]}
  class DummyResponse:
   def __init__(self,v):self.value=v
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def read(self,n=None):return json.dumps(self.value).encode()
  responses=[DummyResponse(first),DummyResponse(second)]
  body={'image_base64':base64.b64encode(b'\xff\xd8\xff'+b'a'*40).decode(), 'mission':'Describe room'}
  with patch.object(photo_world,'qwen_status',return_value={'connected':True,'model':'qwen-test'}),patch.object(photo_world.urllib.request,'urlopen',side_effect=lambda req,timeout=None:responses.pop(0)):
   result=photo_world.qwen_scene_map(body)
  self.assertEqual(result['scene']['extraction_status'],'unlocalized')
  self.assertIsNone(result['scene']['objects'][0]['x'])

 def test_frontend_guards_against_null_locations(self):
  js=(Path(__file__).resolve().parents[1]/'static'/'app.js').read_text()
  self.assertIn('Number.isFinite(o.x)',js)
  self.assertIn('No reliable image-relative positions',js)
  self.assertIn('UNLOCATED OBJECTS · NO SPATIAL PLACEMENT',js)

if __name__=='__main__':unittest.main()
