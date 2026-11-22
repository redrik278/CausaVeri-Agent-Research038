import unittest
from causaveri035.models import TinyMLP20, RobustMixture
from causaveri034.model import Noncausal20,GuardedHypothesisModel

class TestModels(unittest.TestCase):
    def test_tiny_mlp_has_exactly_twenty_learned_floats(self):
        m=TinyMLP20()
        self.assertEqual(m.parameters,20)
        self.assertEqual(len(m.parameter_vector()),20)
    def test_tiny_mlp_prediction_and_learning(self):
        m=TinyMLP20()
        a=m.predict('short',1,3,3)
        m.update('short',1,3,3,1)
        self.assertNotEqual(m.predict('short',1,3,3),a)
    def test_frozen_mlp_does_not_learn(self):
        m=TinyMLP20(frozen=True);x=m.parameter_vector()
        m.update('detour',1,4,4,1)
        self.assertEqual(m.parameter_vector(),x)
    def test_combined_model_uses_both_predictors(self):
        m=RobustMixture()
        self.assertEqual(m.parameters,42)
        self.assertEqual(len(m.parameter_vector()),42)
        self.assertTrue(0<m.predict('short',1,None,None)<1)
    def test_mixture_is_not_mislabeled_capacity_matched(self):
        self.assertGreater(RobustMixture().parameters,Noncausal20().parameters)
    def test_mixture_frozen_updates_nothing(self):
        m=RobustMixture(frozen=True);x=m.parameter_vector()
        m.update('short',0,None,None,0)
        self.assertEqual(m.parameter_vector(),x)
    def test_all_models_reject_out_of_range_outcome(self):
        for m in (TinyMLP20(),RobustMixture()):
            with self.assertRaises(ValueError):m.update('short',0,None,None,2)

if __name__=='__main__':unittest.main()
