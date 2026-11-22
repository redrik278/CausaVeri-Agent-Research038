"""Auditable, one-line Windows compatibility patch for installed torch-ac 1.4.0.

The upstream torch-ac library assumes POSIX `fork` at module import. Windows
supports `spawn` instead. The rollout/update PPO algorithms are untouched.
The compatibility edit is applied only to the project's isolated vendor copy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

OLD = b'multiprocessing.set_start_method("fork")'
NEW = b'multiprocessing.set_start_method("spawn", force=True)'
BACKUP_NAME = 'penv.py.pre_cv024_win.bak'
JOURNAL = 'TORCHAC024_WINDOWS_COMPAT.json'


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def apply(project_root: Path, output_dir: Path, *, windows: bool | None = None) -> dict:
    if windows is None:
        windows = os.name == 'nt'
    if not windows:
        raise RuntimeError('Windows-only compatibility change refused on non-Windows platform')
    project_root = Path(project_root).resolve()
    file = project_root / 'validation_024' / 'vendor_site' / 'torch_ac' / 'utils' / 'penv.py'
    backup = file.with_name(BACKUP_NAME)
    if not file.is_file():
        raise FileNotFoundError(f'Missing vendor torch-ac penv.py: {file}')
    original = file.read_bytes()
    if original.count(OLD) == 1 and NEW not in original:
        if backup.exists() and backup.read_bytes() != original:
            raise ValueError('Existing backup does not match installed original; refusing to modify vendor package')
        target = original.replace(OLD, NEW)
        if backup.exists():
            saved = backup.read_bytes()
            if saved != original:
                raise ValueError('Existing backup is unexpected')
        else:
            # Fail rather than silently replace a backup from an earlier source version.
            with backup.open('xb') as sink:
                sink.write(original)
        if file.read_bytes() != original:
            raise RuntimeError('Installed vendor file changed during preflight; refusing to patch')
        file.write_bytes(target)
        if file.read_bytes() != target:
            raise IOError('Patched vendor file hash verification failed')
        outcome = 'patched'
    elif original.count(NEW) == 1 and OLD not in original:
        if not backup.exists():
            raise ValueError('Patched vendor file has no provenance backup; refusing to assume correctness')
        saved = backup.read_bytes()
        if saved.count(OLD) != 1 or saved.replace(OLD, NEW) != original:
            raise ValueError('Existing backup is inconsistent with exact compatibility change')
        target = original
        outcome = 'already_patched'
    else:
        raise ValueError('Unknown/unexpected torch-ac start-method source; refusing unsafe patch')

    source = backup.read_bytes()
    result = {
        'patch': '024N_WINDOWS_TORCHAC_COMPAT',
        'outcome': outcome,
        'project_root': str(project_root),
        'patched_file': str(file),
        'backup_file': str(backup),
        'original_sha256': digest(source),
        'patched_sha256': digest(target),
        'backup_matches_exact_original': True,
        'exact_change': 'multiprocessing.set_start_method("fork") -> multiprocessing.set_start_method("spawn", force=True)',
        'modifies_ppo_algorithm': False,
        'limitations': 'Windows-only, vendor process-start compatibility; no neural PPO training success is implied',
    }
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / JOURNAL).write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--project-root', required=True)
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    try:
        result = apply(Path(args.project_root), Path(args.output_dir))
        print(json.dumps({'ok': True, 'outcome': result['outcome'], 'file': result['patched_file']}))
        return 0
    except Exception as exc:
        print(json.dumps({'ok': False, 'error': f'{type(exc).__name__}: {exc}'}), file=sys.stderr)
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
