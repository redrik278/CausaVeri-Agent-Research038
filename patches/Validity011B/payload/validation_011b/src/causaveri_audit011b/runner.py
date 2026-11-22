"""Evaluate Patch 011's policies under valid vs invalid door interventions.

NOTE: the historic delayed-door failure was confounded by intervention code
replacing BabyAI verifier-tracked objects after reset. This run isolates that
artifact without changing the existing project modules or trained baselines.
"""
from __future__ import annotations
import argparse
import csv
import json
import re
import sys
import time
import traceback
from collections import defaultdict
from pathlib import Path

from causaveri_audit011b.doors import audit_snapshot, install_identity_preserving_delay
from causaveri_bench011 import bundle as prior
from causaveri_bench011.statistics import paired_intervals, aligned_differences

TASKS = ('BabyAI-Unlock-v0', 'BabyAI-UnlockPickup-v0')
POLICIES = ('symbolic_inventory', 'symbolic_recovery', 'rgb_recovery',
            'six_screened_rgb', 'six_unmasked_rgb')


def dump_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=str), encoding='utf-8')


def dump_csv(path, records):
    records = list(records)
    if not records:
        return
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = sorted({k for r in records for k in r})
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(records)


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row['environment'], row['regime'], row['policy'])].append(row)
    output = []
    for (env, regime, policy), group in sorted(groups.items()):
        n = len(group)
        output.append({
            'environment': env, 'regime': regime, 'policy': policy, 'n': n,
            'success_rate': sum(int(r['success']) for r in group) / n,
            'mean_steps': sum(float(r['steps']) for r in group) / n,
            'mean_runtime_seconds': sum(float(r['runtime_seconds']) for r in group) / n,
            'mean_model_calls': sum(int(r.get('model_calls', 0)) for r in group) / n,
            'mean_toggle_attempts': sum(int(r['toggle_actions']) for r in group) / n,
            'mean_doors_opened': sum(int(r['n_grid_doors_open']) for r in group) / n,
            'n_missing_verifier_refs': sum(int(r['n_verifier_doors_missing']) for r in group),
            'n_door_open_but_no_success': sum(int(r['opened_tracked_door_without_success']) for r in group),
        })
    return output


def run_episode(env_id, regime, seed, policy, models, decoder,
                max_steps, max_evals):
    """Call unchanged 011 episode with a locally swapped environment modifier."""
    from minigrid.core.world_object import Door
    track = []
    previous = prior.modify_delayed_doors

    def instrumented_modifier(env, failures=2):
        world = env.unwrapped
        before = audit_snapshot(world, Door)
        if regime == 'valid_delayed_door':
            n = install_identity_preserving_delay(env, failures, Door)
        elif regime == 'invalid_legacy_replacement':
            n = previous(env, failures)
        else:
            raise RuntimeError(f'Unexpected delayed regime {regime}')
        installed = audit_snapshot(world, Door)
        if regime == 'valid_delayed_door' and env_id == 'BabyAI-Unlock-v0' and installed['n_verifier_doors'] < 1:
            raise RuntimeError('Missing BabyAI verifier-tracked door after reset; cannot validate intervention')
        track.append((world, before, installed))
        return n

    try:
        if regime != 'normal':
            prior.modify_delayed_doors = instrumented_modifier
        row, details = prior.episode(env_id,
                                      'normal' if regime == 'normal' else 'delayed_door',
                                      seed, policy, models, decoder,
                                      max_steps=max_steps, max_model_evals=max_evals)
    finally:
        prior.modify_delayed_doors = previous

    # `env.close()` has run, but its unwrapped grid still exists for offline
    # analysis. These values do not enter the policy's decision path.
    if track:
        world, before, installed = track[0]
        after = audit_snapshot(world, Door)
    else:
        before = installed = after = None
    toggles = [a for a in details['trajectory'] if a.get('action') == 5]
    changed = sum(int(bool(a.get('actual_effect_scoring_only'))) for a in toggles)
    row.update({
        'regime': regime,
        'toggle_actions': len(toggles),
        'toggle_success_effects': changed,
        'n_grid_doors_open': (after or {}).get('n_grid_doors_open', -1),
        'n_verifier_doors_open': (after or {}).get('n_verifier_doors_open', -1),
        'n_verifier_doors': (after or {}).get('n_verifier_doors', -1),
        'n_verifier_doors_missing': ((after['n_verifier_doors'] -
                                     after['n_verifier_doors_still_in_grid'])
                                    if after else -1),
        'verifier_identity_preserved': (bool(installed['n_verifier_doors'] ==
            installed['n_verifier_doors_still_in_grid']) if installed else True),
        'initial_verifier_refs': (before or {}).get('n_verifier_doors'),
        'post_install_verifier_refs': (installed or {}).get('n_verifier_doors_still_in_grid'),
        'simulator_injected_toggle_attempts': (after or {}).get('n_injected_toggle_attempts'),
        'simulator_injected_failures': (after or {}).get('n_injected_failures'),
        'opened_tracked_door_without_success': int(bool(after and
            after['n_verifier_doors_open'] > 0 and not row['success'])),
        'identified_scm': False,
        'valid_for_delayed_door_benchmark': regime != 'invalid_legacy_replacement',
    })
    details['summary'] = row
    details['intervention_diagnostic'] = {
        'before': before, 'immediately_after_install': installed,
        'after_episode': after,
        'note': 'Offline simulator identity inspection; never an agent input',
    }
    return row, details


def make_report(rows, sums, out, meta, pairs, comparisons):
    valid = [r for r in rows if r['valid_for_delayed_door_benchmark']]
    invalid = [r for r in rows if not r['valid_for_delayed_door_benchmark']]
    parts = [
        '# CausaVeri-Agent — Patch 011B: Delayed-Door Validity Correction', '',
        '**Benchmark correction; no causal superiority claim and not submission-ready.**', '',
        '## Root cause of prior benchmark artifact', '',
        'Patch 009/011 replaced `Door` objects inside the MiniGrid grid after '
        '`env.reset()`. BabyAI `OpenInstr.verify_action` checks that the door '
        'in front of the agent **is the same Python object** as the verifier-tracked '
        'door, and that it is open. This makes the earlier delayed-door `Unlock` '
        '0% result uninterpretable as evidence of controller failure.', '',
        'Patch 011B instead wraps the *existing* door object’s instance `toggle()` '
        'method for two rejected attempts, preserving the verifier object identity. '
        'The controller never receives privileged simulator identity information.', '',
        'Reference: MiniGrid v2.5.0 `minigrid/envs/babyai/core/verifier.py`, '
        '`OpenInstr.verify_action`.', '',
        '## Valid paired evaluations (eight or configured matched seeds)', '',
        '| Task | Regime | Policy | N | Success | Mean steps | Mean runtime s | Mean toggles | Missing verifier references |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|',
    ]
    for row in sums:
        if row['regime'] == 'invalid_legacy_replacement':
            continue
        parts.append(f"| {row['environment']} | {row['regime']} | {row['policy']} | "
                     f"{row['n']} | {row['success_rate']:.1%} | {row['mean_steps']:.1f} | "
                     f"{row['mean_runtime_seconds']:.2f} | {row['mean_toggle_attempts']:.1f} | "
                     f"{row['n_missing_verifier_refs']} |")
    valid_n = len(valid)
    parts.extend(['', '## Identity and intervention audit', '',
                  f'- Valid evaluated episodes: **{valid_n}**.',
                  f'- Valid interventions with verifier identity broken: '
                  f'**{sum(not r["verifier_identity_preserved"] for r in valid)}**.',
                  f'- Valid delayed `Unlock` episodes: '
                  f'**{sum(r["environment"]=="BabyAI-Unlock-v0" and r["regime"]=="valid_delayed_door" for r in valid)}**.',
                  f'- Valid episodes where a verifier-tracked door was open but '
                  f'the episode did not succeed: '
                  f'**{sum(r["opened_tracked_door_without_success"] for r in valid)}**.',
                  '', '### Invalid legacy intervention — diagnostic only', '',
                  f'- Invalid-replacement replay episodes: {len(invalid)}.',
                  f'- Of these, {sum(r["n_verifier_doors_missing"] > 0 for r in invalid)} '
                  'had verifier-tracked doors no longer present in the simulator grid.',
                  '- This legacy replay is a **negative control**. It must never be '
                  'combined with valid intervention results or used as a planning benchmark.', '',
                  '## Screened versus unmasked planner', '',
                  f'- Aligned action deviations: **{sum(x["action_differences"] for x in comparisons)}** '
                  f'across {len(comparisons)} matched valid pairs.',
                  '- Changes in task success should be compared on aligned seeds, '
                  'not as causal effect identification.', '',
                  '## Research boundaries', '',
                  '- All RGB-based policies use a renderer-specific supervised sprite decoder, not Qwen3-VL.',
                  '- Qwen3-VL audit remains separate and was unavailable in Patch 011.',
                  '- The learned screened/unmasked models are predictive ensembles, not an identified SCM.',
                  '- Synthetic delayed toggles are not native BabyAI physics.',
                  '- This is exploratory matched-seed evaluation; larger trials and external baselines are still needed.',
                  '- Real causal-planning benefit remains unproven unless the screened model changes actions and improves outcomes.', '',
                  '## Next: Patch 012 manuscript and novelty audit', '',
                  'Use the corrected valid-intervention data and explicitly mark the earlier '
                  'replacement-based delayed-door results as **invalid benchmark evidence**. '
                  'Do not claim submission readiness, causal identification or VLM-generalized perception.', ''])
    (Path(out) / 'BENCHMARK011B_REPORT.md').write_text('\n'.join(parts), encoding='utf-8')


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--root', required=True)
    p.add_argument('--run-name', required=True)
    p.add_argument('--seeds', type=int, default=8)
    p.add_argument('--legacy-seeds', type=int, default=2)
    p.add_argument('--seed-start', type=int, default=3300000)
    p.add_argument('--max-steps', type=int, default=600)
    p.add_argument('--train', type=int, default=400)
    p.add_argument('--structure', type=int, default=160)
    p.add_argument('--ensemble', type=int, default=3)
    p.add_argument('--rgb-train-episodes', type=int, default=14)
    p.add_argument('--max-model-evals', type=int, default=200)
    a = p.parse_args(argv)
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,100}', a.run_name):
        p.error('Unsafe run-name')
    if min(a.seeds, a.max_steps, a.train, a.structure, a.ensemble,
           a.rgb_train_episodes, a.max_model_evals) < 1 or a.legacy_seeds < 0:
        p.error('Invalid counts')
    if a.legacy_seeds > a.seeds:
        p.error('Legacy-seeds cannot exceed seeds')
    root = Path(a.root)
    out = root / 'validation_011b' / 'runs' / a.run_name
    out.mkdir(parents=True, exist_ok=True)
    status = {'patch': '011B', 'completed': False, 'ready_for_submission': False,
              'historical_delayed_door_benchmark_valid': False,
              'new_identity_preserving_benchmark_valid': None,
              'started_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    dump_json(out/'BENCHMARK011B_STATUS.json', status)
    try:
        from minigrid.core.world_object import Door  # noqa: F401
        print('[011B/TRAIN] Retraining matched world models on independent intervention seeds...', flush=True)
        screened, unmasked = prior.train_pair(a.train, a.structure, a.ensemble, seed=6521)
        models = {'screened': screened, 'unmasked': unmasked}
        dump_json(out/'MODEL_GRAPHS.json', {k:v.graph_report() for k,v in models.items()})
        from causaveri_nav007b.runner import fit_decoder
        print('[011B/TRAIN] Recreating fixed-renderer RGB decoder with disjoint seeds...', flush=True)
        decoder = fit_decoder(prior.ENVIRONMENTS, seed_start=2100000,
                              episodes=a.rgb_train_episodes, steps=95)
        dump_json(out/'RGB_TRAINING.json', decoder.details())
        rows=[];traces={};comparisons=[]
        for env_id in TASKS:
            for regime in ('normal','valid_delayed_door'):
                for seed in range(a.seed_start,a.seed_start+a.seeds):
                    for policy in POLICIES:
                        row, details = run_episode(env_id,regime,seed,policy,models,decoder,
                                                   a.max_steps,a.max_model_evals)
                        rows.append(row)
                        if policy in ('six_screened_rgb','six_unmasked_rgb'):
                            traces[(env_id,regime,seed,policy)] = details['trajectory']
                        dump_json(out/'traces'/f'{env_id}__{regime}__{seed}__{policy}.json', details)
                        print(f'[011B] {env_id} {regime} seed={seed} {policy} '
                              f'success={row["success"]} steps={row["steps"]} '
                              f'verifier_refs_missing={row["n_verifier_doors_missing"]}',flush=True)
        # Prior invalid benchmark replay, explicitly separate from the valid table.
        for seed in range(a.seed_start,a.seed_start+a.legacy_seeds):
            row,details = run_episode('BabyAI-Unlock-v0','invalid_legacy_replacement',
                                      seed,'symbolic_inventory',models,decoder,
                                      a.max_steps,a.max_model_evals)
            rows.append(row)
            dump_json(out/'invalid_legacy_control'/f'unlock_{seed}.json', details)
            print(f'[011B/INVALID-LEGACY] seed={seed} success={row["success"]} '
                  f'verifier_refs_missing={row["n_verifier_doors_missing"]}',flush=True)
        for env_id in TASKS:
            for regime in ('normal','valid_delayed_door'):
                for seed in range(a.seed_start,a.seed_start+a.seeds):
                    a_trace=traces[(env_id,regime,seed,'six_screened_rgb')]
                    b_trace=traces[(env_id,regime,seed,'six_unmasked_rgb')]
                    comparisons.append({'environment':env_id,'regime':regime,'seed':seed,
                                        **aligned_differences(a_trace,b_trace)})
        sums=summarize(rows)
        valid=[r for r in rows if r['valid_for_delayed_door_benchmark']]
        pairs=paired_intervals(valid,'symbolic_recovery')
        dump_csv(out/'episodes.csv',rows)
        dump_csv(out/'summary.csv',sums)
        dump_json(out/'paired_bootstrap.json',pairs)
        dump_json(out/'screened_vs_unmasked_actions.json',comparisons)
        identity_violations=sum(not r['verifier_identity_preserved'] for r in valid)
        status.update({'completed':True,
             'valid_episodes':len(valid), 'invalid_legacy_control_episodes':len(rows)-len(valid),
             'valid_intervention_identity_violations':identity_violations,
             'new_identity_preserving_benchmark_valid':identity_violations==0,
             'valid_episode_success_by_group':sums,
             'screened_unmasked_action_differences':sum(x['action_differences'] for x in comparisons),
             'causal_identification_proven':False,'qwen_vlm_decision_policy':False,
             'finished_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())})
        make_report(rows,sums,out,status,pairs,comparisons)
        dump_json(out/'BENCHMARK011B_STATUS.json',status)
        print('[011B/COMPLETE]',out/'BENCHMARK011B_REPORT.md',flush=True)
        return 0
    except Exception as exc:
        status.update(error=f'{type(exc).__name__}: {str(exc)}',traceback=traceback.format_exc())
        dump_json(out/'BENCHMARK011B_STATUS.json',status)
        print('[011B/FAILED]',status['error'],file=sys.stderr,flush=True)
        raise

if __name__=='__main__':
    raise SystemExit(main())
