import unittest
from types import SimpleNamespace
from causaveri035.mechanisms import GateOverlay, MECHANISMS

class FakeBase:
    def __init__(self):
        self.steps=0;self.done=False;self.success=False;self.babyai=False
        self.env=SimpleNamespace(unwrapped=SimpleNamespace(agent_pos=(1,1),agent_dir=0))
        self.opened=False;self.actions=[]
    def step(self,a):
        self.actions.append(a);self.steps+=1
        if a==5:self.opened=True
        return ('door',int(self.opened))
    def public_front(self):return ('door',int(self.opened))
    def verify(self):return True
    def close(self):pass
class Geom:
    stance={'short':(1,1,0),'detour':(3,3,0)}

class TestUnseenNativeMechanisms(unittest.TestCase):
    def test_new_families_are_not_old_names(self):
        self.assertEqual(set(MECHANISMS),{'refractory_wait','pulse_window','cross_gate_probe'})
    def test_first_probe_fails_without_replacing_door(self):
        w=FakeBase();o=GateOverlay(w,Geom(),'refractory_wait')
        o.step(5);self.assertFalse(w.opened);self.assertEqual(w.actions,[6]);self.assertEqual(o.attempts['short'],1)
    def test_refractory_second_attempt_fails_without_wait(self):
        w=FakeBase();o=GateOverlay(w,Geom(),'refractory_wait')
        o.step(5);o.step(5)
        self.assertFalse(w.opened)
    def test_refractory_second_attempt_succeeds_after_four_waits(self):
        w=FakeBase();o=GateOverlay(w,Geom(),'refractory_wait')
        o.step(5)
        for _ in range(4):o.step(6)
        o.step(5)
        self.assertTrue(w.opened)
    def test_pulse_second_probe_responds_to_wait_four(self):
        w=FakeBase();o=GateOverlay(w,Geom(),'pulse_window')
        o.step(5)
        for _ in range(4):o.step(6)
        o.step(5)
        self.assertTrue(w.opened)
    def test_cross_gate_requires_other_gate_probe(self):
        w=FakeBase();o=GateOverlay(w,Geom(),'cross_gate_probe')
        o.step(5);o.step(5);self.assertFalse(w.opened)
        w.env.unwrapped.agent_pos=(3,3)
        o.step(5)
        w.env.unwrapped.agent_pos=(1,1)
        o.step(5)
        self.assertTrue(w.opened)
    def test_not_gate_action_has_unmodified_physics(self):
        w=FakeBase();o=GateOverlay(w,Geom(),'pulse_window')
        o.step(2)
        self.assertEqual(w.actions,[2])
        self.assertEqual(o.attempts['short'],0)
    def test_no_hidden_label_in_public_interface(self):
        w=FakeBase();o=GateOverlay(w,Geom(),'pulse_window')
        self.assertNotIn('mechanism',o.public_front())

if __name__=='__main__':unittest.main()
