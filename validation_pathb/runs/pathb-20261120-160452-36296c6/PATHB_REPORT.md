# CausaVeri-Agent — Consolidated Path B research report

- Run ID: `pathb-20261120-160452-36296c6`
- Software execution complete: **True**.
- **General causal/multimodal superiority: NOT demonstrated by execution alone.**

| Track | Completed | Primary limitation |
|---|---|---|
| historical_audit | True | Raw paired-statistical consistency, not new data |
| mechanisms | True | Known public layout; eight-parameter structural inductive bias; held-out native mechanisms |
| vision | True | Raw Qwen vs supervised fixed-renderer RGB; no external visual domain |
| neural | True | Official upstream PPO, unequal observations and interaction budgets |

## Predeclared scientific gates

- heldout_better_than_generic: **False**
- online_better_than_frozen: **True**
- negative_control_passed: **True**
- qwen_rgb_autonomous_success_observed: **False**
- qwen_rgb_autonomy_generalizes: **False**
- upstream_ppo_multiseed_executed: **True**
- observation_and_training_budget_fully_matched: **False**
- published_babyai_1_1_score_replication: **False**
- identified_structural_causal_model: **False**

## Interpretation

This single package evaluates multiple research requirements, but **cannot guarantee a discovery**.
A positive action difference is not proof of causality. A renderer-specific sprite decoder is not Qwen autonomy.
Upstream PPO is run with different observation/training budgets and does not by itself constitute a matched published BabyAI neural baseline.
The legacy stronger claim remains unsupported unless further genuinely independent evidence closes these gaps.
All prior unsuccessful and negative results are preserved; manuscript V2 is unchanged.

## Output folders

- `audit/`, `mechanisms/`, `vision/`, `neural/` (when requested), each with own status/report and raw records.
- `PROTOCOL_PATHB.json` fixes settings before outcomes; `PATHB_STATUS.json` is machine-readable.
