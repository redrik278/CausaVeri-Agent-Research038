import unittest
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch
import tempfile
import numpy as np
from causaveri_bench011.statistics import summarize,paired_intervals,aligned_differences
from causaveri_bench011.bundle import episode,REGIMES,POLICIES,run_stage,vlm_audit

class TinyEnv:
    def __init__(self):
        self.unwrapped=self;self.agent_pos=(0,0);self.agent_dir=0
        self.carrying=None;self.max_steps=20;self.front_pos=(1,0)
        self.grid=SimpleNamespace(get=lambda x,y: None)
    def reset(self,seed=None):
        im=np.zeros((7,7,3),np.uint8)
        im[3,5]=[5,4,0]
        return {'image':im,'direction':0,'mission':'pick up the yellow key'},{}
    def step(self,action):
        if int(action)==3:self.carrying=object()
        return self.reset()[0],1.,True,False,{}
    def close(self):pass

class StatisticsTests(unittest.TestCase):
    def test_matched_task_regimes_count(self):
        self.assertEqual(len(REGIMES),5)
        self.assertEqual(len(POLICIES),5)
    def test_exploratory_bootstrap_pairs_by_seed(self):
        rows=[]
        for seed in range(4):
            for pol,success in [('symbolic_recovery',0),('six_screened_rgb',1)]:
                rows.append(dict(environment='e',regime='normal',seed=seed,policy=pol,
                        success=success,steps=10,runtime_seconds=1.,model_calls=1,model_cache_hits=0,
                        verified_failures=0,blocked_forward=0,visual_n=0,visual_correct=0))
        result=paired_intervals(rows,resamples=250)
        self.assertEqual(len(result),1)
        self.assertAlmostEqual(result[0]['delta_success'],1.)
        self.assertEqual(len(summarize(rows)),2)
    def test_action_alignment_flags_state_divergence(self):
        a=[{'action':0},{'action':2},{'action':5}]
        b=[{'action':0},{'action':1},{'action':5}]
        r=aligned_differences(a,b)
        self.assertEqual(r['identical_prefix'],1)
        self.assertEqual(r['action_differences'],1)
    def test_real_episode_driver_mock_original_baseline(self):
        row,details=episode('fake','normal',7,'symbolic_inventory',{},None,
                            max_steps=5,env_factory=lambda _:TinyEnv())
        self.assertEqual(row['success'],1)
        self.assertEqual(row['steps'],1)
        self.assertEqual(row['model_calls'],0)
    def test_real_episode_driver_mock_recovered(self):
        row,details=episode('fake','normal',7,'symbolic_recovery',{},None,
                            max_steps=5,env_factory=lambda _:TinyEnv())
        self.assertEqual(row['success'],1)
        self.assertEqual(row['roles'],6)
        self.assertEqual(row['verified_failures'],1) # mock keeps key in view

    def test_benchmark_report_written_even_when_models_match(self):
        from causaveri_bench011.bundle import STAGE_POLICIES
        def dummy_ep(env,regime,seed,policy,models,decoder,max_steps,max_model_evals):
            row={'environment':env,'regime':regime,'seed':seed,'policy':policy,'success':1,'steps':10,
                'runtime_seconds':.2,'model_calls':0,'model_cache_hits':0,
                'verified_failures':0,'verified_successes':0,'blocked_forward':0,'visual_n':0,
                'visual_correct':0,'observation':'mock','out_of_support_counts':{}}
            return row,{'summary':row,'agent_status':{},'trajectory':[{'action':2}]}
        with tempfile.TemporaryDirectory() as td:
            with patch('causaveri_bench011.bundle.episode',side_effect=dummy_ep):
                status,rows=run_stage('011',Path(td),{},None,2,100,20,100)
            self.assertEqual(len(rows),2*5*5)
            self.assertTrue(status['completed'])
            self.assertFalse(status['ready_for_submission'])
            self.assertTrue((Path(td)/'BENCHMARK011_REPORT.md').exists())
            self.assertTrue((Path(td)/'screened_vs_unmasked_actions.json').exists())
    def test_qwen_skip_produces_explicit_status(self):
        with tempfile.TemporaryDirectory() as td:
            result=vlm_audit(Path(td),count=0)
            self.assertFalse(result['available'])
            self.assertTrue((Path(td)/'QWEN_AUDIT_STATUS.json').exists())

if __name__=='__main__':unittest.main()
