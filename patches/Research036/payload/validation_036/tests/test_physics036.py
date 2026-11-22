import unittest
from types import SimpleNamespace
from causaveri036.physics import UnknownGateKernel,HELDOUT_FAMILIES

class StubNative:
    def __init__(self):
        self.env=SimpleNamespace(unwrapped=SimpleNamespace(agent_pos=(1,1),agent_dir=0))
        self.steps=0;self.actions=[]
    def step(self,act):
        self.actions.append(act);self.steps+=1
        return (0,False,False,False,{})

class Layout:
    stance={'short':(1,1,0),'detour':(3,2,0)}

class TestNewPhysics(unittest.TestCase):
    def test_distinct_new_mechanism_families(self):
        self.assertEqual(len(HELDOUT_FAMILIES),3)
        self.assertFalse(set(HELDOUT_FAMILIES)&{'refractory_wait','pulse_window','cross_gate_probe'})
    def test_no_hidden_label_in_policy_interface(self):
        w=UnknownGateKernel(StubNative(),Layout(),family='alternating_latch',seed=17)
        self.assertFalse(hasattr(w,'public_mechanism'))
        self.assertNotIn('family',w.step.__code__.co_varnames)
    def test_wrapper_preserves_physics_of_non_gate_actions(self):
        world=StubNative();w=UnknownGateKernel(world,Layout(),'alternating_latch',17)
        w.step(0);w.step(2)
        self.assertEqual(world.actions,[0,2])
    def test_alternating_latch_responds_to_second_probe(self):
        world=StubNative();w=UnknownGateKernel(world,Layout(),'alternating_latch',17)
        w.step(5);w.step(5)
        self.assertEqual(world.actions,[6,5])
    def test_cross_gate_latch_requires_probe_at_second_gate(self):
        world=StubNative();w=UnknownGateKernel(world,Layout(),'cross_gate_latch',17)
        w.step(5);w.step(5)
        self.assertEqual(world.actions,[6,6])
        world.env.unwrapped.agent_pos=(3,2)
        w.step(5)
        world.env.unwrapped.agent_pos=(1,1)
        w.step(5)
        self.assertEqual(world.actions[-1],5)
    def test_hidden_schedule_changes_after_initial_attempts(self):
        world=StubNative();w=UnknownGateKernel(world,Layout(),'epoch_reset',17)
        results=[]
        for i in range(10):
            w.step(5);results.append(world.actions[-1])
        self.assertIn(5,results)
        self.assertIn(6,results)
    def test_stochastic_seed_is_reproducible(self):
        a=UnknownGateKernel(StubNative(),Layout(),'epoch_reset',52)
        b=UnknownGateKernel(StubNative(),Layout(),'epoch_reset',52)
        for _ in range(10):
            a.step(5);b.step(5)
        self.assertEqual(a._world.actions,b._world.actions)

if __name__=='__main__':unittest.main()
