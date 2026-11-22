import hashlib,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))

class RepairProtocolTests(unittest.TestCase):
    def make_root(self):
        tmp=tempfile.TemporaryDirectory()
        root=Path(tmp.name)
        previous=root/'validation_034'/'runs'/'research034-20261120-203642-f53375'
        previous.mkdir(parents=True)
        status={'run_id':previous.name,'execution_complete':False,'stages':{
            'offline_replay':{'completed':True,'metrics':{'guarded':{'brier':.1993}}},
            'neural_fairness':{'completed':True},
            'native':{'completed':False,'blocker':"No module named 'causaveri_decision020'"},
            'interventions':{'completed':False,'blocker':"No module named 'causaveri_decision020'"},
            'rgb_integration':{'completed':False,'blocker':"No module named 'causaveri_nav'"}},
            'protocol':{'repeats':5,'seeds':10,'budget':110,'babyai_seeds':3,
                'rgb_seeds':2,'vision_train':9,'qwen_requested':True,'raw_qwen_step_limit':25}}
        (previous/'MASTER034_STATUS.json').write_text(json.dumps(status))
        (previous/'NEURAL_FAIRNESS034_STATUS.json').write_text('{}')
        return tmp,root,previous

    def test_previous_run_selection_ignores_recovery_runs(self):
        from recovery034.resume import select_previous_run
        tmp,root,old=self.make_root()
        with tmp:
            (root/'validation_034'/'runs'/'research034-recover-new').mkdir()
            self.assertEqual(select_previous_run(root),old)

    def test_recovery_requires_completed_old_offline_and_neural(self):
        from recovery034.resume import validate_prior
        tmp,root,old=self.make_root()
        with tmp:
            val=json.loads((old/'MASTER034_STATUS.json').read_text())
            self.assertEqual(validate_prior(val)['repeats'],5)
            val['stages']['neural_fairness']['completed']=False
            with self.assertRaisesRegex(ValueError,'neural_fairness'):
                validate_prior(val)

    def test_unchanged_previous_results_after_blocked_recovery(self):
        from recovery034.resume import resume
        tmp,root,old=self.make_root()
        with tmp:
            p=old/'MASTER034_STATUS.json';before=hashlib.sha256(p.read_bytes()).hexdigest()
            with patch('recovery034.resume.preflight_imports',side_effect=ImportError('missing dependency')):
                code, output=resume(root,old,dry_run=False)
            self.assertEqual(code,2)
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),before)
            latest=json.loads((output/'RECOVERY034_STATUS.json').read_text())
            self.assertFalse(latest['execution_complete'])
            self.assertIn('missing dependency',latest['errors']['preflight'])
            self.assertTrue(latest['reused_prior_stages']['offline_replay'])

    def test_qwen_missing_does_not_claim_success(self):
        from recovery034.resume import completion_state
        a={'native':{'completed':True},'interventions':{'completed':True},
           'rgb_integration':{'completed':True,'qwen_evaluated':False}}
        self.assertFalse(completion_state(a,True))
        self.assertTrue(completion_state(a,False))

    def test_blocked_tracks_do_not_mark_scientific_success(self):
        from recovery034.resume import scientific_gate
        flags=scientific_gate({}, {})
        self.assertFalse(flags['all_goals'])
        self.assertFalse(flags['new_native_evaluation'])

    def test_completed_recovery_runs_only_missing_stages_with_no_replay_or_ppo(self):
        from recovery034.resume import resume
        from types import ModuleType
        from unittest.mock import patch
        tmp,root,old=self.make_root()
        with tmp:
            reference=root/'validation_034'/'reference'
            reference.mkdir(parents=True)
            (reference/'TRAINING028.csv').write_text('repeat\n0\n1\n2\n3\n4\n')
            sentinel=old/'MASTER034_STATUS.json'
            original_sha=hashlib.sha256(sentinel.read_bytes()).hexdigest()
            calls=[]
            fake_eval=ModuleType('causaveri034.eval')
            fake_eval.load_training_rows=lambda path:[{'repeat':j} for j in range(5)]
            fake_eval.compute_evidence_gate=lambda _: {'all_goals':False,'new_native_evaluation':True}
            native=ModuleType('causaveri034.native')
            def native_fn(*args):
                calls.append('native')
                return {'completed':True,'episodes':20,'mini':{'comparisons':{}}},None
            native.native_evaluation=native_fn
            interven=ModuleType('causaveri034.intervention')
            interven.run_interventions=lambda *a: (calls.append('interventions') or {'completed':True})
            visual=ModuleType('causaveri034.rgb_integration')
            visual.run_rgb_integration=lambda *a,**k: (calls.append('rgb_integration') or {'completed':True,'qwen_evaluated':True,'raw_qwen_successes':0})
            mocked={'causaveri034.eval':fake_eval,'causaveri034.native':native,
                    'causaveri034.intervention':interven,'causaveri034.rgb_integration':visual}
            with patch.dict(sys.modules,mocked),patch('recovery034.resume.preflight_imports',return_value=('ok',)):
                code,out=resume(root,old)
            self.assertEqual(code,0)
            self.assertEqual(calls,['native','interventions','rgb_integration'])
            self.assertEqual(hashlib.sha256(sentinel.read_bytes()).hexdigest(),original_sha)
            state=json.loads((out/'RECOVERY034_STATUS.json').read_text())
            self.assertTrue(state['execution_complete'])
            self.assertEqual(state['scientific_verdict'],'NO_GO_FOR_ALL_ORIGINAL_CLAIMS')
            self.assertTrue(state['original_results_unchanged'])

    def test_source_discovery_includes_020_and_003(self):
        from recovery034.resume import discover_source_paths
        tmp,root,old=self.make_root()
        with tmp:
            for p in ['validation_034/src','validation_021/src','validation_020/src','validation_003/src','validation_pathb/src']:
                (root/p).mkdir(parents=True)
            result=discover_source_paths(root)
            self.assertIn(str(root/'validation_020/src'),result)
            self.assertIn(str(root/'validation_003/src'),result)

if __name__=='__main__':unittest.main()
