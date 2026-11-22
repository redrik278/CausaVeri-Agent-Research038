import tempfile,unittest
from pathlib import Path
from causaveri034.external import inspect_external_dataset
class ExternalGroundTruthTests(unittest.TestCase):
    def test_missing_data_is_not_external_generalization(self):
        with tempfile.TemporaryDirectory() as temp:
            result=inspect_external_dataset(Path(temp))
            self.assertEqual(result['state'],'NOT_EVALUATED')
            self.assertFalse(result['generalization_proven'])
    def test_an_invalid_dataset_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);(p/'manifest.csv').write_text('image,front_type\n../escape.png,door\n')
            result=inspect_external_dataset(p)
            self.assertEqual(result['state'],'INVALID')
if __name__=='__main__':unittest.main()
