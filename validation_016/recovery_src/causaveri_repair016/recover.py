"""Resume only the failed BabyAI continuity stage from Stages 015--018.

Never rewrites old evaluation or evidence files. Stage 015 two-gate model weights
are NOT transferred; this is a Stage 014 BabyAI-domain retraining check.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

SOURCE_REPORTS = (
    ('015','MECHANISM015_REPORT.md'),
    ('016','TRANSFER016_REPORT.md'),
    ('016','TRANSFER016_STATUS.json'),
    ('017','BASELINES017_REPORT.md'),
    ('018','PRESUBMISSION018_REPORT.md'),
    ('018','PRESUBMISSION018_STATUS.json'),
)


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write('\n')


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as f:
        f.write(value)


def source_paths(root: Path, source_run: str) -> dict[str, Path]:
    if not re.fullmatch(r'[A-Za-z0-9_-]{3,100}', source_run):
        raise ValueError('Unsafe or invalid source run identifier')
    found = {}
    for stage, name in SOURCE_REPORTS:
        key = f'{stage}/{name}'
        path = root / f'validation_{stage}' / 'runs' / source_run / name
        if not path.is_file():
            raise FileNotFoundError(f'Original stage evidence missing: {path}')
        found[key] = path
    return found


def ensure_original_failed_only_016(root: Path, source_run: str) -> tuple[dict, dict[str, Path]]:
    paths = source_paths(root, source_run)
    status = json.loads(paths['018/PRESUBMISSION018_STATUS.json'].read_text(encoding='utf-8'))
    stage_status = json.loads(paths['016/TRANSFER016_STATUS.json'].read_text(encoding='utf-8'))
    if status.get('run_id') != source_run or status.get('engine') != 'minigrid':
        raise ValueError('Existing run does not match requested completed MiniGrid source')
    if not status.get('completed'):
        raise ValueError('Original 015/017/018 audit did not complete')
    if status.get('conditions', {}).get('babyai_continuity_completed') or stage_status.get('completed'):
        raise ValueError('Original Stage 016 is already successful; recovery not needed')
    return status, paths


def render_report(source_run: str, recovery_run: str, babyai: dict, baselines_unchanged: bool) -> str:
    return ('# Stage 016 — Recovery of missing BabyAI continuity check\n\n'
       f'- Original 015--018 run: `{source_run}`\n'
       f'- Separate recovery run: `{recovery_run}`\n'
       f'- BabyAI policy episodes: **{babyai["policy_episodes"]}**\n'
       f'- Distinct task/regime/seed settings: **{babyai["unique_task_regime_seed_settings"]}**\n'
       f'- Verifier identity violations: **{babyai["identity_violations"]}**\n'
       f'- Matched settings with behavior differences: **{babyai["n_policy_difference_blocks"]}**\n'
       f'- Original evidence files preserved byte-for-byte: **{baselines_unchanged}**\n\n'
       '## Validity and scientific limits\n\n'
       '- Repairs the missing `validation_013\\src` import path for the Stage 014 adapter.\n'
       '- Executes ONLY Stage 016. No new Stage 015, 017, or 018 scientific benchmark is run.\n'
       '- This uses fresh BabyAI-domain parameters. Stage 015 two-gate model weights are NOT transferred.\n'
       '- Does not demonstrate causal-planning superiority, a causal SCM, Qwen3-VL autonomy, or Q1 readiness.\n'
       '- The original failed Stage 016 status is retained as historical provenance; this is a linked correction.\n'
       '- See `BABYAI014_REPORT.md`, `BABYAI014_EPISODES.csv`, and `BABYAI014_STATUS.json` beside this file.\n')


def recover(root: Path, source_run: str, seeds: int = 6, train_seeds: int = 7,
            rgb_train: int = 16, maxsteps: int = 600, rate: float = 0.38,
            execute_fn=None, recovery_run: str | None = None) -> dict:
    root = Path(root).resolve()
    if not root.is_dir():
        raise FileNotFoundError(root)
    if not (1 <= seeds <= 200 and 1 <= train_seeds <= 200 and 2 <= rgb_train <= 200
            and 60 <= maxsteps <= 2000 and 0 < rate <= 1):
        raise ValueError('Invalid Stage 016 experimental parameters')
    prior_status, anchors = ensure_original_failed_only_016(root, source_run)
    before = {key: digest(path) for key,path in anchors.items()}
    if recovery_run is None:
        recovery_run = ('stage016-repair-' + datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
                        + '-' + secrets.token_hex(3))
    if not re.fullmatch(r'[A-Za-z0-9_-]{3,100}', recovery_run):
        raise ValueError('Unsafe recovery run identifier')
    r016 = root/'validation_016'/'runs'/recovery_run
    r018 = root/'validation_018'/'runs'/recovery_run
    if r016.exists() or r018.exists():
        raise FileExistsError('Recovery run already exists; will not overwrite previous data')
    r016.mkdir(parents=True)
    r018.mkdir(parents=True)
    provenance = {'original_run_id':source_run,'recovery_run_id':recovery_run,
                  'source_file_sha256':before,'source_018_status':prior_status,
                  'parameters':{'seeds':seeds,'train_seeds':train_seeds,'rgb_train':rgb_train,
                                'maxsteps':maxsteps,'rate':rate},
                  'scientific_claims_unchanged':True,'ready_for_q1_submission':False}
    try:
        if execute_fn is None:
            from causaveri_prepub.runner import run_babyai
            execute_fn = run_babyai
        result = execute_fn(root, recovery_run, seeds, train_seeds, rgb_train, maxsteps, rate)
        if not result.get('completed'):
            raise RuntimeError('Stage 016 runner returned unsuccessful result')
        detail_path = r016/'BABYAI014_STATUS.json'
        report_path = r016/'BABYAI014_REPORT.md'
        if not detail_path.is_file() or not report_path.is_file():
            raise RuntimeError('Stage 014 did not write expected BabyAI evidence')
        detail = json.loads(detail_path.read_text(encoding='utf-8'))
        if not detail.get('actual_babyai_algorithm_transfer_completed'):
            raise RuntimeError('Live BabyAI transfer execution not marked complete')
        if int(detail.get('policy_episodes', -1)) != 16 * seeds:
            raise RuntimeError('Unexpected BabyAI episode count: expected 16 per seed')
        if int(detail.get('identity_violations', -1)) != 0:
            raise RuntimeError('BabyAI verifier integrity check failed')
        after = {key: digest(path) for key,path in anchors.items()}
        if before != after:
            raise RuntimeError('Original evidence file changed during recovery')
        stage_status = {
            'completed':True,'patch':'016-recovery','prior_stages_reexecuted':False,
            'original_run_id':source_run,'recovery_run_id':recovery_run,
            'original_reports_unchanged':True,'identity_violations':0,
            'babyai_policy_episodes':detail['policy_episodes'],
            'unique_task_regime_seed_settings':detail['unique_task_regime_seed_settings'],
            'n_policy_difference_blocks':detail['n_policy_difference_blocks'],
            'direct_015_weights_transferred':False,'qwen_policy_tested':False,
            'causal_superiority_proven':False,'ready_for_q1_submission':False,
            'original_report_sha256':before,
        }
        write_json(r016/'TRANSFER016_RECOVERY_STATUS.json',stage_status)
        write_text(r016/'TRANSFER016_RECOVERY_REPORT.md',render_report(source_run,recovery_run,detail,True))
        summary = {
            'completed':True,'research_gate':'NO_GO_FOR_CAUSAL_SUPERIORITY_CLAIM',
            'original_018_run_id':source_run,'recovery_run_id':recovery_run,
            'prior_015_017_018_results_preserved':True,
            'stage_016_recovered':True,
            'stage_016_policy_episodes':detail['policy_episodes'],
            'stage_016_identity_violations':0,
            'ready_for_q1_submission':False,
            'claim':'Completes continuity check only; does not change scientific 015/017/018 conclusions',
            'original_018_status_sha256':before['018/PRESUBMISSION018_STATUS.json'],
            'linked_recovery_status':'validation_016/runs/'+recovery_run+'/TRANSFER016_RECOVERY_STATUS.json',
        }
        write_json(r018/'PRESUBMISSION018_RECOVERY_STATUS.json',summary)
        write_text(r018/'PRESUBMISSION018_RECOVERY_REPORT.md',
              '# Stage 018 — Linked Stage 016 recovery note\n\n'
              f'Original Stage 018 run: `{source_run}`. This supplement retains the historical no-go verdict and all original source reports.\n\n'
              f'Stage 016 continuity check completed in new run `{recovery_run}` with {detail["policy_episodes"]} BabyAI policy episodes and zero verifier-identity violations.\n\n'
              'This is a recovery note, not an independent replication or a revised causal-superiority result.\n')
        write_json(r018/'RECOVERY016_PROVENANCE.json',provenance)
        print('[016/REPAIR] Completed BabyAI continuity, episodes:', detail['policy_episodes'],flush=True)
        print('[016/REPAIR] Stage 016 report:',r016/'TRANSFER016_RECOVERY_REPORT.md',flush=True)
        print('[018/REPAIR] Linked audit:',r018/'PRESUBMISSION018_RECOVERY_STATUS.json',flush=True)
        print('[018/GATE] NO_GO_FOR_CAUSAL_SUPERIORITY_CLAIM',flush=True)
        return stage_status
    except Exception as exc:
        # No previous files touched; incomplete new run remains for diagnosis.
        if not (r016/'TRANSFER016_RECOVERY_STATUS.json').exists():
            write_json(r016/'RECOVERY016_FAILURE.json',{
                'completed':False,'original_run_id':source_run,'recovery_run_id':recovery_run,
                'error':f'{type(exc).__name__}: {exc}', 'ready_for_q1_submission':False,
            })
        raise


def parse(argv=None):
    p=argparse.ArgumentParser(description='Stage 016-only recovery after missing validation_013/src')
    p.add_argument('--project-root',required=True)
    p.add_argument('--source-run-id',required=True)
    p.add_argument('--seeds',type=int,default=6)
    p.add_argument('--train-seeds',type=int,default=7)
    p.add_argument('--rgb-train',type=int,default=16)
    p.add_argument('--maxsteps',type=int,default=600)
    p.add_argument('--rate',type=float,default=.38)
    return p.parse_args(argv)


def main():
    args=parse()
    recover(Path(args.project_root),args.source_run_id,args.seeds,args.train_seeds,
            args.rgb_train,args.maxsteps,args.rate)


if __name__=='__main__':
    main()
