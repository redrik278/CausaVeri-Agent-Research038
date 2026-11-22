import importlib
import json
import re
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))

class FakeBase:
    def __init__(self,train=True,budget=110):
        self.train=train
        self.budget=budget
        self.initialized=True

class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        fake=types.ModuleType('causaveri_upgrade024.baseline_env')
        fake.TwoGateEnv=FakeBase
        fake.TRAIN_ID='CausaVeri-MechTrain024-v0'
        fake.TEST_ID='CausaVeri-MechHeldout024-v0'
        self.patch=mock.patch.dict(sys.modules,{'causaveri_upgrade024':types.ModuleType('causaveri_upgrade024'),
                                                'causaveri_upgrade024.baseline_env':fake})
        self.patch.start()
        sys.modules.pop('causaveri_neural024_renderfix.compat',None)
    def tearDown(self):
        sys.modules.pop('causaveri_neural024_renderfix.compat',None)
        self.patch.stop()
    def test_accepts_gym_render_mode_without_changing_parent_constructor(self):
        mod=importlib.import_module('causaveri_neural024_renderfix.compat')
        inst=mod.RenderModeTwoGateEnv(train=False,budget=123,render_mode=None)
        self.assertEqual((inst.train,inst.budget,inst.render_mode),(False,123,None))
        self.assertTrue(inst.initialized)
    def test_rejects_unsupported_render_mode(self):
        mod=importlib.import_module('causaveri_neural024_renderfix.compat')
        with self.assertRaises(ValueError):mod.RenderModeTwoGateEnv(render_mode='human')
    def test_registers_original_ids_with_only_new_entrypoint(self):
        mod=importlib.import_module('causaveri_neural024_renderfix.compat')
        calls=[]
        reg={}
        fake=types.ModuleType('gymnasium.envs.registration')
        fake.registry=reg
        fake.register=lambda **kw: (calls.append(kw),reg.update({kw['id']:kw}))
        with mock.patch.dict(sys.modules,{'gymnasium':types.ModuleType('gymnasium'),
                                           'gymnasium.envs':types.ModuleType('gymnasium.envs'),
                                           'gymnasium.envs.registration':fake}):
            ids=mod.register()
            self.assertEqual(len(ids),2)
            self.assertEqual([call['kwargs']['train'] for call in calls],[True,False])
            self.assertTrue(all(call['entry_point'].endswith(':RenderModeTwoGateEnv') for call in calls))
            with self.assertRaises(RuntimeError):mod.register()

class RunnerTests(unittest.TestCase):
    def test_extracts_eval_return_and_frames_means(self):
        from causaveri_neural024_renderfix.runner import extract_evaluation
        line='F 200.0 | FPS 116 | D 1 | R:μσmM 0.93 0.03 0.83 0.99 | F:μσmM 5.0 2.4 1.0 12.0'
        self.assertEqual(extract_evaluation(line)['mean_return'],0.93)
        self.assertEqual(extract_evaluation(line)['mean_episode_steps'],5.0)
        self.assertIsNone(extract_evaluation('Traceback only'))
    def test_recovery_does_not_invoke_standard_tasks(self):
        s=(ROOT/'src/causaveri_neural024_renderfix/runner.py').read_text()
        self.assertIn('CausaVeri-MechTrain024-v0',s)
        self.assertIn('CausaVeri-MechHeldout024-v0',s)
        self.assertNotIn('BabyAI-GoToRedBallNoDists-v0',s)
        self.assertNotIn('MiniGrid-DoorKey-5x5-v0',s)
    def test_custom_baseline_environment_original_source_unmodified(self):
        s=(ROOT/'src/causaveri_neural024_renderfix/runner.py').read_text()
        self.assertIn('c85e57678a1eae7f19f0aae165e68cd8655fd14614b8346330a6609db1cc9c06',s)
        self.assertNotIn('write_text(', (ROOT/'src/causaveri_neural024_renderfix/compat.py').read_text())

if __name__=='__main__':unittest.main()

# Integration-level negative-path assertion: even without native software, a
# failed run writes a structured blocker and human-readable report.
class FailedRunStatusTests(unittest.TestCase):
    def test_missing_project_dependency_records_failure_not_fake_score(self):
        import tempfile
        from causaveri_neural024_renderfix.runner import execute
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            r=execute(root,'test-missing-dependency',1000,2,1)
            self.assertFalse(r['completed'])
            self.assertFalse(r['trained'])
            self.assertFalse(r['evaluated'])
            saved=root/'validation_024/renderfix_runs/test-missing-dependency'
            self.assertTrue((saved/'NEURAL024_RENDERFIX_STATUS.json').exists())
            self.assertIn('blocker',json.loads((saved/'NEURAL024_RENDERFIX_STATUS.json').read_text()))
            self.assertTrue((saved/'NEURAL024_RENDERFIX_REPORT.md').exists())
