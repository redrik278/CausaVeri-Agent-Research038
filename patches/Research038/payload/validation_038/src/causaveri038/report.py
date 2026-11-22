"""Final evidence freeze: reproducible data package, figures, explicit claim matrix.

The output is a *research dossier*, not manuscript prose or journal submission.
"""
from pathlib import Path
from html import escape
from collections import Counter
import csv
from .evidence import store,sha

OUTPUTS=('MASTER038_STATUS.json','MASTER038_REPORT.md','FINAL_EVIDENCE_FREEZE.md',
         'CLAIM_MATRIX038.csv','PAPER_EVIDENCE_MAP038.md','AGENTIC_THREE_USE_HANDOFF.md',
         'REPRODUCIBILITY038.json','FIGURE038_COSTS.svg')

def safe_claims(stages):
    if not stages.get('native_replication',{}).get('completed'):return 'New locked native evidence not established.'
    if not stages.get('external',{}).get('independent_sources_verified'):
        return 'External-camera generalization not established; independent provenance not verified.'
    return 'External data supplied but independently validated provenance not established.'

def _claim_rows(status):
    g=status.get('scientific_gates',{})
    native=status['stages'].get('native_replication',{})
    visual=status['stages'].get('official_qwen',{})
    ext=status['stages'].get('external',{})
    causal=status['stages'].get('causal_fingerprints',{})
    def item(name,state,evidence,caveat):return {'claim':name,'state':state,'evidence':evidence,'limitations':caveat}
    yes=lambda x:'SUPPORTED_ON_LOCKED_INTERNAL_BENCHMARK' if x else 'NOT_ESTABLISHED'
    return [
        item('Online mixture vs generic42',yes(g.get('better_than_generic42_repeat_CI')),'native/NATIVE038_STATUS.json; evidence/PRIOR037_ROBUSTNESS038.json',
             'Parameter-count matched only; custom rules, known map, exploratory repeat intervals, multiple comparisons'),
        item('Online mixture vs heuristic',yes(g.get('better_than_simple_heuristic_repeat_CI')),'native/NATIVE038_STATUS.json',
             'Success penalties may dominate; consult penalty sweep and leave-family-out'),
        item('Online mixture vs frozen',yes(g.get('better_than_frozen_repeat_CI')),'native/NATIVE038_STATUS.json',
             'Frozen policy failures incur declared penalty'),
        item('Controlled intervention responses','SUPPORTED_ENGINEERED_PHYSICS' if causal.get('completed') else 'NOT_EVALUATED',
             'causal/CAUSAL038_STATUS.json','Not full SCM discovery or independent design'),
        item('Unknown SCM identification','NOT_ESTABLISHED','causal/CAUSAL038_STATUS.json',
             'Closed-set interventional fingerprints cannot identify a general SCM'),
        item('Qwen-only RGB navigation', 'LIMITED_SUCCESS' if visual.get('qwen_only_successes',0)>0 else 'NOT_ESTABLISHED',
             'visual/VISUAL038_STATUS.json','Official MiniGrid RGB simulation; check per-task counts and long-horizon failures'),
        item('Independent external camera generalization','NOT_ESTABLISHED',
             'external/EXTERNAL035_STATUS.json','Requires independent real camera labels and human provenance confirmation'),
        item('Independently authored causal-mechanism tests','NOT_ESTABLISHED',
             'native/LOCKED_PROTOCOL038.json','Farama tasks are official navigation benchmarks, not new causal gate-rule definitions'),
        item('Fair published PPO comparison','NOT_ESTABLISHED','fairness/FAIRNESS037_STATUS.json',
             'Previous PPO information access and training budgets unmatched'),
        item('Full six-role agentic autonomy','NOT_ESTABLISHED','visual/VISUAL038_STATUS.json',
             'Prior role-level integration != end-to-end autonomous success on independent tasks'),
    ]

def _svg_costs(native):
    policies=native.get('policy_summary',{})
    order=('guarded','generic42','neural42','frozen42','heuristic')
    vals=[float(policies[k]['mean_actions']) for k in order if k in policies]
    if not vals:return '<svg xmlns="http://www.w3.org/2000/svg" width="660" height="100"><text x="15" y="55">Native results unavailable</text></svg>'
    largest=max(vals)*1.10
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="390" viewBox="0 0 720 390">',
           '<rect width="720" height="390" fill="white"/>',
           '<text x="28" y="35" font-size="19" font-family="Arial" font-weight="bold">Locked Research 038: mean native steps</text>',
           '<text x="28" y="58" font-size="12" font-family="Arial">Success rates differ; see penalized-cost sensitivity separately.</text>']
    for i,k in enumerate(order):
        if k not in policies:continue
        y=85+i*57;v=float(policies[k]['mean_actions'])
        w=v/largest*420
        parts.extend([f'<text x="28" y="{y+20}" font-family="Arial" font-size="14">{escape(k)}</text>',
           f'<rect x="178" y="{y+4}" width="{w:.1f}" height="24" fill="#254d6f"/>',
           f'<text x="{182+w:.1f}" y="{y+21}" font-family="Arial" font-size="13">{v:.2f}</text>'])
    parts.append('</svg>')
    return '\n'.join(parts)

def freeze(root,status):
    out=Path(root);out.mkdir(parents=True,exist_ok=True)
    rows=_claim_rows(status)
    with (out/'CLAIM_MATRIX038.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=['claim','state','evidence','limitations']);w.writeheader();w.writerows(rows)
    (out/'FIGURE038_COSTS.svg').write_text(_svg_costs(status['stages'].get('native_replication',{})),encoding='utf8')
    st=status['stages'];g=status['scientific_gates']
    report=['# Research 038 — final evidence-locked technical dossier','',
      '**Execution:** '+('COMPLETE' if status['execution_complete'] else 'INCOMPLETE'),
      '**Scope:** final experiments and reproducibility audit only; no manuscript is written.',
      '**All original claims:** '+('SUPPORTED' if g.get('full_original_objectives_supported') else 'NOT ESTABLISHED'),
      '', '## Stage status','', '| Stage | Completed | State / blocker |','|---|---|---|']
    for name,row in st.items():
        reason=str(row.get('blocker',row.get('state','See stage status'))).replace('|','/').replace('\n',' ')[:190]
        report.append(f'| {name} | {row.get("completed",False)} | {reason} |')
    report+=['','## Scientific gates','']
    for k,v in g.items():report.append(f'- {k}: **{v}**')
    report+=['','## Provenance and interpretation','',
      '- Native replication uses **new locked seeds** but the **same four developer-designed gate-rule families** as Research 037. Do not call this independent rule-design generalization.',
      '- Fairness against generic and neural predictors is matching 42 learned scalar counts and public training feedback; **not** matching model expressiveness or compute.',
      '- The template planning experiments have a **known public map and start pose**; Qwen RGB action experiments do not supply that information to Qwen.',
      '- The official Farama navigation tasks test a separate visual-navigation interface, not the causal gate-controller on outside-authored mechanism definitions.',
      '- The intervention fingerprints characterize known engineered conditions. They do not discover an unrestricted structural causal graph.',
      '- Existing PPO checkpoints remain observationally and computationally unmatched. This is a documented limit, not an omitted success.',
      '- Missing independently annotated real camera images and externally authored gate rules cannot be replaced with rendered MiniGrid imagery.',
      '- Five training repeats yield exploratory uncertainty; see exact repeat-sign and multiple-comparison results.',
      '- Pre/post-selection is material: experiments 034–037 informed these protocols; no claim of independent preregistration.',
      '', '## Final research policy','',
      'Do not conduct further experiments under this freeze. For manuscript writing, **narrow the contribution to supported internal results** or identify unsupported objectives as limitations and future work.']
    (out/'MASTER038_REPORT.md').write_text('\n'.join(report)+'\n',encoding='utf8')
    freeze_lines=['# Research 038 — End-of-experiments evidence freeze','',
       'The user has designated this run as the **last experimental campaign**.',
       'The scientific conclusions may be negative. Preserve all records and do not continue hypothesis-tuning on this test set.',
       'After collecting these outputs, proceed to the three agentic-AI use cases, then manuscript writing without new experiments.',
       'This is an **evidence freeze**, not journal acceptance or a declaration that every original claim is proved.',
       '', '## Every claimed result is traceable','',
       'Use `CLAIM_MATRIX038.csv`, `MASTER038_STATUS.json`, stage CSV files, statistical sensitivity outputs and `REPRODUCIBILITY038.json`.',
       '', '## Hard limitations that remain even after successful computation','',
       safe_claims(st),
       '- A published PPO baseline with equal observation access and learning budget has not been executed.',
       '- A full SCM learned from an unknown system has not been identified.',
       '- No independent outside-authored gate-rule benchmark was acquired.',
       '', '## No further experiment policy','',
       'A paper can still describe valid findings under narrower claims. Do not present absent benchmarks as completed or generate performance values.']
    (out/'FINAL_EVIDENCE_FREEZE.md').write_text('\n'.join(freeze_lines)+'\n',encoding='utf8')
    map_lines=['# Research 038 — manuscript evidence map (not manuscript text)','',
       '| Paper component | Evidence source | Caution |','|---|---|---|',
       '| Research question and design | `PROTOCOL038.json`, old 037 protocol, locked seed plan | Several prior experiments informed design |',
       '| Mechanism-aware planner | `native/NATIVE038_EPISODES.csv` + `native/NATIVE038_STATUS.json` | Developer rules; known public route map |',
       '| Strong generic and neural baselines | `native/NATIVE038_ROBUSTNESS.json`, `evidence/PRIOR037_ROBUSTNESS038.json` | Only parameter-count matched; no fair published PPO |',
       '| Intervention effects | `causal/INTERVENTION_FINGERPRINTS038.csv` | Engineered and closed-set |',
       '| RGB-only Qwen | `visual/VISUAL038_EPISODES.csv`, trajectories | Small sample; real camera untested |',
       '| Generalization and limitations | `external/EXTERNAL035_STATUS.json`, `fairness/FAIRNESS037_STATUS.json` | Missing source provenance/compute parity |',
       '| Figures | `FIGURE038_COSTS.svg`, CSV records | Raw action means not failure-penalized costs |',
       '| Statistics | repeat-cluster bootstrap, exact sign flip, Holm, penalty sweep | Exploratory, multiple comparators |',
       '| Reproducibility | `REPRODUCIBILITY038.json` | Source checksums do not validate outside data |',
       '', '**Next phase:** three user-selected agentic-AI use cases. **After that:** manuscript writing, with scope and venue chosen from actual evidence.']
    (out/'PAPER_EVIDENCE_MAP038.md').write_text('\n'.join(map_lines)+'\n',encoding='utf8')
    handoff=['# Three agentic-AI use cases — post-research handoff','',
       'The research freeze is complete when Research 038 results have been collected.',
       'Next, implement the **three specific agentic-AI use cases selected by the user**. Their definitions have not been supplied in the present request; do not invent them.',
       'For each: define inputs, actions, permissions, human oversight, failure recovery, safety boundaries, demonstration acceptance checks and traceability.',
       'Treat the use-case builds as **product engineering/demonstration**, not new scientific validation experiments.',
       'After three use cases, write the manuscript from the frozen evidence. Manuscript creation was deliberately out of scope for this package.']
    (out/'AGENTIC_THREE_USE_HANDOFF.md').write_text('\n'.join(handoff)+'\n',encoding='utf8')
    files=[]
    for p in sorted(out.rglob('*')):
        if p.is_file() and p.name not in ('REPRODUCIBILITY038.json','MASTER038_STATUS.json'):
            files.append({'path':p.relative_to(out).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size})
    manifest={'state':'EVIDENCE_FROZEN','source_run_id':status['run_id'],
       'file_count':len(files),'file_hashes':files,
       'status_not_in_self_hash_list':True,
       'archive_checksum_tool':'SHA-256',
       'no_claim_external_provenance_verified':True,
       'no_manuscript_output':True}
    store(out/'REPRODUCIBILITY038.json',manifest)
    return {'completed':True,'evidence_freeze_generated':True,'file_count':len(files),
       'manuscript_written':False,'requires_external_human_provenance_review':True}
