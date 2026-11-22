"""Real production logic with minimal deterministic stand-in physics only for CI.

The Windows run additionally preflights the real native engine, its door
identity verifier and existing Qwen backend; this test does not replace those.
"""
import unittest,sys
from types import SimpleNamespace,ModuleType
from unittest.mock import patch

from causaveri035.experiment import episode_with_overlay
from causaveri035.interventions import second_probe
from causaveri034.model import Noncausal20

class FakeWorld:
    def __init__(self):
        self.steps=0;self.done=False;self.success=False;self.babyai=False
        self.identity_violations=0;self.open=False
        self.env=SimpleNamespace(unwrapped=SimpleNamespace(agent_pos=(1,1),agent_dir=0))
    def public_front(self):return ('door',int(self.open))
    def step(self,action):
        self.steps+=1
        if action==5:
            self.open=True;self.success=True;self.done=True
        return self.public_front()
    def verify(self):return True
    def close(self):pass
class Geom:
    start=(1,1,0)
    stance={'short':(1,1,0),'detour':(3,3,0)}
    def path(self,pos,goal,opened):return []
    def finish_path(self,pos,opened,babyai):return []

def planner(model,paths,attempts,first,last,now):
    if attempts['short']==0:return SimpleNamespace(gate='short',action='toggle')
    wait=last['short'] is not None and now-last['short']<4
    return SimpleNamespace(gate='short',action='wait' if wait else 'toggle')

class TestNativeBoundaries(unittest.TestCase):
    def setUp(self):
        self.world=SimpleNamespace(make_world=lambda *a,**k:FakeWorld())
        self.pkg=ModuleType('causaveri_finalval')
        self.pkg.world=self.world
        self.recognize=lambda a,b:bool(b[1] and not a[1])
        self.deps=(self.world,lambda pos,a,geom,opened:pos,self.recognize,planner)
    def test_new_mechanism_is_physical_and_not_only_a_fake_score(self):
        import causaveri034.native as native
        with patch.dict(sys.modules,{'causaveri_finalval':self.pkg}),patch.object(native,'_deps',return_value=self.deps):
            res=episode_with_overlay(351,Geom(),None,20,Noncausal20(),'generic20','refractory_wait')
        self.assertEqual(res['success'],1)
        self.assertEqual(res['toggles'],2)
        self.assertGreaterEqual(res['waits'],3)
        self.assertEqual(res['native_verifier_violations'],0)
    def test_intervention_two_probes_yield_nonzero_controlled_effect(self):
        with patch.dict(sys.modules,{'causaveri_finalval':self.pkg}):
            first=second_probe(self.world,self.deps[1],self.recognize,351,Geom(),None,30,'short','refractory_wait',0)
            later=second_probe(self.world,self.deps[1],self.recognize,351,Geom(),None,30,'short','refractory_wait',4)
        self.assertEqual((first,later),(0,1))
    def test_negative_control_cross_gate_wait_does_not_open(self):
        with patch.dict(sys.modules,{'causaveri_finalval':self.pkg}):
            x=second_probe(self.world,self.deps[1],self.recognize,352,Geom(),None,30,'short','cross_gate_probe',0)
            y=second_probe(self.world,self.deps[1],self.recognize,352,Geom(),None,30,'short','cross_gate_probe',4)
        self.assertEqual((x,y),(0,0))

if __name__=='__main__':unittest.main()
