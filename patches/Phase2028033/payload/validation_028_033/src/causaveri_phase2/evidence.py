"""Conservative predeclared evidence gate and non-submission manuscript drafting."""
from __future__ import annotations
import json
from pathlib import Path


def scientific_gate(mechanism,vision,neural,integration=None):
    comp=mechanism.get('comparisons') or {}
    def interval(name):return (comp.get(name) or {}).get('ci95')
    def negative_ci(name):
        x=interval(name)
        return isinstance(x,list) and len(x)==2 and x[1]<0
    success=interval('success_delta_generic')
    noninferior=bool(success and success[0]>=0)
    qwen_complete=bool(vision.get('qwen_completed') and vision.get('qwen_policy_successes',0)>0)
    result={
        'heldout_adaptive_beats_generic_on_cost':negative_ci('cost_delta_generic'),
        'heldout_adaptive_does_not_reduce_success':noninferior,
        'online_adaptive_beats_frozen':negative_ci('cost_delta_frozen'),
        'paint_negative_control_passed':bool(mechanism.get('paint_control_passed')),
        'native_heldout_physics':bool(mechanism.get('native_evidence')),
        'qwen_only_autonomy_supported':qwen_complete,
        'external_visual_generalization_supported':False, # no real external camera/domain
        'formal_causal_identification_supported':False,  # fixed hypotheses not SCM recovery
        'neural_multi_seed_executed':bool(neural.get('completed')),
        'fully_matched_published_neural_baseline':bool(neural.get('matched_neural')),
        'integrated_six_role_software':bool((integration or {}).get('all_six_roles_audited')),
        'direct_rgb_to_mechanism_planner':bool((integration or {}).get('direct_rgb_qwen_into_mechanism_planner')),
        'capacity_matched_adaptive_vs_generic':bool(mechanism.get('has_equal_capacity')),
    }
    result['all_objectives_achieved']=all(result.values())
    result['publication_gate']='AUTHOR_REVIEW_NO_GO' if not result['all_objectives_achieved'] else 'CANDIDATE_FOR_EXTERNAL_INDEPENDENT_VERIFICATION_NOT_AUTOMATIC_SUBMISSION'
    return result


def create_manuscript_addendum(path,mechanism,vision,neural,gate):
    native=bool(mechanism.get('native_evidence'))
    comparisons=mechanism.get('comparisons') or {}
    lines=['# CausaVeri-Agent — Stage 033 working manuscript addendum','',
           '**NOT SUBMISSION-READY. Draft for human scientific review.**','',
           'This section is an automatically assembled summary of the Stage 028–032 experiment outputs. '
           'It does not overwrite Manuscript V2, certify scientific novelty, or replace independent analysis.','',
           '## Evaluation scope','',
           f'- Simulator engine: {"native MiniGrid" if native else "abstract emulator ONLY (not scientific MiniGrid evidence)"}.',
           f'- MiniGrid episodes: {mechanism.get("n_minigrid","not run")}.',
           f'- Modified BabyAI episodes: {mechanism.get("n_babyai","not run")}.',
           f'- Matched common-history probe rows: {mechanism.get("n_common_history","not run")}.',
           '- The adaptive ensemble uses more parameters than the generic comparator. Equal training observations do not make this a capacity-matched experiment.',
           '- The mechanism family is hand-designed, not a recovered causal graph. Public route maps and start poses remain available.','',
           '## Held-out mechanisms: primary paired effects','']
    if comparisons:
        for name,item in comparisons.items():
            lines.append(f'- {name}: mean {item.get("mean","n/a")}; exploratory training-repeat CI {item.get("ci95","n/a")}.')
    else:lines.append('- Stage not executed; no effect estimate available.')
    lines+=['','## Prediction calibration','',
            f'- Common-history Brier scores: {mechanism.get("matched_brier","not available")}.','',
            '## RGB/Qwen visual autonomy','',
            f'- Vision pipeline completed: {vision.get("completed",False)}.',
            f'- Qwen-only policy successes: {vision.get("qwen_policy_successes","not available")}.',
            '- A renderer-trained tile decoder and Qwen-gated hybrid are NOT Qwen-only autonomy or external visual generalization.','',
            '## Upstream PPO reference','',
            f'- Neural protocol completed: {neural.get("completed",False)}.',
            '- Upstream PPO is not observation/budget matched to the symbolic public-map planner. No SOTA claim.','',
            '## Scientific gates','']
    for k,v in gate.items():lines.append(f'- {k}: **{v}**')
    lines+=['','## Author and submission requirements','',
            '- Validate every statistic independently, including effect intervals and failure penalties.',
            '- Reconcile the manuscript V2 research question with these fresh results; retain negative findings.',
            '- Obtain real external visual evaluations before any external autonomy claim.',
            '- Require faithful, observation-matched published baselines before neural superiority claims.',
            '- Complete human author list, contributions, conflicts, funding, licensing, ethics and AI-use declarations.',
            '- Deposit immutable sources, model checkpoints, seeds and raw data with archival identifiers.',
            '- Select the journal and approve final manuscript only after all required evidence and reviewer checks.','']
    Path(path).write_text('\n'.join(lines),encoding='utf8')


def output_inventory(out):
    import hashlib
    root=Path(out)
    hashes={}
    for file in sorted(root.rglob('*')):
        if file.is_file() and file.name not in ('OUTPUT_SHA256.json','MASTER_STATUS028033.json'):
            hashes[file.relative_to(root).as_posix()]=hashlib.sha256(file.read_bytes()).hexdigest()
    (root/'OUTPUT_SHA256.json').write_text(json.dumps(hashes,indent=2)+'\n',encoding='utf8')
    return len(hashes)
