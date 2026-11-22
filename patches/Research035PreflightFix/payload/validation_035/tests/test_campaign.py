import unittest,tempfile,json,shutil
from pathlib import Path
from unittest.mock import patch
from causaveri035 import main

REFERENCE=Path(__file__).resolve().parents[1]/'src'

class TestIntegratedCampaign(unittest.TestCase):
    def test_external_mode_is_honest_about_missing_real_images_and_writes_no_manuscript(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            prior=root/'validation_034'/'reference';prior.mkdir(parents=True)
            # The original Phase2 evidence must be byte-identical to the fixed
            # training-source hash. This test loads the real installed original
            # source in the current project, never fabricates training rows.
            old=Path(__file__).resolve().parents[2]/'validation_034'/'reference'/'TRAINING028.csv'
            self.assertTrue(old.is_file(),'Original 034 source evidence should be installed beside validation_035')
            shutil.copy2(old,prior/'TRAINING028.csv')
            recovery=root/'validation_034'/'recovery_runs'/'research034-recovery-000-test'
            recovery.mkdir(parents=True)
            (recovery/'RECOVERY034_STATUS.json').write_text(json.dumps({
                'execution_complete':True,'original_results_unchanged':True,
                'stages':{'native':{'completed':True}}}))
            rc=main.main(['--project',str(root),'--mode','external','--repeats','3',
                          '--qwen-seeds','1'])
            self.assertEqual(rc,0)
            results=list((root/'validation_035'/'runs').glob('research035-*/MASTER035_STATUS.json'))
            self.assertEqual(len(results),1)
            data=json.loads(results[0].read_text())
            self.assertEqual(data['stages']['external_images']['state'],'NOT_EVALUATED')
            self.assertFalse(data['scientific_flags']['all_goals'])
            self.assertFalse(list(root.rglob('*MANUSCRIPT*')))
    def test_resume_reuses_completed_evidence_and_external_stage_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            prior=root/'validation_034'/'reference';prior.mkdir(parents=True)
            old=Path(__file__).resolve().parents[2]/'validation_034'/'reference'/'TRAINING028.csv'
            self.assertTrue(old.is_file())
            shutil.copy2(old,prior/'TRAINING028.csv')
            recovery=root/'validation_034'/'recovery_runs'/'research034-recovery-000-test'
            recovery.mkdir(parents=True)
            (recovery/'RECOVERY034_STATUS.json').write_text(json.dumps({
                'execution_complete':True,'original_results_unchanged':True,
                'stages':{'native':{'completed':True}}}))
            first=main.main(['--project',str(root),'--mode','external','--repeats','3'])
            self.assertEqual(first,0)
            runfolder=next((root/'validation_035'/'runs').glob('research035-*'))
            prior_evidence=(runfolder/'reuse'/'REUSE035_STATUS.json').read_bytes()
            prior_external=(runfolder/'external'/'EXTERNAL035_STATUS.json').read_bytes()
            second=main.main(['--project',str(root),'--mode','external',
                               '--repeats','3','--resume-run',str(runfolder)])
            self.assertEqual(second,0)
            self.assertEqual((runfolder/'reuse'/'REUSE035_STATUS.json').read_bytes(),prior_evidence)
            self.assertEqual((runfolder/'external'/'EXTERNAL035_STATUS.json').read_bytes(),prior_external)
            self.assertEqual(len(list((root/'validation_035'/'runs').glob('research035-*'))),1)

    def test_prior_evidence_requires_exact_source_sha(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'validation_034'/'reference';p.mkdir(parents=True)
            (p/'TRAINING028.csv').write_text('not the original training data')
            with self.assertRaises(RuntimeError):main.reference(d)
    def test_external_source_ids_cannot_auto_certify_provenance(self):
        from causaveri035.main import external_evaluation
        with tempfile.TemporaryDirectory() as d:
            result=external_evaluation(d,Path(d)/'out',None,allow_server=False)
            self.assertFalse(result['external_visual_generalization_supported'])
            self.assertFalse(result['independent_sources_verified'])
            self.assertTrue((Path(d)/'out'/'EXTERNAL035_STATUS.json').is_file())

if __name__=='__main__':unittest.main()
