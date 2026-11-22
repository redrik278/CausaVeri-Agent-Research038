import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from causaveri_nav007.vision import (
    parse_front, parse_action, annotated_rgb, front_rect, front_image,
    combined_image, image_hash
)
from causaveri_nav007.runner import (run_rgb_only,run_grounding_audit,
    experiment_summary,HybridFrontAdapter)


class MiniEnvironment:
    def __init__(self):
        self.unwrapped=self
        self.agent_pos=(0,0)
        self.max_steps=10
        self.closed=False
    def reset(self,seed=None):
        return {'mission':'go to the red ball'},{}
    def step(self,action):
        self.agent_pos=(1,0)
        return {'mission':'go to the red ball'},1.0,True,False,{}
    def close(self):self.closed=True

class FakeClient:
    def __init__(self): self.history=[]
    def decide_action(self,rgb,mission,history):
        self.history.append((np.array(rgb).shape,mission,history.copy()))
        return {'valid':True,'action':2,'reason':'forward','transport_error':None,
                'raw':'{"action":"forward"}'}
    def classify_front(self,rgb,mission,variant):
        return {'front_type':'wall' if variant=='full' else 'empty',
                'valid':True,'raw':str(variant),'transport_error':None,'latency_seconds':0.01}

class Tests007(unittest.TestCase):
    def test_parse_front(self):
        self.assertEqual(parse_front('hello {"front_type":"door"} goodbye'),'door')
    def test_invalid_front_rejected(self):
        with self.assertRaises(ValueError):parse_front('{"front_type":"magic"}')
        with self.assertRaises(ValueError):parse_front('no JSON')
    def test_parse_action(self):
        self.assertEqual(parse_action('{"action":"pickup", "reason":"key"}')[0],3)
    def test_invalid_action(self):
        with self.assertRaises(ValueError):parse_action('{"action":"teleport"}')
    def test_front_crop_orientation(self):
        img=np.zeros((70,70,3),dtype=np.uint8)
        img[50:60,30:40,:]=[255,0,255]
        self.assertEqual(front_rect(img),(30,50,40,60))
        crop=front_image(img,upscale=1)
        self.assertTrue(np.all(np.array(crop)[:,:,0]==255))
        self.assertEqual(np.array(annotated_rgb(img)).shape,(70,70,3))
    def test_composite_only_uses_pixels(self):
        img=np.ones((70,70,3),np.uint8)*64
        self.assertEqual(combined_image(img).size,(448,248))
        self.assertNotEqual(image_hash(img),image_hash(np.zeros_like(img)))
    def test_image_only_firewall_fake_env(self):
        fake=FakeClient()
        with tempfile.TemporaryDirectory() as root:
            row=run_rgb_only('dummy',42,fake,Path(root),step_cap=3,max_calls=2,
                       env_factory=lambda _:MiniEnvironment(),
                       rgb_fn=lambda env,obs:np.zeros((70,70,3),np.uint8))
            self.assertEqual(row['success'],1)
            self.assertEqual(row['vlm_calls'],1)
            self.assertFalse(row['symbolic_input_to_decision'])
            self.assertEqual(fake.history[0][0],(70,70,3))
            self.assertTrue((Path(root)/'trace.json').exists())
    def test_grounding_audit(self):
        fake=FakeClient()
        sample={'environment':'Fake','seed':1,'step':0,'mission':'go to ball',
                'reference':'empty','rgb':np.zeros((70,70,3),np.uint8)}
        with tempfile.TemporaryDirectory() as root:
            rows,summary=run_grounding_audit(fake,[sample],Path(root))
            self.assertEqual(len(rows),2)
            self.assertEqual(sum(x['match'] for x in rows),1)
            self.assertEqual(summary[1]['correct'],1)
            self.assertTrue((Path(root)/'grounding.csv').exists())
    def test_hybrid_adapter(self):
        adapter=HybridFrontAdapter(FakeClient())
        self.assertEqual(adapter.recognize_front(np.zeros((70,70,3),np.uint8),'x')['front_type'],'empty')
    def test_summary(self):
        rows=[{'environment':'E','policy':'P','success':1,'steps':3,'vlm_calls':2},
              {'environment':'E','policy':'P','success':0,'steps':6,'vlm_calls':1}]
        result=experiment_summary(rows)[0]
        self.assertEqual(result['success_rate'],0.5)
        self.assertEqual(result['total_vlm_calls'],3)

if __name__=='__main__':unittest.main()
