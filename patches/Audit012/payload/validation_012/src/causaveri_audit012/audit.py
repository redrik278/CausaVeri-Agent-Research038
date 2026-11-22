"""Offline evidence checks and reproducibility-focused manuscript audit.

Uses ONLY the user-supplied bundled summaries and the local project inventory.
No hidden online queries, training, causal identification or publication certification.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import platform
import re
import shutil
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

EXPECTED_FILES = (
    'NAV003_REPORT.md','NAV004_REPORT.md','NAV005_REPORT.md','NAV006_REPORT.md','NAV006_STATUS.json',
    'CAUSAL008_REPORT.md','CAUSAL008_RESULTS.json','CAUSAL008_STATUS.json',
    'REPAIR009B_REPORT.md','INTEGRATION010_REPORT.md','BENCHMARK011_REPORT.md','BUNDLE_STATUS.json',
    'BENCHMARK011B_REPORT.md','BENCHMARK011B_STATUS.json',
)
SOURCE_DIRS = ('validation_005/src','validation_006/src','validation_007b/src','validation_008/src',
               'validation_009/src','validation_009b/src','validation_010/src',
               'validation_011/src','validation_011b/src','validation_012/src')

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

def read_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def verify_evidence(evidence_dir: Path):
    """Verifies the copied evidence files against signed-in-ZIP SHA manifest."""
    manifest = read_json(evidence_dir / 'EVIDENCE_SHA256.json')
    if sorted(manifest['files']) != sorted(EXPECTED_FILES):
        raise ValueError('Evidence inventory differs from known required snapshots')
    mismatches = []
    for name, expected in manifest['files'].items():
        found = evidence_dir / name
        if not found.is_file() or sha256(found) != expected:
            mismatches.append(name)
    if mismatches:
        raise ValueError('Evidence checksum mismatch/missing: ' + ', '.join(mismatches))
    return manifest

def metrics_from_sources(evidence_dir: Path):
    """No inference of unobserved raw outcomes; uses only reported summaries."""
    verify_evidence(evidence_dir)
    a = read_json(evidence_dir / 'CAUSAL008_RESULTS.json')
    c = read_json(evidence_dir / 'CAUSAL008_STATUS.json')
    b = read_json(evidence_dir / 'BENCHMARK011B_STATUS.json')
    d = read_json(evidence_dir / 'BUNDLE_STATUS.json')
    report11b = (evidence_dir / 'BENCHMARK011B_REPORT.md').read_text(encoding='utf-8-sig')
    report11 = (evidence_dir / 'BENCHMARK011_REPORT.md').read_text(encoding='utf-8-sig')
    if len(a.get('results', [])) != 12:
        raise ValueError('Expected three repeats across four split evaluations in CAUSAL008_RESULTS')
    split_groups = defaultdict(list)
    for item in a['results']:
        split_groups[item['split']].append(item)
    split_metrics = {}
    for key in ('calibration', 'iid', 'heldout', 'shift'):
        group = split_groups.get(key, [])
        if len(group) != 3 or sorted(i['repeat'] for i in group) != [0,1,2]:
            raise ValueError(f'Unexpected repeats for split {key}')
        screened = mean(float(i['screened']['macro_brier']) for i in group)
        unmasked = mean(float(i['unmasked']['macro_brier']) for i in group)
        split_metrics[key] = {
            'n_per_repeat': group[0]['n'], 'repeats': 3,
            'screened_macro_brier_mean': round(screened, 9),
            'unmasked_macro_brier_mean': round(unmasked, 9),
            'unmasked_minus_screened': round(unmasked-screened, 9),
        }
    one_step = a['one_step_action_selection']
    if len(one_step) != 3:
        raise ValueError('Unexpected one-step repeat count')
    case_n = sum(int(x['n_cases']) for x in one_step)
    case_differences = sum(int(x['decision_disagreements']) for x in one_step)
    if not b.get('completed', False) or not b.get('new_identity_preserving_benchmark_valid', False):
        raise ValueError('011B validity benchmark not completed or marked invalid')
    if b.get('historical_delayed_door_benchmark_valid') is not False:
        raise ValueError('Legacy invalid benchmark must be flagged as invalid')
    if b.get('valid_intervention_identity_violations') != 0:
        raise ValueError('Integrity violations in corrected benchmark')
    valid = [x for x in b['valid_episode_success_by_group'] if x['regime'] != 'invalid_legacy_replacement']
    invalid = [x for x in b['valid_episode_success_by_group'] if x['regime'] == 'invalid_legacy_replacement']
    if len(valid) != 20 or len(invalid) != 1:
        raise ValueError('Unexpected 011B group layout')
    nvalid = sum(int(x['n']) for x in valid)
    successes = sum(int(x['n'])*float(x['success_rate']) for x in valid)
    if nvalid != b.get('valid_episodes') or nvalid != 160 or abs(successes - nvalid) > 1e-9:
        raise ValueError('011B valid episodes do not match the reported full-success claim')
    pair_match = re.search(r'Aligned action deviations:\s*\*\*(\d+)\*\* across (\d+) matched valid pairs', report11b)
    if not pair_match:
        raise ValueError('Cannot find 011B aligned action comparison')
    paired_diff, paired_n = map(int, pair_match.groups())
    if paired_diff != b.get('screened_unmasked_action_differences', -1):
        raise ValueError('011B report and status action differences disagree')
    if 'Screened vs unmasked: 0 aligned-step action differences across 40 pairs' not in report11:
        raise ValueError('011 report cannot confirm original comparison')
    qa = d.get('qwen_audit', {})
    return {
        'patch_008': {
            'repeats': 3, 'splits': split_metrics,
            'one_step_action_cases': case_n, 'one_step_action_differences': case_differences,
            'causal_identification_proven': bool(c.get('causal_identification_proven', False)),
            'candidate_parent_screen_exists': bool(c.get('learned_predictive_parent_screen', False)),
        },
        'patch_011': {
            'episodes': d['stages']['011']['episodes'],
            'qwen_audit_available': bool(qa.get('available', False)),
            'qwen_attempted_calls': int(qa.get('attempted_calls', 0)),
            'invalid_delayed_door_regime_historically_used': True,
        },
        'patch_011b': {
            'valid_policy_episodes': nvalid,
            'unique_task_regime_seed_settings': 32,
            'valid_successes': int(successes),
            'valid_identity_violations': int(b['valid_intervention_identity_violations']),
            'legacy_negative_control_episodes': int(b['invalid_legacy_control_episodes']),
            'screened_unmasked_aligned_pair_n': paired_n,
            'screened_unmasked_aligned_action_differences': paired_diff,
            'per_regime_summary': [
                {'environment': x['environment'], 'regime': x['regime'],
                 'policy': x['policy'], 'n': x['n'], 'success_rate': x['success_rate'],
                 'mean_steps': round(float(x['mean_steps']), 3)}
                for x in valid
            ],
        },
    }

def publication_gate(metrics):
    return {
        'submission_ready': False,
        'gates': {
            'completed_validity_corrected_benchmark': True,
            'causally_identified_scm': False,
            'screened_model_changed_actions_vs_unmasked': (
                metrics['patch_011b']['screened_unmasked_aligned_action_differences'] > 0),
            'improved_causal_decision_outcomes': False,
            'validated_multimodal_vlm_decision_making': False,
            'full_text_closest_prior_review': False,
            'strong_published_baseline_reproduced': False,
            'external_visual_generalization': False,
            'adequate_multi_mechanism_statistical_power': False,
            'verified_q1_journal_target': False,
            'reproducibility_archive_complete': False,
        },
        'warning': 'This tool audits evidence. It does not establish novelty, causality or journal acceptance.',
    }

def project_inventory(root: Path):
    """Read-only SHA-256 listing of locally installed Python source for provenance."""
    results = []
    missing = []
    for rel in SOURCE_DIRS:
        p = root / rel
        if not p.is_dir():
            missing.append(rel)
            continue
        for f in sorted(p.rglob('*.py')):
            results.append({'path': f.relative_to(root).as_posix(), 'sha256': sha256(f)})
    return {'files': results, 'missing_source_dirs': missing}

def render_report(m, gate, provenance):
    s=m['patch_008']['splits']; b=m['patch_011b']
    lines=[
        '# Patch 012 — Evidence-based research audit', '',
        '**Result: AUDIT COMPLETE; SCIENTIFIC SUBMISSION GATE NOT PASSED.**', '',
        'This is a reproducibility and manuscript consistency audit. No new causal performance experiment was run.', '',
        '## Recomputed Patch 008 mean macro Brier (three repeats; lower is better)', '',
        '| Split | Screened | Unmasked | Unmasked − screened |',
        '|---|---:|---:|---:|',
    ]
    for key in ('calibration','iid','heldout','shift'):
        a=s[key]
        lines.append(f'| {key} | {a["screened_macro_brier_mean"]:.6f} | {a["unmasked_macro_brier_mean"]:.6f} | {a["unmasked_minus_screened"]:+.6f} |')
    lines += [
        '',f'In the Patch 008 local action study, {m["patch_008"]["one_step_action_differences"]} action differences occurred across {m["patch_008"]["one_step_action_cases"]} cases.',
        '', '## Corrected Patch 011B', '',
        f'- Valid policy episodes: **{b["valid_successes"]}/{b["valid_policy_episodes"]}** successful (32 distinct task/regime/seed settings reused by 5 policies).',
        f'- Legacy negative-control episodes: **{b["legacy_negative_control_episodes"]}**, not included in valid performance results.',
        f'- Verifier identity violations: **{b["valid_identity_violations"]}**.',
        f'- Screened versus unmasked action differences: **{b["screened_unmasked_aligned_action_differences"]} across {b["screened_unmasked_aligned_pair_n"]} matched pairs**.',
        '', '## Material findings', '',
        '- The earlier door-replacement delayed-door task failures are **invalid as planner-failure evidence**.',
        '- The corrected benchmark demonstrates task completion in its limited evaluated settings.',
        '- There is **no** evidence in these records that screened dynamics improves actions or success over unmasked dynamics.',
        '- The tested RGB policy uses a fixed-renderer supervised decoder, not an LLM vision planner.',
        f'- Qwen3-VL calls attempted during Patch 011: **{m["patch_011"]["qwen_attempted_calls"]}**; it was unavailable.',
        '- A predictive parent screen does not identify an SCM; a deterministic simulator what-if is not an identified stochastic counterfactual.',
        '', '## Publication-readiness blockers', '',
    ]
    for name, ok in gate['gates'].items():
        lines.append(f'- [{"x" if ok else " "}] {name.replace("_", " ")}')
    lines += [
        '', '**Decision:** not ready for Q1 journal submission. Read the adjacent `MANUSCRIPT_DRAFT.md`, `LITERATURE_NOVELTY_AUDIT.md`, and `EXPERIMENT_GAP_PLAN.md`.',
        '', '## Evidence integrity', '',
        f'- {len(provenance["evidence_sha256"])} bundled source evidence files SHA-256 verified.',
        f'- {len(provenance["local_project_source_inventory"]["files"])} installed Python source files fingerprinted; missing source directories: {len(provenance["local_project_source_inventory"]["missing_source_dirs"])}.',
        '- Source file inventory is read-only and does not independently test scientific correctness.',
        '', '---', '',
        'This audit is intentionally conservative. Source: immutable user-uploaded evidence copies and read-only installed source fingerprints.'
    ]
    return '\n'.join(lines)+'\n'

def generate(project_root: Path, run_name: str):
    root = project_root.resolve()
    patch = root / 'validation_012'
    evidence_dir = patch / 'evidence'
    docs = patch / 'docs'
    if not patch.is_dir() or not docs.is_dir():
        raise FileNotFoundError('validation_012 patch is not installed in project')
    for f in ('MANUSCRIPT_DRAFT.md','LITERATURE_NOVELTY_AUDIT.md','EXPERIMENT_GAP_PLAN.md',
              'REPRODUCIBILITY_CHECKLIST.md','LITERATURE_REGISTRY.json'):
        if not (docs / f).is_file():
            raise FileNotFoundError(f'Missing required documentation {f}')
    manifest = verify_evidence(evidence_dir)
    metrics = metrics_from_sources(evidence_dir)
    gate = publication_gate(metrics)
    inventory = project_inventory(root)
    out = patch / 'runs' / run_name
    if out.exists():
        raise FileExistsError(f'Refusing to overwrite existing audit run: {out}')
    out.mkdir(parents=True)
    provenance = {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'audit_not_independent_reproduction': True,
        'python_version': platform.python_version(),
        'evidence_sha256': manifest['files'],
        'local_project_source_inventory': inventory,
        'references_last_checked': '2026-11-19',
    }
    (out/'PATCH012_STATUS.json').write_text(json.dumps({
        'patch': '012', 'audit_completed': True, 'ready_for_submission': False,
        'scientific_result': 'No validated causal action advantage; prior invalid delayed-door comparator corrected',
        'metrics': metrics, 'publication_gate': gate,
        'references_last_checked': '2026-11-19',
        'methodological_limit': 'Summaries supplied by user; not a reanalysis of full raw traces or a systematic literature review',
    }, indent=2), encoding='utf-8')
    (out/'PROVENANCE.json').write_text(json.dumps(provenance, indent=2), encoding='utf-8')
    (out/'PATCH012_REPORT.md').write_text(render_report(metrics,gate,provenance),encoding='utf-8')
    for f in docs.iterdir():
        if f.is_file() and f.suffix in ('.md','.bib','.json'):
            shutil.copy2(f,out/f.name)
    return out

def main():
    parser=argparse.ArgumentParser(description='Patch 012 offline novelty and reproducibility audit')
    parser.add_argument('--project-root', type=Path, required=True)
    parser.add_argument('--run-name', required=True)
    args=parser.parse_args()
    if not re.fullmatch(r'audit-[0-9]{8}-[0-9]{6}(?:-[0-9a-f]{4})?',args.run_name):
        parser.error('run-name must be timestamped audit-YYYYMMDD-HHMMSS[-hex]')
    out=generate(args.project_root,args.run_name)
    print('[012/COMPLETE] Report: '+str(out/'PATCH012_REPORT.md'))
    print('[012/COMPLETE] Manuscript: '+str(out/'MANUSCRIPT_DRAFT.md'))
    print('[012/COMPLETE] Status: '+str(out/'PATCH012_STATUS.json'))
    print('[012/NOTICE] Evidence audit completed. Scientific submission readiness remains FALSE.')

if __name__=='__main__':
    main()
