import tempfile,unittest,json
from pathlib import Path
from causaveri034.main import main

class ConsolidatedOfflinePilotTest(unittest.TestCase):
    def test_offline_pipeline_is_real_and_does_not_write_manuscript(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(main(['--project',temp,'--mode','offline','--repeats','5']),0)
            files=list((Path(temp)/'validation_034'/'runs').glob('*/MASTER034_STATUS.json'))
            self.assertEqual(len(files),1)
            status=json.loads(files[0].read_text())
            self.assertTrue(status['execution_complete'])
            self.assertEqual(status['scientific_verdict'],'NO_GO_FOR_ALL_ORIGINAL_CLAIMS')
            self.assertFalse(status['all_scientific_goals_achieved'])
            self.assertEqual(status['stages']['offline_replay']['n_predictions'],4464)
            self.assertFalse(list(Path(temp).rglob('*MANUSCRIPT*')))

if __name__=='__main__':unittest.main()
