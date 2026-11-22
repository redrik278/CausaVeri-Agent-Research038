# Patch 012 — Targeted literature and novelty audit

**Audit date:** 2026-11-19. **Scope:** targeted initial audit, **not** a systematic/exhaustive literature review or a proof of novelty. Source URLs and verification limits are recorded in `LITERATURE_REGISTRY.json`.

## Most consequential novelty collisions

| Closest prior work | Demonstrated or proposed in the prior literature | Implication for CausaVeri-Agent |
|---|---|---|
| **Causal Dreamer** (Gao et al., *Neurocomputing*, 2025) | Partially observable model-based RL, causal dynamics and counterfactual reasoning, with BabyAI tasks among evaluations. The audit inspected the publisher's abstract/search text, **not** full article. | **Direct collision**. Obtain and study complete paper, task configurations, baselines, code, and evaluation before claiming novelty on BabyAI causal planning. |
| **WM3C** (Wang and Huang, ICLR 2025) | Language-guided composable causal components, unseen-environment generalization, identifiability analysis subject to assumptions. | A broad claim of “language + causal world model + adaptation” is already occupied; a distinct mechanism and stronger experimental evidence are necessary. |
| **CDL** (Wang et al., ICML 2022) | Learns a restricted causal dynamics structure to reduce irrelevant dependencies and improve generalization. | Predictive parent screening alone is not a new causal algorithm; CausaVeri's current screen lacks CDL's identification/theoretical guarantee. |
| **CSR** (Yang et al., ICLR 2025) | Causality-guided adaptation to changes in dynamics and even state space. | Merely adapting to mechanism shift is not novel without a tested differentiator. |
| **FIOC-WM** (Feng et al., NeurIPS 2025) | Interaction-structured, object-centric world models and hierarchical policy learning from pixels. | Modular object interaction + hierarchy are established; compare representation, environment and policy evidence. |
| **CAASL** (Annadani et al., NeurIPS 2024) | Policy for active causal intervention design, including shift generalization. | Active interventions are not by themselves a novel method. |

Other foundational comparisons: BabyAI (ICLR 2019), MiniGrid/MiniWorld (NeurIPS 2023), CausalWorld (ICLR 2021), DreamerV3 (Nature 2025), Reflexion (NeurIPS 2023), and Voyager (TMLR 2024).

## Current contribution classification

| Component | Current evidence | Appropriate scientific label |
|---|---|---|
| Six functional software roles | Patch 006/010 integration exercised | **Engineering integration**; not six independently trained LLM agents |
| Renderer-specific RGB state estimator | Patch 007B and 011B task results | **Constrained vision baseline**, supervised using separate training-state labels; not unrestricted VLM perception |
| Qwen3-VL local visual verifier | Patch 006–007B pilot audits; unavailable in Patch 011 | **Diagnostic prototype**, not reliable perception or autonomous control |
| Learned parent mask | Patch 008 predictive permutation screen | **Predictive dependency screening**, **not** an identified structural causal model |
| Counterfactual prediction | Paired deterministic simulator interventions | **Interventional what-if estimation**, not identified individual counterfactual effects |
| Screened-model action benefit | 008 one-step: zero decision differences; 011/011B: zero aligned action differences | **Not demonstrated**, including corrected door interventions |
| Delayed-door experimental validity | Patch 011B verifier identity preservation and negative-control replay | **Reproducibility and benchmark integrity improvement**, potentially generalizable only if replicated across environments and perturbations |

## Defensible positioning TODAY

> CausaVeri-Agent is a locally executable experimental framework for auditing learned factorized transition models, RGB-derived belief states, and intervention validity in long-horizon instruction-following grid worlds. On the limited corrected benchmark, model screening did not produce action-level benefits over unmasked dynamics, while a simulator-object identity bug was shown to invalidate an earlier intervention benchmark.

This is a **faithful description of engineering/evaluation progress**, not a high-impact method claim. A journal paper centered on causal superiority needs new evidence. An alternate benchmark-integrity methodology paper may be possible only if validity failure modes are generalized beyond a single MiniGrid object-identity issue.

## Proposed distinct hypothesis for Patch 013 (NOT YET VALIDATED)

An *online intervention-aware decision policy* using public visual/action histories and explicit uncertainty about mechanism changes can outperform a capacity-matched noncausal transition policy on **causally discriminative branch-choice tasks** with hidden or modified action mechanisms, at lower sample or intervention cost. The screened and unmasked models must genuinely make different decisions; the evaluation must not manufacture advantage through privileged information or weaker comparison implementations.

## Priority literature action items

1. Obtain the complete *Causal Dreamer* (*Neurocomputing*, 2025) paper; compare BabyAI environments, causal notion, architecture, algorithms, evaluation and publicly available implementation, not merely its abstract.
2. Read WM3C (ICLR 2025), CDL (ICML 2022), CSR (ICLR 2025) and FIOC-WM (NeurIPS 2025) **methods/appendices and code**, not only abstracts.
3. Search additional 2026 publications and preprints immediately before choosing a final novelty claim and just before submission. The registry is a dated snapshot.
4. Decide whether the intended submission is **new causal method**, **generalizable benchmark methodology**, or **systems/evaluation study**. Each requires different controlled evidence.
5. Confirm the exact journal's current quartile **by year and subject category** in Clarivate JCR; the project has not selected or verified a Q1 target.

## Source traceability

All listed publication URLs are in `LITERATURE_REGISTRY.json`; publication pages support the limited summaries above. The publisher page for Causal Dreamer was discoverable via search extracts but blocked full-text inspection. No numerical performance results from these papers have been imported, and no external baseline has been reproduced.
