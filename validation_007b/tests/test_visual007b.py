import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from causaveri_nav007b.tiles import TileTemplateModel,split_tiles
from causaveri_nav007b.runner import run_rgb_template


def synthetic_pair(n=7,tile=8):
    symbolic=np.zeros((n,n,3),dtype=np.uint8)
    rgb=np.zeros((n*tile,n*tile,3),dtype=np.uint8)
    for x in range(n):
        for y in range(n):
            typ=(x+y)%4
            symbolic[x,y,:]=[typ,(x+y)%3,0]
            rgb[y*tile:(y+1)*tile,x*tile:(x+1)*tile,:]=[20+typ*55,15+((x+y)%3)*60,30]
    return rgb,symbolic

class ModelTests(unittest.TestCase):
    def test_front_alignment(self):
        rgb,labels=synthetic_pair()
        model=TileTemplateModel().add_training_frame(rgb,labels)
        self.assertIsNone(model)
        m=TileTemplateModel()
        m.add_training_frame(rgb,labels);m.finalize()
        decoded=m.decode(rgb)
        self.assertTrue(np.array_equal(decoded.image,labels))
        self.assertEqual(decoded.exact_fraction,1.0)
        self.assertTrue(decoded.front_exact)
    def test_unseen_sprite_nearest_without_symbolic(self):
        rgb,labels=synthetic_pair();m=TileTemplateModel()
        m.add_training_frame(rgb,labels);m.finalize()
        altered=rgb.copy();altered[40:48,24:32,1]+=1
        result=m.decode(altered)
        self.assertEqual(result.image.shape,(7,7,3))
        self.assertFalse(result.front_exact)
    def test_invalid_rgb_and_label_shapes(self):
        with self.assertRaises(ValueError):split_tiles(np.zeros((13,13,3),np.uint8))
        with self.assertRaises(ValueError):split_tiles(np.zeros((14,7,3),np.uint8))
        m=TileTemplateModel()
        with self.assertRaises(ValueError):m.finalize()
        with self.assertRaises(ValueError):m.add_training_frame(np.zeros((56,56,3),np.uint8),np.zeros((6,7,3),np.uint8))
    def test_ambiguous_sprite_is_reported(self):
        rgb,labels=synthetic_pair();other=labels.copy();other[:,:,0]=(other[:,:,0]+1)%4
        m=TileTemplateModel();m.add_training_frame(rgb,labels);m.add_training_frame(rgb,other);m.finalize()
        self.assertGreater(m.details()['ambiguous_sprite_hashes'],0)
    def test_template_diagnostics(self):
        rgb,labels=synthetic_pair();m=TileTemplateModel();m.add_training_frame(rgb,labels);m.finalize()
        self.assertEqual(m.details()['training_frames'],1)
        self.assertEqual(m.details()['supervised_tiles'],49)

class GuardedObservation(dict):
    def __getitem__(self,key):
        if key in ('image','direction'):raise AssertionError('Forbidden symbolic inference-time observation')
        return super().__getitem__(key)
    def get(self,key,default=None):
        if key in ('image','direction'):raise AssertionError('Forbidden symbolic inference-time observation')
        return super().get(key,default)

class FakeEnv:
    def __init__(self):self.unwrapped=self;self.agent_pos=(0,0);self.closed=False
    def reset(self,seed=None):return GuardedObservation({'mission':'go to the red ball'}),{}
    def step(self,action):
        self.agent_pos=(1,0)
        return GuardedObservation({'mission':'go to the red ball'}),1.0,True,False,{}
    def close(self):self.closed=True

class FakeModel:
    def decode(self,rgb):
        class D:
            image=np.zeros((7,7,3),dtype=np.uint8)
            front_exact=True
            front_margin=1.
            uncertain_tiles=0
        return D()

class FakeMap:
    direction=0
    def __init__(self):self.n=0
    def observe(self,image,direction):self.n+=1
    def on_action(self,action):pass

class FakePlanner:
    def act(self,belief,mission):return 2,'fake_forward'

class RunnerTests(unittest.TestCase):
    def test_rgb_only_never_touches_symbolic_obs(self):
        with tempfile.TemporaryDirectory() as d:
            with patch('causaveri_nav007b.runner.make_env',return_value=FakeEnv()), \
                 patch('causaveri_nav007b.runner.render_public_rgb',return_value=np.zeros((56,56,3),np.uint8)), \
                 patch('causaveri_nav007b.runner.InventoryBeliefMap',FakeMap), \
                 patch('causaveri_nav007b.runner.InventoryPlanner',FakePlanner):
                out=run_rgb_template('fake',12,FakeModel(),Path(d),max_steps=3)
            self.assertEqual(out['success'],1)
            self.assertFalse(out['symbolic_input_at_test'])
            trace=json.loads((Path(d)/'trace.json').read_text())
            self.assertEqual(trace['trajectory'][0]['action'],2)
    def test_run_result_persists(self):
        with tempfile.TemporaryDirectory() as d:
            with patch('causaveri_nav007b.runner.make_env',return_value=FakeEnv()), \
                 patch('causaveri_nav007b.runner.render_public_rgb',return_value=np.zeros((56,56,3),np.uint8)), \
                 patch('causaveri_nav007b.runner.InventoryBeliefMap',FakeMap), \
                 patch('causaveri_nav007b.runner.InventoryPlanner',FakePlanner):
                run_rgb_template('fake',12,FakeModel(),Path(d),max_steps=3)
            self.assertTrue((Path(d)/'trace.json').is_file())

if __name__=='__main__':unittest.main()
