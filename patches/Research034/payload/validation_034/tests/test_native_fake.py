import unittest
from types import SimpleNamespace
from unittest.mock import patch
from causaveri034.native import run_episode
from causaveri034.model import GuardedHypothesisModel,Noncausal20,LegacyGeneric8
from causaveri034.vision import FrontRGBSignal

class FakeWorld:
    def __init__(self):
        self.steps=0;self.done=False;self.success=False;self.babyai=False
        self.opened=False;self.attempts=0;self.identity_violations=0
        self.env=SimpleNamespace(unwrapped=SimpleNamespace(agent_pos=(0,0)))
    def public_front(self):return ('door',int(self.opened))
    def step(self,a):
        self.steps+=1
        if a==5:
            self.attempts+=1
            if self.attempts==2:self.opened=True;self.success=True;self.done=True
        return self.public_front()
    def verify(self):return True
    def close(self):pass
class FakeGeometry:
    start=(0,0,0)
    stance={'short':(0,0,0),'detour':(0,0,0)}
    def path(self,pos,goal,opened):return []
    def finish_path(self,pos,opened,babyai):return []

class RealLogicWithFakePhysicsTests(unittest.TestCase):
    def setUp(self):
        self.fitted={'guarded':GuardedHypothesisModel(),'generic20':Noncausal20(),
                     'generic8':LegacyGeneric8()}
        self.world=SimpleNamespace(make_world=lambda *args,**kwargs: FakeWorld())
        self.deps=(self.world,lambda pos,act,geom,opened:pos,
                   lambda before,after:before[1]==0 and after[1]==1,
                   lambda model,paths,attempts,first,last,t:SimpleNamespace(gate='short',action='toggle'))
    def test_new_native_episode_returns_real_scored_success(self):
        with patch('causaveri034.native._deps',return_value=self.deps):
            result=run_episode('minigrid',7,FakeGeometry(),None,20,'guarded',self.fitted)
        self.assertEqual(result['success'],1)
        self.assertEqual(result['toggles'],2)
        self.assertEqual(result['steps'],2)
    def test_frozen_uses_same_actions_but_does_not_train(self):
        with patch('causaveri034.native._deps',return_value=self.deps):
            r=run_episode('minigrid',7,FakeGeometry(),None,20,'frozen',self.fitted)
        self.assertEqual(r['success'],1)
    def test_visual_feedback_is_consumed_by_model(self):
        sample=[FrontRGBSignal(4,1,.99),FrontRGBSignal(4,1,.99),
                FrontRGBSignal(4,1,.99),FrontRGBSignal(4,0,.99)]
        def obs(w,decoder,variant):
            return sample.pop(0),None,None
        with patch('causaveri034.native._deps',return_value=self.deps),\
             patch('causaveri034.native.observe_front',side_effect=obs):
            r=run_episode('minigrid',7,FakeGeometry(),None,20,'rgb_guarded',self.fitted,decoder=object())
        self.assertEqual(r['success'],1)
        self.assertEqual(r['visual_confirmed_feedback'],2)
        self.assertEqual(r['visual_wrong_feedback'],0)
    def test_uncertain_rgb_does_not_become_ground_truth(self):
        sample=[FrontRGBSignal(4,1,.99),FrontRGBSignal(None,None,0.)]*3
        def obs(w,decoder,variant):return sample.pop(0),None,None
        with patch('causaveri034.native._deps',return_value=self.deps),\
             patch('causaveri034.native.observe_front',side_effect=obs):
            r=run_episode('minigrid',7,FakeGeometry(),None,3,'rgb_guarded',self.fitted,decoder=object())
        self.assertEqual(r['visual_missing_feedback'],2)
        self.assertEqual(r['visual_confirmed_feedback'],0)

if __name__=='__main__':unittest.main()
