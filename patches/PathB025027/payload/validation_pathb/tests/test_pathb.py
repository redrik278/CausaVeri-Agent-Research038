import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from causaveri_pathb.mechanism import MechanismPosterior, LogisticControl, select_gate, expected_open_cost
from causaveri_pathb.stats import paired_blocks, cluster_interval, evaluate_gate
from causaveri_pathb.vision import normalize_response
from causaveri_pathb.neural import safe_checkpoint_id

class PosteriorTest(unittest.TestCase):
    def test_shared_parameter_count(self):
        self.assertEqual(MechanismPosterior().parameters,LogisticControl().parameters)
        self.assertEqual(MechanismPosterior().parameters,8)
    def test_observations_update_both_predictors_but_frozen_cannot_update(self):
        a=MechanismPosterior(); b=LogisticControl(); f=MechanismPosterior(frozen=True)
        x=a.predict('short',0,None,None); yf=f.predict('short',0,None,None)
        for _ in range(5):
            a.update('short',0,None,None,0); b.update('short',0,None,None,0); f.update('short',0,None,None,0)
        self.assertNotEqual(a.predict('short',0,None,None),x)
        self.assertEqual(f.predict('short',0,None,None),yf)
        self.assertEqual(f.updates,0)
    def test_time_and_attempt_hypotheses_have_different_counterfactuals(self):
        a=MechanismPosterior()
        ap=a.component_probs('short',4,0,0)
        wp=a.component_probs('short',1,7,7)
        self.assertGreater(ap[1],wp[1])
        self.assertGreater(wp[2],ap[2])
    def test_expected_open_cost_is_finite(self):
        a=MechanismPosterior()
        self.assertTrue(0<expected_open_cost(a,'short',1,2,0)<50)
    def test_no_hidden_physics_argument_in_selection(self):
        import inspect
        self.assertNotIn('physics',inspect.signature(select_gate).parameters)
    def test_gate_selection_rejects_missing_public_path(self):
        a=MechanismPosterior()
        with self.assertRaises(ValueError):
            select_gate(a,{'short':float('inf'),'detour':float('inf')},{'short':0,'detour':0},
                        {'short':None,'detour':None},{'short':None,'detour':None},0)

class StatisticalTest(unittest.TestCase):
    def test_rejects_unmatched_seed_blocks(self):
        data=[{'repeat':1,'family':'x','seed':1,'policy':'structured','steps':1,'success':1}]
        with self.assertRaises(ValueError):paired_blocks(data,['structured','generic'],75)
    def test_rejects_duplicate_policy(self):
        data=[{'repeat':1,'family':'x','seed':1,'policy':'structured','steps':1,'success':1}]*2
        with self.assertRaises(ValueError):paired_blocks(data,['structured'],75)
    def test_cluster_guard(self):
        with self.assertRaises(ValueError):cluster_interval([{'repeat':1,'d':2}], 'd',100)
    def test_no_statistical_success_claim_from_equal_success(self):
        self.assertFalse(evaluate_gate({'success_ci':[-.1,.1],'cost_ci':[-3,-1],'frozen_ci':[-.1,.1]},
                                       {'matched_neural':False,'rgb_autonomy':False})['all_supported'])

class InputFirewallTests(unittest.TestCase):
    def test_invalid_vlm_action_is_error(self):
        self.assertEqual(normalize_response({'valid':False,'action':None})['action'],None)
    def test_multi_action_is_rejected(self):
        with self.assertRaises(ValueError):normalize_response({'valid':True,'action':[1,2]})
    def test_checkpoint_id_sanitized(self):
        self.assertEqual(safe_checkpoint_id('CV024_upstreamPPO_custom_seed1'),'CV024_upstreamPPO_custom_seed1')
        with self.assertRaises(ValueError):safe_checkpoint_id('../fake_model')

if __name__=='__main__':unittest.main()

class HybridPolicyTests(unittest.TestCase):
    def test_rejects_qwen_action_when_visual_template_confident(self):
        from causaveri_pathb.vision import guarded_fusion
        self.assertEqual(guarded_fusion(2,False,{'valid':True,'action':5}),(2,False))
    def test_accepts_valid_qwen_when_template_uncertain(self):
        from causaveri_pathb.vision import guarded_fusion
        self.assertEqual(guarded_fusion(2,True,{'valid':True,'action':1}),(1,True))
    def test_never_accepts_done_as_qwen_override(self):
        from causaveri_pathb.vision import guarded_fusion
        self.assertEqual(guarded_fusion(2,True,{'valid':True,'action':6}),(2,False))

class EmulatorIntegrationTests(unittest.TestCase):
    def test_multimechanism_pipeline_marks_emulator_and_keeps_paired_controls(self):
        import tempfile
        from causaveri_pathb.experiment import experiment
        # Imports from previously installed module only if this test is run
        # with normal package source paths, exactly as the Windows installer.
        with tempfile.TemporaryDirectory() as temporary:
            r=experiment(Path(temporary),engine='abstract',repeats=3,seeds=2,
                         train_episodes=3,budget=80,draws=110,babyai_seeds=1)
            self.assertTrue(r['completed'])
            self.assertEqual(r['n_minigrid'],3*7*2*4)
            self.assertEqual(r['n_babyai'],3*1*4)
            self.assertTrue(r['paint_control_preserved'])
            self.assertFalse(r['rgb_autonomy_tested_in_this_arm'])
            self.assertEqual(r['engine'],'abstract')
    def test_upstream_unparseable_result_cannot_be_assigned_zero_score(self):
        from causaveri_pathb.neural import parse_eval
        self.assertIsNone(parse_eval('PPO eval succeeded but no summary'))
        x=parse_eval('R:μσmM  0.00 0.00 0.00 0.00\nF:μσmM  110.0 0.00 110.0 110.0')
        self.assertEqual(x['mean_reward'],0.0)
        self.assertIsNone(x['task_success_rate'])

class ScopedQwenRuntimeTests(unittest.TestCase):
    def test_does_not_label_arbitrary_server_as_qwen(self):
        from causaveri_pathb.server import is_qwen_model
        self.assertTrue(is_qwen_model('G:\\models\\Qwen3VL-4B-Instruct-Q4_K_M.gguf'))
        self.assertFalse(is_qwen_model('Llama-3.2-1B'))
    def test_unavailable_server_records_blocker_without_process(self):
        import tempfile
        from unittest.mock import patch
        from causaveri_pathb.server import QwenSession
        with tempfile.TemporaryDirectory() as d,patch('causaveri_pathb.server.endpoint_model',return_value=None):
            with QwenSession(d,Path(d)/'logs','http://127.0.0.1:18888/v1/chat/completions',auto_start=False) as s:
                self.assertIsNone(s.process)
                self.assertIn('unavailable',s.blocker)
    def test_existing_server_is_never_owned_or_killed(self):
        import tempfile
        from unittest.mock import patch
        from causaveri_pathb.server import QwenSession
        with tempfile.TemporaryDirectory() as d,patch('causaveri_pathb.server.endpoint_model',return_value='Qwen3VL-4B'):
            with QwenSession(d,Path(d)/'logs','http://127.0.0.1:18888/v1/chat/completions') as s:
                self.assertFalse(s.owned)
                self.assertIsNone(s.process)
