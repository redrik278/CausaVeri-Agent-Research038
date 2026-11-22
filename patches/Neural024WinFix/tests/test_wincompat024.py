import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('compat024n', ROOT / 'Patch-TorchAC-Windows.py')
COMPAT = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = COMPAT
SPEC.loader.exec_module(COMPAT)

SOURCE = b'''import multiprocessing\r\nimport gymnasium as gym\r\n\r\nmultiprocessing.set_start_method("fork")\r\ndef worker(conn, env):\r\n    return 123\r\n'''


class WindowsCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.vendor = self.root / 'validation_024' / 'vendor_site' / 'torch_ac' / 'utils'
        self.vendor.mkdir(parents=True)
        self.source = self.vendor / 'penv.py'
        self.report = self.root / 'repair_status'

    def test_changes_only_fork_start_method_and_records_backup(self):
        self.source.write_bytes(SOURCE)
        result = COMPAT.apply(self.root, self.report, windows=True)
        self.assertEqual(result['outcome'], 'patched')
        self.assertEqual((self.vendor/'penv.py.pre_cv024_win.bak').read_bytes(), SOURCE)
        changed = self.source.read_bytes()
        self.assertIn(b'set_start_method("spawn", force=True)', changed)
        self.assertNotIn(b'set_start_method("fork")', changed)
        self.assertEqual(changed, SOURCE.replace(b'set_start_method("fork")', b'set_start_method("spawn", force=True)'))
        self.assertEqual(json.loads((self.report/'TORCHAC024_WINDOWS_COMPAT.json').read_text())['outcome'], 'patched')

    def test_rerun_is_idempotent_and_never_overwrites_backup(self):
        self.source.write_bytes(SOURCE)
        COMPAT.apply(self.root, self.report, windows=True)
        data = self.source.read_bytes()
        again = COMPAT.apply(self.root, self.report, windows=True)
        self.assertEqual(again['outcome'], 'already_patched')
        self.assertEqual(self.source.read_bytes(), data)
        self.assertEqual((self.vendor/'penv.py.pre_cv024_win.bak').read_bytes(), SOURCE)

    def test_rejects_unrecognized_vendor_content_without_modifying(self):
        self.source.write_text('import multiprocessing\nmultiprocessing.set_start_method("fork", force=True)\n')
        before = self.source.read_bytes()
        with self.assertRaisesRegex(ValueError,'unknown|unexpected|refus'):
            COMPAT.apply(self.root, self.report, windows=True)
        self.assertEqual(before, self.source.read_bytes())
        self.assertFalse((self.vendor/'penv.py.pre_cv024_win.bak').exists())

    def test_rejects_second_untracked_patch(self):
        self.source.write_bytes(SOURCE.replace(b'"fork"',b'"spawn", force=True'))
        with self.assertRaisesRegex(ValueError, 'backup|provenance'):
            COMPAT.apply(self.root, self.report, windows=True)

    def test_refuses_to_patch_outside_windows(self):
        self.source.write_bytes(SOURCE)
        with self.assertRaisesRegex(RuntimeError,'Windows'):
            COMPAT.apply(self.root, self.report, windows=False)
        self.assertEqual(self.source.read_bytes(), SOURCE)

    def test_fails_on_missing_dependency(self):
        with self.assertRaisesRegex(FileNotFoundError,'penv.py'):
            COMPAT.apply(self.root, self.report, windows=True)

    def test_refuses_suspicious_backup(self):
        self.source.write_bytes(SOURCE)
        (self.vendor/'penv.py.pre_cv024_win.bak').write_bytes(b'other vendor file')
        with self.assertRaisesRegex(ValueError, 'backup'):
            COMPAT.apply(self.root, self.report, windows=True)

if __name__ == '__main__':
    unittest.main()
