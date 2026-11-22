import json
import tempfile
import unittest
from pathlib import Path
from causaveri_audit012.audit import (
    EXPECTED_FILES, sha256, verify_evidence, metrics_from_sources,
    publication_gate, render_report, generate
)

PATCH_ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = PATCH_ROOT / 'evidence'

class EvidenceAuditTests(unittest.TestCase):
    def test_fixed_evidence_set_hashed(self):
        m=verify_evidence(EVIDENCE)
        self.assertEqual(len(m['files']),14)
        self.assertEqual(set(m['files']),set(EXPECTED_FILES))

    def test_splits_and_repeat_count(self):
        m=metrics_from_sources(EVIDENCE)
        self.assertEqual(m['patch_008']['repeats'],3)
        self.assertEqual(set(m['patch_008']['splits']),{'calibration','iid','heldout','shift'})

    def test_heldout_disproves_consistent_advantage(self):
        m=metrics_from_sources(EVIDENCE)
        h=m['patch_008']['splits']['heldout']
        self.assertLess(h['unmasked_macro_brier_mean'],h['screened_macro_brier_mean'])

    def test_one_step_no_action_advantage(self):
        m=metrics_from_sources(EVIDENCE)
        self.assertEqual(m['patch_008']['one_step_action_cases'],270)
        self.assertEqual(m['patch_008']['one_step_action_differences'],0)

    def test_legacy_not_counted_as_valid(self):
        b=metrics_from_sources(EVIDENCE)['patch_011b']
        self.assertEqual(b['valid_policy_episodes'],160)
        self.assertEqual(b['valid_successes'],160)
        self.assertEqual(b['unique_task_regime_seed_settings'],32)
        self.assertEqual(b['legacy_negative_control_episodes'],2)
        self.assertEqual(b['valid_identity_violations'],0)
        self.assertEqual(b['screened_unmasked_aligned_action_differences'],0)

    def test_submission_gate_is_conservative(self):
        m=metrics_from_sources(EVIDENCE)
        g=publication_gate(m)
        self.assertFalse(g['submission_ready'])
        self.assertFalse(g['gates']['improved_causal_decision_outcomes'])
        self.assertFalse(g['gates']['causally_identified_scm'])

    def test_rejects_corrupt_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            td=Path(temp)
            for f in EVIDENCE.iterdir():
                (td/f.name).write_bytes(f.read_bytes())
            (td/'CAUSAL008_REPORT.md').write_text('TAMPERED')
            with self.assertRaisesRegex(ValueError,'Evidence checksum mismatch'):
                verify_evidence(td)

    def test_render_report_has_caution(self):
        m=metrics_from_sources(EVIDENCE)
        g=publication_gate(m)
        p={'evidence_sha256':verify_evidence(EVIDENCE)['files'],
           'local_project_source_inventory':{'files':[],'missing_source_dirs':[]}}
        report=render_report(m,g,p)
        self.assertIn('NOT PASSED',report)
        self.assertIn('160/160',report)
        self.assertIn('32 matched pairs',report)

    def test_real_docs_have_no_unqualified_claim(self):
        manuscript=(PATCH_ROOT/'docs'/'MANUSCRIPT_DRAFT.md').read_text()
        literature=(PATCH_ROOT/'docs'/'LITERATURE_NOVELTY_AUDIT.md').read_text()
        self.assertIn('NOT READY FOR JOURNAL SUBMISSION',manuscript)
        self.assertIn('Direct collision',literature)

    def test_generate_clean_temp_project(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            import shutil
            shutil.copytree(PATCH_ROOT,root/'validation_012')
            out=generate(root,'audit-20261119-112233')
            self.assertTrue((out/'MANUSCRIPT_DRAFT.md').is_file())
            status=json.loads((out/'PATCH012_STATUS.json').read_text())
            self.assertTrue(status['audit_completed'])
            self.assertFalse(status['ready_for_submission'])
            with self.assertRaises(FileExistsError):
                generate(root,'audit-20261119-112233')

if __name__=='__main__':unittest.main()
