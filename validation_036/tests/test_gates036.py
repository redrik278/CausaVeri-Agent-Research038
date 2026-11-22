import unittest
from causaveri036.gates import decide,require_neural_fairness, cluster_interval

class IntegrityTest(unittest.TestCase):
    def test_no_external_dataset_cannot_claim_external(self):
        flags=decide({'cost_ci':[-3,-1],'frozen_ci':[-4,-2],'native_episodes':12,
           'external_verified':False,'qwen_only_success':1,'neural_fair':False,'identified_scm':False})
        self.assertFalse(flags['all_supported'])
    def test_existing_ppo_is_not_fair_to_privileged_map_planner(self):
        self.assertFalse(require_neural_fairness({'same_task':True,'same_observations':False,'same_budget':True}))
    def test_ci_needs_three_repeat_clusters(self):
        with self.assertRaises(ValueError):cluster_interval({0:[1.0],1:[2.0]},500)
    def test_positive_structured_effect_without_frozen_gain_is_not_pass(self):
        d=decide({'cost_ci':[-3,-1],'frozen_ci':[-1,1],'native_episodes':12})
        self.assertFalse(d['all_supported'])

if __name__=='__main__':unittest.main()
