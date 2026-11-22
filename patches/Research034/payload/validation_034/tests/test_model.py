import math,unittest
from causaveri034.model import GuardedHypothesisModel, Noncausal20, LegacyGeneric8

class CapacityAndLearningTests(unittest.TestCase):
    def test_parameter_counts_equal_and_all_are_mutable(self):
        a=GuardedHypothesisModel();b=Noncausal20()
        self.assertEqual(a.parameters,b.parameters)
        self.assertEqual(a.parameters,20)
        self.assertEqual(len(a.parameter_vector()),20)
        self.assertEqual(len(b.parameter_vector()),20)
    def test_bounded_predictions_under_unknown_history(self):
        for m in (GuardedHypothesisModel(),Noncausal20(),LegacyGeneric8()):
            for a,t,g in [(0,None,None),(7,0,0),(100,999,8)]:
                self.assertTrue(0.0<m.predict('short',a,t,g)<1.0)
    def test_unknown_gate_rejected(self):
        with self.assertRaises(ValueError):GuardedHypothesisModel().predict('hidden_truth',0,0,0)
    def test_updates_change_trainable_parameters(self):
        for cls in (GuardedHypothesisModel,Noncausal20):
            model=cls();before=model.parameter_vector()
            model.update('short',1,2,0,0)
            self.assertNotEqual(before,model.parameter_vector())
    def test_frozen_initial_state_stays_unchanged(self):
        m=GuardedHypothesisModel(frozen=True)
        before=m.parameter_vector()
        m.update('short',0,None,None,1)
        self.assertEqual(before,m.parameter_vector());self.assertEqual(m.updates,0)
    def test_guard_falls_back_when_structured_is_surprised(self):
        m=GuardedHypothesisModel()
        for i in range(30):m.update('short',i,1,1,0)
        self.assertLess(m.mix_weight('short'),.1)
    def test_legacy_8_parameter_control_present(self):
        self.assertEqual(LegacyGeneric8().parameters,8)

if __name__=='__main__':unittest.main()
