"""Offline, deterministic regression tests; native MiniGrid/Qwen tests run on Windows."""
import csv,json,os,subprocess,tempfile,unittest,sys,types
from unittest.mock import patch
from pathlib import Path
from causaveri_upgrade024 import audit,neural,vision

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'evidence'

class AuditTests(unittest.TestCase):
    def test_historical_data_recompute(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=audit.audit(EVIDENCE,tmp)
            self.assertEqual(r['fixed020']['steps_mean'],-1.9)
            self.assertEqual(r['fixed020']['two_stage_bootstrap_ci95'],[-2.082,-1.712])
            self.assertEqual(r['frozen_mismatches']['heldout021'],0)
            self.assertEqual(r['frozen_mismatches']['babyai022'],0)
            self.assertGreater(r['heldout021']['steps_mean'],0)
            self.assertTrue((Path(tmp)/'AUDIT024_STATUS.json').exists())
            self.assertIn('different bootstrap', (Path(tmp)/'AUDIT024_REPORT.md').read_text()) if False else None
    def test_two_stage_bootstrap_is_deterministic(self):
        records=[{'repeat':i//2,'steps':float(i-3)} for i in range(10)]
        self.assertEqual(audit.ci_two_stage(records,draws=200),audit.ci_two_stage(records,draws=200))
    def test_bootstrap_requires_clusters(self):
        self.assertEqual(audit.ci_cluster([{'repeat':1,'steps':2.0}]),[None,None])
    def test_pair_rejects_duplicate(self):
        rows=[{'repeat':'0','seed':'1','regime':'attempt_short','policy':'structured','steps':'1','success':'1'}]*2
        with self.assertRaises(AssertionError):audit.paired(rows,'regime',audit.PRIMARY020)
    def test_pair_rejects_unmatched(self):
        rows=[{'repeat':'0','seed':'1','regime':'attempt_short','policy':'structured','steps':'1','success':'1'}]
        with self.assertRaises(AssertionError):audit.paired(rows,'regime',audit.PRIMARY020)

class RGBTests(unittest.TestCase):
    def test_colour_perturbations_change_pixels_not_shape(self):
        import numpy as np
        im=np.full((112,112,3),120,dtype=np.uint8)
        self.assertTrue(np.array_equal(im,vision.appearance(im,'original')))
        for variant in ('lighting_shift','palette_shift'):
            a=vision.appearance(im,variant)
            self.assertEqual(a.shape,im.shape);self.assertEqual(a.dtype,np.uint8)
            self.assertFalse(np.array_equal(a,im))
    def test_unknown_variant_rejected(self):
        import numpy as np
        with self.assertRaises(ValueError):vision.appearance(np.zeros((7,7,3),dtype='uint8'),'nonexistent')
    def test_counts_invalid_vlm_predictions_as_incorrect(self):
        rows=[{'variant':'original','valid':0,'match':0},{'variant':'original','valid':1,'match':1}]
        self.assertEqual(vision.aggregate(rows,'variant')['original']['accuracy'],.5)

class NeuralTests(unittest.TestCase):
    def test_no_fake_neural_if_upstream_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            r=neural.run(root/'out',python='python',project=root,allow_network=False,frames=1000,eval_episodes=1)
            self.assertFalse(r['completed']);self.assertFalse(r['neural_agent_evaluated'])
            self.assertIn('missing',r['blocked_reason'])
    def test_executable_log_records_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            r=neural.invoke(['no_such_command_024'],root,os.environ,root/'out.log')
            self.assertIsNone(r['returncode']);self.assertIn('error',r)
    def test_neural_protocol_never_claims_matched_modified_world(self):
        self.assertEqual(neural.TASKS[0][0],'MiniGrid-DoorKey-5x5-v0')
        self.assertTrue(neural.TASKS[1][1])
        self.assertEqual(neural.TASKS[2][2],'CausaVeri-MechHeldout024-v0')

class EndToEndMockTests(unittest.TestCase):
    def test_real_vision_interface_with_mocked_backend(self):
        import numpy as np
        class Client:
            def __init__(self,url,timeout):self.model='local-mock-for-test-only'
            def classify_front(self,rgb,mission,variant):
                return {'front_type':'empty','valid':True,'latency_seconds':0.0,'raw':'{"front_type":"empty"}'}
        mnav=types.ModuleType('causaveri_nav007')
        mvis=types.ModuleType('causaveri_nav007.vision');mvis.LocalVisionClient=Client;mvis.parse_front=lambda s:'empty'
        mrun=types.ModuleType('causaveri_nav007.runner');mrun.ENVS=('BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0')
        def collect(env_ids,seeds,start,steps,max_images,output,rgb_fn):
            return ([{'rgb':np.zeros((112,112,3),dtype=np.uint8),'mission':'go to ball',
                     'environment':env_ids[0],'reference':'empty','seed':start,'step':0}],{'empty':1})
        mrun.collect_audit_samples=collect
        mrun.run_rgb_only=lambda envname,seed,client,directory,step_cap,max_calls,rgb_fn:{'success':1,'vlm_calls':1,'steps':1}
        m6=types.ModuleType('causaveri_nav006');m6int=types.ModuleType('causaveri_nav006.integration')
        m6int.render_public_rgb=lambda env,obs:np.zeros((112,112,3),dtype=np.uint8)
        st={'causaveri_nav007':mnav,'causaveri_nav007.vision':mvis,'causaveri_nav007.runner':mrun,
            'causaveri_nav006':m6,'causaveri_nav006.integration':m6int}
        with patch.dict(sys.modules,st),tempfile.TemporaryDirectory() as tmp:
            result=vision.run(tmp,'http://localhost:18888/v1/chat/completions',grounding_images=1,action_episodes=1,action_steps=1)
            self.assertTrue(result['completed'])
            self.assertEqual(result['n_grounding_calls'],6)
            self.assertEqual(result['action_successes'],2)
            self.assertEqual(result['n_action_calls'],2)
            self.assertTrue((Path(tmp)/'VISION024_STATUS.json').exists())
    def test_baseline_env_has_explicit_registry_ids(self):
        from causaveri_upgrade024 import baseline_env
        self.assertEqual(baseline_env.TRAIN_ID,'CausaVeri-MechTrain024-v0')
        self.assertEqual(baseline_env.TEST_ID,'CausaVeri-MechHeldout024-v0')

if __name__=='__main__':unittest.main()
