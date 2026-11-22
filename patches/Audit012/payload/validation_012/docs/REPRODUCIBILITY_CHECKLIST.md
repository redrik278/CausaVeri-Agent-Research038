# Patch 012 — Reproducibility and claim-evidence checklist

Status as of 2026-11-19. `[x]` is supported by the supplied records; `[ ]` is not yet established. This checklist is an **audit**, not a submission acceptance document.

## Evidence and version integrity

- [x] Evidence snapshots from prior uploaded reports/status files included with Patch 012, with SHA-256 fingerprints (`evidence/`).
- [x] MiniGrid 2.5.0, Gymnasium 1.4.0, Python 3.11.9 and NumPy 2.4.6 observed in previous user execution logs; record complete `pip freeze` and wheel hash separately before journal use.
- [x] Patch 011B success: 160/160 valid episodes across 32 task/regime/seed settings and five policies.
- [x] Legacy replacement-based delayed-door data segregated as invalid negative control.
- [x] Screened versus unmasked aligned action differences: zero on corrected Patch 011B pairs.
- [ ] Independent research laboratory replication on another machine or different simulator renderer.
- [ ] Raw per-frame RGB, predicted labels, full per-episode action trajectories and all model checkpoints collected into a version-locked public package.
- [ ] Full source commit hashes, Python dependency lockfile, llama.cpp model checksum and GPU benchmark environment manifest archived.

## Experimental design

- [x] Matched seeds across evaluated policies on 011B.
- [x] Integrity tests of verifier-tracked door identity on corrected delayed-door task.
- [ ] Pre-registered primary hypothesis/effect size, power analysis and acceptance threshold.
- [ ] More independent seeds / multiple training seeds / mechanism families beyond current narrow task settings.
- [ ] Causal-discriminative tasks where screened and unmasked models genuinely choose different actions.
- [ ] Faithful reproduction of one or more strong published baselines; compute budget and training data normalized.
- [ ] Unseen renderers/visual conditions tested without symbolic-state leakage.
- [ ] Mechanism shifts validated with actual behavioral perturbations and no hidden test-time state input.
- [ ] Uncertainty metrics include unsupported/OOD cases with explicit abstention/coverage accounting.
- [ ] All CI and hypothesis tests cluster/pair by independently randomized environment units rather than treating policy-repeated runs as independent.

## Claim calibration

- [x] No identified SCM claim.
- [x] No improved causal-planning claim.
- [x] No claim that renderer-template RGB accuracy equals foundation-VLM performance.
- [x] No claim that six software roles equal six independent multimodal language models.
- [x] No use of invalid prior delayed-door 0% result as a valid policy failure measurement.
- [ ] Evidence of a new, nontrivial scientific mechanism versus the closest published approaches.
- [ ] Full-text review of the 2025 Causal Dreamer paper on BabyAI and WM3C methods/appendices.

## Publication and ethics

- [ ] Define manuscript authors, contributions, license status, model/data terms and declarations of conflicts/funding.
- [ ] Choose a journal and verify actual **year/category-specific** JCR quartile on an authoritative Clarivate platform.
- [ ] Follow selected journal's manuscript structure, figures, table formats, research-integrity policies and data-sharing requirements.
- [ ] Independently verify all citations and references before submission; this is a dated selective literature scan.
- [ ] Public artifact README includes exact run commands, hardware, dataset partitioning, statistical scripts and expected outputs.
- [ ] All tables regenerate from raw traces and test-split records using code, not hand-edited numbers.

## Current gate

**NOT READY FOR Q1 SUBMISSION.** The highest-priority blockers are missing causal-planning decision advantage, missing close-published-baseline reproduction, and insufficient external validity. Completing an installer or manuscript draft does not satisfy those gates.
