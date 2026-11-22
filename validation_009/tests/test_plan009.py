import unittest
import numpy as np
from types import SimpleNamespace
from causaveri_nav.navigation import Tile,KEY,DOOR,WALL
from causaveri_plan009.planner import (belief_features,LearnedOutcomeAdapter,
                                      RiskCounterfactualController)
from causaveri_plan009.runner import paired_deltas,summarize

class ConstantModel:
    k=5
    def predict_members(self,x):
        vals=np.zeros((self.k,len(x),4),float)
        vals[:,:,0]=np.array([.10,.15,.10,.15,.10])[:,None]
        vals[:,:,1]=.7;vals[:,:,2]=.6;vals[:,:,3]=.2
        return vals

class FakeBelief:
    def __init__(self, tile=Tile(DOOR,4,2), carried=True, held=4):
        self._front=tile;self.carrying_key=carried;self.held_key_color=held
        self.pos=(0,0);self.direction=0;self.steps=0
        self.current_view=np.zeros((7,7,3),dtype=np.uint8)
    def front(self):return self._front

class Tests(unittest.TestCase):
    def test_color_and_matching_inventory(self):
        x,flags=belief_features(FakeBelief(),5)
        self.assertEqual(x.tolist()[:4],[5,4,1,1])
        self.assertEqual(flags,[])
    def test_wrong_key(self):
        x,_=belief_features(FakeBelief(held=2),5)
        self.assertEqual(int(x[3]),2)
    def test_color_ood_reported(self):
        _,flags=belief_features(FakeBelief(Tile(KEY,0,0),False),3)
        self.assertIn('out_of_support_tile_color',flags)
    def test_unsupported_front(self):
        x,flags=belief_features(FakeBelief(Tile(255),False),2)
        self.assertIsNone(x)
        self.assertEqual(flags,['unsupported_front_type'])
    def test_counterfactual_probabilities(self):
        p=LearnedOutcomeAdapter(ConstantModel()).assess(FakeBelief(),2)
        self.assertAlmostEqual(p.probability,.12)
        self.assertEqual(len(p.alternatives),4)
        self.assertGreater(p.epistemic_sd,0)
    def test_retrospective_memory(self):
        c=RiskCounterfactualController()
        c.verify_transition((1,2),0,5,(1,2),False)
        self.assertEqual(c.memory[((1,2),0,5,'fail')],1)
    def test_exploratory_paired_measures(self):
        rows=[]
        for seed in [1,2,3]:
            for pol,succ in [('inventory_baseline',0),('screened_risk',1)]:
                rows.append(dict(environment='e',regime='normal',seed=seed,policy=pol,
                                success=succ,steps=10,deliberate_deviations=0,
                                blocked_forward=0,runtime_seconds=1.,ood_count=0))
        self.assertAlmostEqual(paired_deltas(rows)[0]['delta_success'],1.)
        self.assertEqual(len(summarize(rows)),2)

if __name__=='__main__':unittest.main()

class SmokeEnv:
    """Tiny fake interactive environment; NOT a substitute for MiniGrid physics."""
    def __init__(self):
        self.unwrapped=self;self.agent_pos=(0,0);self.agent_dir=0
        self.carrying=None;self.max_steps=10
        self.grid=SimpleNamespace(get=lambda x,y: SimpleNamespace(is_open=None,is_locked=None) if self.carrying is None else None)
        self.front_pos=(1,0)
    def obs(self):
        a=np.zeros((7,7,3),dtype=np.uint8)
        a[3,5,:]=[5,4,0] if self.carrying is None else [1,0,0]
        return {'image':a,'direction':self.agent_dir,'mission':'pick up the yellow key'}
    def reset(self,seed=0):return self.obs(),{}
    def step(self,a):
        if a==3:self.carrying=object()
        return self.obs(),1.0,True,False,{}
    def close(self):pass

class RunnerSmoke(unittest.TestCase):
    def test_one_episode_executes_with_mock(self):
        from causaveri_plan009.runner import episode
        row,preds=episode('fake',1,'inventory_baseline',{},'normal',cap=5,
                          env_factory=lambda name:SmokeEnv())
        self.assertEqual(row['success'],1)
        self.assertEqual(row['steps'],1)
        self.assertEqual(row['predictions'],0)
