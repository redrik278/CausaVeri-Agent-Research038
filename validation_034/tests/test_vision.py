import unittest
from causaveri034.vision import FrontRGBSignal,open_from_rgb_transition,resolve_rgb_outcome,decision_control

class RGBDecisionTests(unittest.TestCase):
    def test_door_open_transition_recognized(self):
        before=FrontRGBSignal(object_id=4,door_state=1,confidence=.99)
        after=FrontRGBSignal(object_id=4,door_state=0,confidence=.99)
        self.assertEqual(open_from_rgb_transition(before,after),True)
    def test_unknown_cannot_be_assumed_open(self):
        before=FrontRGBSignal(object_id=None,door_state=None,confidence=0.)
        after=FrontRGBSignal(object_id=None,door_state=None,confidence=0.)
        self.assertIsNone(open_from_rgb_transition(before,after))
    def test_ambiguous_rgb_is_not_replaced_by_privileged_truth(self):
        result=resolve_rgb_outcome(FrontRGBSignal(4,1,.99),FrontRGBSignal(None,None,.1))
        self.assertIsNone(result)
    def test_qwen_can_accept_only_valid_gate_action(self):
        self.assertEqual(decision_control({'valid':True,'action':5},fallback=6), (5,True))
        self.assertEqual(decision_control({'valid':True,'action':2},fallback=6), (6,False))
        self.assertEqual(decision_control({'valid':False,'action':5},fallback=5), (5,False))
if __name__=='__main__':unittest.main()
