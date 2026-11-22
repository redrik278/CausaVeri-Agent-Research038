import unittest
from causaveri036.models import GenericHistory42, NeuralHistory42, same_capacity, replay_pretraining
from causaveri035.models import RobustMixture

class CapacityTest(unittest.TestCase):
    def test_strict_42_parameter_match(self):
        a=RobustMixture();b=GenericHistory42();n=NeuralHistory42()
        self.assertTrue(same_capacity(a,b))
        self.assertTrue(same_capacity(a,n))
        self.assertEqual(len(b.parameter_vector()),42)
        self.assertEqual(len(n.parameter_vector()),42)
    def test_each_model_updates_public_feedback(self):
        for cls in (GenericHistory42,NeuralHistory42):
            a=cls();initial=a.parameter_vector()
            a.update('short',1,4,3,1)
            self.assertNotEqual(a.parameter_vector(),initial)
            self.assertGreater(a.predict('short',1,4,3),0)
            self.assertLess(a.predict('short',1,4,3),1)
    def test_frozen_models_never_change(self):
        for cls in (GenericHistory42,NeuralHistory42):
            a=cls(frozen=True);initial=a.parameter_vector()
            a.update('short',1,4,3,1)
            self.assertEqual(a.parameter_vector(),initial)
    def test_bad_outcome_and_invalid_gate_rejected(self):
        for cls in (GenericHistory42,NeuralHistory42):
            with self.assertRaises(ValueError):cls().update('short',1,2,3,2)
            with self.assertRaises(ValueError):cls().predict('hidden_oracle_gate',1,2,3)
    def test_training_replay_equal_observations(self):
        records=[{'repeat':0,'seed':2,'attempt':i,'gate':'short','elapsed':i*2,'gap':i,'outcome':i%2} for i in range(5)]
        arms,n=replay_pretraining(records,0)
        self.assertEqual(n,5)
        for k in ['robust42','generic42','neural42']:
            self.assertEqual(arms[k].updates,5)
        self.assertEqual(arms['frozen42'].updates,5)

if __name__=='__main__':unittest.main()
