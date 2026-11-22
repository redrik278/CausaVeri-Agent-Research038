import importlib
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))

class ActionTests(unittest.TestCase):
    def setUp(self):
        stub=types.ModuleType('causaveri_neural024_renderfix.compat')
        stub.RenderModeTwoGateEnv=object
        stub.TRAIN_ID='CausaVeri-MechTrain024-v0'
        stub.TEST_ID='CausaVeri-MechHeldout024-v0'
        self.stub=mock.patch.dict(sys.modules, {
          'causaveri_neural024_renderfix':types.ModuleType('causaveri_neural024_renderfix'),
          'causaveri_neural024_renderfix.compat':stub})
        self.stub.start()
        sys.modules.pop('causaveri_neural024_evalfix.compat',None)
    def tearDown(self):
        sys.modules.pop('causaveri_neural024_evalfix.compat',None)
        self.stub.stop()
    def test_singleton_numpy_array_is_discrete_action(self):
        from causaveri_neural024_evalfix.compat import normalize_action
        self.assertEqual(normalize_action(np.array([2], dtype=np.int64)), 2)
        self.assertEqual(normalize_action(np.array([[5]], dtype=np.int32)), 5)
        self.assertEqual(normalize_action(np.int64(4)), 4)
        self.assertEqual(normalize_action(1), 1)
    def test_reject_non_discrete_actions(self):
        from causaveri_neural024_evalfix.compat import normalize_action
        for value in (np.array([1, 2]), np.array([]), np.array([1.0]),
                      1.0, True, np.array([[True]]), '1', np.array(['2'])):
            with self.subTest(value=repr(value)), self.assertRaises((TypeError, ValueError)):
                normalize_action(value)
    def test_reject_action_outside_env_space(self):
        from causaveri_neural024_evalfix.compat import normalize_action
        with self.assertRaises(ValueError):normalize_action(np.array([7]), n_actions=7)
        with self.assertRaises(ValueError):normalize_action(np.array([-1]), n_actions=7)
        self.assertEqual(normalize_action(np.array([6]), n_actions=7), 6)

class FakeRenderEnv:
    def __init__(self, train=True, budget=110, render_mode=None):
        self.train=train
        self.render_mode=render_mode
        self.budget=budget
        self.action_space=types.SimpleNamespace(n=7)
        self.last_action=None
    def step(self, a):
        if type(a) is not int:
            raise AssertionError('Underlying environment must receive Python int')
        self.last_action=a
        return ({'image':a},0.0,False,False,{})

class WrapperTests(unittest.TestCase):
    def setUp(self):
        parent_module=types.ModuleType('causaveri_neural024_renderfix.compat')
        parent_module.RenderModeTwoGateEnv=FakeRenderEnv
        parent_module.TRAIN_ID='CausaVeri-MechTrain024-v0'
        parent_module.TEST_ID='CausaVeri-MechHeldout024-v0'
        self.patcher=mock.patch.dict(sys.modules, {
            'causaveri_neural024_renderfix': types.ModuleType('causaveri_neural024_renderfix'),
            'causaveri_neural024_renderfix.compat':parent_module})
        self.patcher.start()
        sys.modules.pop('causaveri_neural024_evalfix.compat',None)
    def tearDown(self):
        sys.modules.pop('causaveri_neural024_evalfix.compat',None)
        self.patcher.stop()
    def test_subclass_passes_python_int_through(self):
        from causaveri_neural024_evalfix.compat import EvalActionTwoGateEnv
        env=EvalActionTwoGateEnv(train=False, render_mode=None)
        self.assertEqual(env.step(np.array([3]))[0]['image'],3)
        self.assertEqual(env.last_action,3)
    def test_subclass_rejects_multiple_actions(self):
        from causaveri_neural024_evalfix.compat import EvalActionTwoGateEnv
        env=EvalActionTwoGateEnv()
        with self.assertRaises(ValueError):env.step(np.array([1,2]))
    def test_registry_only_replaces_entrypoint(self):
        from causaveri_neural024_evalfix.compat import register
        registry={}
        calls=[]
        fake=types.ModuleType('gymnasium.envs.registration')
        fake.registry=registry
        fake.register=lambda **kw:(calls.append(kw),registry.update({kw['id']:kw}))
        with mock.patch.dict(sys.modules, {
            'gymnasium':types.ModuleType('gymnasium'),
            'gymnasium.envs':types.ModuleType('gymnasium.envs'),
            'gymnasium.envs.registration':fake}):
            self.assertEqual(len(register()),2)
            self.assertTrue(all('EvalActionTwoGateEnv' in x['entry_point'] for x in calls))
            self.assertEqual([x['kwargs']['train'] for x in calls],[True,False])
            with self.assertRaises(RuntimeError):register()

class RunnerTests(unittest.TestCase):
    def test_no_training_commands_or_checkpoint_modifications(self):
        s=(ROOT/'src/causaveri_neural024_evalfix/runner.py').read_text()
        self.assertNotIn('scripts.train',s)
        self.assertNotIn('torch.save(',s)
        self.assertIn('scripts.evaluate',s)
    def test_extract_metrics_without_inventing_success(self):
        from causaveri_neural024_evalfix.runner import extract_evaluation
        log='R:μσmM 0.10 0.30 0.00 1.00 | F:μσmM 100.00 10.0 20.0 110.0'
        self.assertEqual(extract_evaluation(log)['mean_return'], 0.10)
        self.assertEqual(extract_evaluation(log)['mean_episode_steps'], 100.00)
        self.assertIsNone(extract_evaluation('Error: something failed'))
    def test_reject_incomplete_training_manifest(self):
        from causaveri_neural024_evalfix.runner import validate_prior_status
        with self.assertRaises(ValueError):validate_prior_status({'trained':False, 'model':'A'})
    def test_reject_wrong_model_or_eval_environment(self):
        from causaveri_neural024_evalfix.runner import validate_prior_status
        data={'trained':True,'train_result':{'returncode':0},'model':'safe-Name_123',
              'heldout_environment':'wrong','upstream_commit':'317da04a9a6fb26506bbd7f6c7c7e10fc0de86e0'}
        with self.assertRaises(ValueError):validate_prior_status(data)
    def test_finds_upstream_default_checkpoint_without_project_storage(self):
        from causaveri_neural024_evalfix.runner import discover_checkpoint
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            upstream=root/'upstream'
            ckpt=upstream/'storage'/'modelX'/'status.pt'
            ckpt.parent.mkdir(parents=True)
            ckpt.write_bytes(b'checkpoint')
            storage, matched=discover_checkpoint(root,upstream,'modelX',{'PROJECT_STORAGE':str(root/'wrong')})
            self.assertEqual(storage,(upstream/'storage').resolve())
            self.assertEqual(matched,ckpt.resolve())
    def test_honors_explicit_rl_storage(self):
        from causaveri_neural024_evalfix.runner import discover_checkpoint
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            upstream=root/'upstream'
            ckpt=root/'custom'/'modelY'/'status.pt'
            ckpt.parent.mkdir(parents=True)
            ckpt.write_bytes(b'checkpoint')
            storage,matched=discover_checkpoint(root,upstream,'modelY',{'RL_STORAGE':str(root/'custom')})
            self.assertEqual(storage,(root/'custom').resolve())
            self.assertEqual(matched,ckpt.resolve())
    def test_missing_saved_training_status_creates_blocker_not_fake_score(self):
        from causaveri_neural024_evalfix.runner import execute
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            result=execute(root,'test-prior-missing')
            self.assertFalse(result['completed'])
            self.assertFalse(result['evaluated'])
            self.assertFalse(result['training_rerun'])
            folder=root/'validation_024'/'evalfix_runs'/'test-prior-missing'
            status=json.loads((folder/'NEURAL024_EVALFIX_STATUS.json').read_text())
            self.assertIn('blocker',status)
            self.assertTrue((folder/'NEURAL024_EVALFIX_REPORT.md').is_file())
    def test_expected_status_records_training_reuse(self):
        from causaveri_neural024_evalfix.runner import validate_prior_status
        data={'trained':True,'train_result':{'returncode':0},'model':'CV024_RenderCompat_Mech_seed1_-25412',
              'heldout_environment':'CausaVeri-MechHeldout024-v0',
              'upstream_commit':'317da04a9a6fb26506bbd7f6c7c7e10fc0de86e0',
              'seed':1,'eval_episodes_target':40}
        self.assertEqual(validate_prior_status(data), ('CV024_RenderCompat_Mech_seed1_-25412',40,924001))

if __name__=='__main__': unittest.main()
