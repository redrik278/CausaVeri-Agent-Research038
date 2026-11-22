import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from causaveri_repair016.recover import (ensure_original_failed_only_016,
    source_paths, recover, render_report, digest)

class Recover016Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.source='prepub-example'
        for stage,name in [('015','MECHANISM015_REPORT.md'),('016','TRANSFER016_REPORT.md'),
                           ('017','BASELINES017_REPORT.md'),('018','PRESUBMISSION018_REPORT.md')]:
            p=self.root/f'validation_{stage}'/'runs'/self.source/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text('immutable source evidence',encoding='utf-8')
        (self.root/'validation_016'/'runs'/self.source/'TRANSFER016_STATUS.json').write_text(
              json.dumps({'completed':False}),encoding='utf-8')
        (self.root/'validation_018'/'runs'/self.source/'PRESUBMISSION018_STATUS.json').write_text(
              json.dumps({'completed':True,'engine':'minigrid','run_id':self.source,
                    'conditions':{'babyai_continuity_completed':False},'ready_for_q1_submission':False}),encoding='utf-8')
    def tearDown(self):self.tmp.cleanup()
    def good_mock(self,*args):
        out=self.root/'validation_016'/'runs'/args[1]
        out.mkdir(parents=True,exist_ok=True)
        record={'actual_babyai_algorithm_transfer_completed':True,'policy_episodes':16*args[2],
                'unique_task_regime_seed_settings':4*args[2],
                'identity_violations':0,'n_policy_difference_blocks':1}
        (out/'BABYAI014_STATUS.json').write_text(json.dumps(record),encoding='utf-8')
        (out/'BABYAI014_REPORT.md').write_text('BabyAI domain-only model run',encoding='utf-8')
        return {'completed':True,**record}
    def test_existing_audit_is_incomplete_only_in_016(self):
        s,p=ensure_original_failed_only_016(self.root,self.source)
        self.assertFalse(s['conditions']['babyai_continuity_completed'])
        self.assertEqual(len(p),6)
    def test_reject_path_traversal(self):
        with self.assertRaises(ValueError):source_paths(self.root,'../../bad')
    def test_no_overwrite_successful_source(self):
        p=self.root/'validation_016'/'runs'/self.source/'TRANSFER016_STATUS.json'
        p.write_text(json.dumps({'completed':True}),encoding='utf-8')
        with self.assertRaises(ValueError):recover(self.root,self.source,execute_fn=self.good_mock)
    def test_mock_recovery_produces_linked_reports_and_preserves_sources(self):
        anchors=source_paths(self.root,self.source)
        old={k:digest(p) for k,p in anchors.items()}
        status=recover(self.root,self.source,seeds=3,execute_fn=self.good_mock,recovery_run='stage016-test')
        self.assertTrue(status['completed'])
        self.assertEqual(status['babyai_policy_episodes'],48)
        self.assertTrue(status['original_reports_unchanged'])
        self.assertEqual(old,{k:digest(p) for k,p in anchors.items()})
        r18=json.loads((self.root/'validation_018'/'runs'/'stage016-test'/'PRESUBMISSION018_RECOVERY_STATUS.json').read_text())
        self.assertEqual(r18['research_gate'],'NO_GO_FOR_CAUSAL_SUPERIORITY_CLAIM')
        self.assertFalse(r18['ready_for_q1_submission'])
    def test_refuse_duplicate_recovery_run(self):
        (self.root/'validation_016'/'runs'/'stage016-test').mkdir()
        with self.assertRaises(FileExistsError):recover(self.root,self.source,execute_fn=self.good_mock,recovery_run='stage016-test')
    def test_refuse_bad_episode_count(self):
        def fail_mock(*args):
            d=self.root/'validation_016'/'runs'/args[1]
            (d/'BABYAI014_STATUS.json').write_text(json.dumps({'actual_babyai_algorithm_transfer_completed':True,
                'policy_episodes':1,'identity_violations':0}),encoding='utf-8')
            (d/'BABYAI014_REPORT.md').write_text('mock',encoding='utf-8')
            return {'completed':True}
        with self.assertRaisesRegex(RuntimeError,'Unexpected BabyAI episode count'):
            recover(self.root,self.source,execute_fn=fail_mock,recovery_run='bad-count')
    def test_reports_disclose_no_direct_transfer(self):
        s=render_report('orig','recovery',{'policy_episodes':16,'unique_task_regime_seed_settings':4,
         'identity_violations':0,'n_policy_difference_blocks':0},True)
        self.assertIn('NOT transferred',s)
        self.assertIn('not',s.lower())
    def test_no_external_source_files_required_in_unit_test(self):
        self.assertTrue(digest(self.root/'validation_015'/'runs'/self.source/'MECHANISM015_REPORT.md'))

if __name__=='__main__':unittest.main()
