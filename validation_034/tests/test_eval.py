import tempfile,unittest,csv
from pathlib import Path
from causaveri034.eval import (load_training_rows,train_models,paired_summary,randomization_interval,
                                compute_evidence_gate,prequential_evaluate)

class DesignTests(unittest.TestCase):
    def test_training_uses_same_intervention_history_for_each_arm(self):
        rows=[{'repeat':0,'seed':9,'gate':'short','attempt':i,'elapsed':i*2,'gap':2,'outcome':i%2} for i in range(9)]
        models,stats=train_models(rows,0)
        self.assertEqual(stats['training_feedback_count'],9)
        self.assertEqual(models['guarded'].updates,models['generic20'].updates)
    def test_unmatched_paired_settings_are_error(self):
        rows=[{'repeat':0,'seed':10,'family':'x','policy':'guarded','steps':5,'success':1}]
        with self.assertRaises(ValueError):paired_summary(rows,('guarded','generic20'),100)
    def test_duplicate_pair_rejected(self):
        data=[{'repeat':0,'seed':10,'family':'x','policy':'guarded','steps':5,'success':1}]*2
        with self.assertRaises(ValueError):paired_summary(data,('guarded',),100)
    def test_interval_refuses_one_repeat(self):
        with self.assertRaises(ValueError):randomization_interval([1.0],draws=50)
    def test_gate_requires_independent_mechanism_and_external_rgb(self):
        self.assertFalse(compute_evidence_gate({'native_n':100,'matched_cost_ci':[-5,-2],
                       'frozen_cost_ci':[-10,-8],'qwen_success':3,'rgb_integrated_n':10,
                       'external_verified_n':0,'matched_neural':False,'causal_identified':False})['all_goals'])
    def test_offline_holdout_is_scored_prequentially_without_hidden_label(self):
        rows=[{'repeat':0,'seed':5,'family':'x','gate':'short','index':0,'outcome':0},
              {'repeat':0,'seed':5,'family':'x','gate':'short','index':1,'outcome':1}]
        fitted,_=train_models([{'repeat':0,'seed':1,'gate':'short','attempt':0,'elapsed':-1,'gap':-1,'outcome':0}],0)
        results=prequential_evaluate(rows,fitted)
        self.assertTrue(all('prob' in x and 'outcome' in x and 0<x['prob']<1 for x in results))
        self.assertEqual(len(results),6)

if __name__=='__main__':unittest.main()
