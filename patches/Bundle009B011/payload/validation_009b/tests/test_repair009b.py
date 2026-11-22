import unittest
import numpy as np
from causaveri_nav.navigation import Tile,DOOR,KEY,BOX,WALL,EMPTY
from causaveri_repair009b.recovery import CachedOutcomeModel,encode_context,OutcomeVerifier,RecoveryPlanner

class DummyModel:
    def __init__(self):self.calls=0
    def predict_members(self,x):
        self.calls+=1
        a=np.zeros((3,len(x),4),float)
        a[:,:,0]=.8;a[:,:,1]=.6;a[:,:,2]=.5;a[:,:,3]=.7
        return a

class Belief:
    def __init__(self,tile=Tile(DOOR,4,2),carried=True):
        self.tile=tile;self.carrying_key=carried;self.held_key_color=4
    def front(self):return self.tile

class RecoveryTests(unittest.TestCase):
    def test_encoded_normal_door_supported(self):
        arr,flags=encode_context(Belief(),5)
        self.assertEqual(flags,())
        self.assertEqual(arr[:4],(5,4,1,1))
    def test_irrelevant_wall_color_not_ood(self):
        self.assertEqual(encode_context(Belief(Tile(WALL,0,0),False),2)[1],())
    def test_untrained_object_color_explicit(self):
        self.assertEqual(encode_context(Belief(Tile(KEY,0,0),False),3)[1],('untrained_object_color',))
    def test_box_is_not_silently_aliased_to_ball(self):
        self.assertEqual(encode_context(Belief(Tile(BOX),False),3)[1],('unknown_front_type',))
    def test_model_caches_single_vector(self):
        model=DummyModel();adapter=CachedOutcomeModel(model)
        for _ in range(9):
            out=adapter.forecast(Belief(),5)
        self.assertEqual(model.calls,1)
        self.assertEqual(adapter.hits,8)
        self.assertAlmostEqual(out.probability,.7)
    def test_model_budget_enforced(self):
        model=DummyModel();adapter=CachedOutcomeModel(model,max_evals=1)
        adapter.forecast(Belief(),5)
        a=adapter.forecast(Belief(Tile(KEY,4),False),3)
        self.assertIn('model_budget_exhausted',a.unsupported)
        self.assertEqual(model.calls,1)
    def test_public_outcome_verification(self):
        self.assertFalse(OutcomeVerifier.compare(Tile(DOOR,4,2),Tile(DOOR,4,2),5,True))
        self.assertTrue(OutcomeVerifier.compare(Tile(DOOR,4,2),Tile(DOOR,4,0),5,True))
        self.assertTrue(OutcomeVerifier.compare(Tile(KEY,4),Tile(EMPTY),3,False))
        self.assertIsNone(OutcomeVerifier.compare(Tile(EMPTY),Tile(EMPTY),2,False))
    def test_bounded_retries(self):
        ctrl=RecoveryPlanner(max_failed_toggles=2)
        site=((0,0),0)
        ctrl.feedback(site,5,False)
        ctrl.feedback(site,5,False)
        self.assertEqual(ctrl.failed_toggle_sites[site],2)
        ctrl.feedback(site,5,True)
        self.assertEqual(ctrl.failed_toggle_sites[site],0)
    def test_feedback_calibration_is_public_only(self):
        model=DummyModel();adapter=CachedOutcomeModel(model)
        b=Belief()
        initial=adapter.forecast(b,5).calibrated_probability
        adapter.observe_verified(b,5,False)
        adapter.observe_verified(b,5,False)
        later=adapter.forecast(b,5).calibrated_probability
        self.assertLess(later,initial)

if __name__=='__main__':unittest.main()
