import unittest
from causaveri035.science import intervention_success,scientific_gate,select_heldout_rows

class TestScience(unittest.TestCase):
    def test_wait_protocol_requires_effect_and_negative_control(self):
        x={'refractory_wait':[1,1],'pulse_window':[1,1],'cross_gate_probe':[0,0]}
        self.assertTrue(intervention_success(x))
        self.assertFalse(intervention_success({**x,'refractory_wait':[0,0]}))
        self.assertFalse(intervention_success({**x,'cross_gate_probe':[1,0]}))
    def test_evaluation_gate_refuses_no_external_data(self):
        flags=scientific_gate({'native_ci':[-3,-1],'frozen_ci':[-4,-1], 'vision_success':8,
                              'external_verified':False,'neural_matched':False})
        self.assertFalse(flags['all_goals'])
    def test_evaluation_gate_refuses_uncertain_generic(self):
        flags=scientific_gate({'native_ci':[-.5,.5],'frozen_ci':[-4,-1], 'vision_success':8,
                              'external_verified':True,'neural_matched':True,
                              'mechanism_effect_observed':True,'causal_identified':True,
                              'raw_qwen_success':2,'integrated_rgb':True})
        self.assertFalse(flags['better_than_generic'])
        self.assertFalse(flags['all_goals'])
    def test_predeclared_family_split(self):
        rows=[{'family':'refractory_wait'},{'family':'other'}]
        self.assertEqual(len(select_heldout_rows(rows,('refractory_wait',))),1)

if __name__=='__main__':unittest.main()
