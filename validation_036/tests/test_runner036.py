import tempfile,unittest,os
from pathlib import Path
from unittest.mock import patch
from causaveri036 import main

class RunnerTest(unittest.TestCase):
    def test_run_external_absent_scientific_no_go_and_resume_preserves_completed_stage(self):
        training=[{'repeat':r,'seed':r,'gate':'short','attempt':0,'elapsed':-1,'gap':-1,'outcome':0} for r in range(5)]
        from causaveri035 import main as old
        with tempfile.TemporaryDirectory() as tmp,\
             patch.object(main,'reference',return_value=(training,main.TRAINING_SHA)),\
             patch.object(main,'audit',return_value={'completed':True,'previous035_computations_rerun':False}),\
             patch.object(main,'neural_fairness_audit',return_value={'completed':True,'published_neural_baseline_fairly_matched':False}),\
             patch.object(old,'external_evaluation',return_value={'completed':True,'state':'NOT_EVALUATED','independent_sources_verified':False}):
            args=['--project',tmp,'--mode','external']
            self.assertEqual(main.main(args),0)
            output=next((Path(tmp)/'validation_036'/'runs').glob('research036-*'))
            first=(output/'MASTER036_REPORT.md').read_bytes()
            first_status=main.load(output/'MASTER036_STATUS.json')
            self.assertEqual(first_status['scientific_verdict'],'NO_GO_FOR_ALL_ORIGINAL_CLAIMS')
            self.assertTrue(first_status['execution_complete'])
            self.assertEqual(main.main(args+['--resume-run',str(output)]),0)
            second_status=main.load(output/'MASTER036_STATUS.json')
            self.assertEqual(second_status['stages'],first_status['stages'])
            self.assertEqual((output/'MASTER036_REPORT.md').read_bytes(),first)
            self.assertFalse(list(Path(tmp).rglob('*MANUSCRIPT*')))
    def test_resume_rejects_changed_evaluation_size(self):
        import argparse
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            out=root/'validation_036'/'runs'/'research036-old';out.mkdir(parents=True)
            main.store(out/'MASTER036_STATUS.json',{'protocol':{'training_sha256':main.TRAINING_SHA,
               'repeats':5,'seeds':10,'budget':110,'babyai_seeds':3,'rgb_seeds':2,
               'qwen_seeds':2,'qwen_steps':110},'stages':{},'failures':{}})
            with self.assertRaises(ValueError):
                main.main(['--project',tmp,'--mode','external','--resume-run',str(out),'--seeds','11'])

if __name__=='__main__':unittest.main()
