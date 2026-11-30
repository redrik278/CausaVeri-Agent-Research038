# CausaVeri-Agent — scientific finalization and release candidate

**Disposition:** archive analysis complete; release candidate staged locally; no remote change, no new simulator episode, no manuscript edit. Full-text verification and matched end-to-end SOTA reproduction remain open. Publication permissions must be confirmed before pushing. This analysis is post-hoc except where explicitly following the locked strengthening protocol.

## Integrity and units

Three user result ZIPs were checked for CRC integrity. Seven strengthening code/protocol hashes, 280 checkpoint files against exported episode/trace values, all 400 training-frame hashes and labels, matched arms, seed separation across new stages, old episode uniqueness and trace counts were checked. The eight original native files match the repaired archive byte-for-byte. The frozen archive inside the strengthening results exactly matches the earlier repaired archive. All 14 figure asset hashes match the unchanged final Overleaf ZIP (checked separately; figures and manuscript are not part of this proposed public overlay). The two campaigns contain 7,760 episodes and 167,354 prediction/probe records; 74,670 retrospective scores on 4,978 archived observations are not additional episodes. New reliability, visual and external stages contain 120, 40 and 120 matched seeds respectively; the five inherited training models are held fixed. The 1,440 official episodes are not custom-native-verifier trials.

## Failure analysis

Under alternating forecast inversion, 30/120 reliability-aware trials succeed, vs 37/120 adaptive/fixed, 32/120 Hedge, 30/120 Fixed-share. All 30 pulse-hold seeds succeed for all arms; cooldown-hazard fails for all 30 seeds in every arm. Reliability-aware additionally fails all 30 cross-probe and all 30 two-cause trials; adaptive succeeds on 2 and 5 respectively. Mean toggles exceed 107 for the three failed reliability-aware family groups, while mean route switches are zero. These are descriptive indicators of repetitive failed intervention behavior, not proof of the causal reason for failure. The model updates weights after feedback and can lag rapidly changing conditions; the observed trajectories and interface-specific corruption do not isolate lag as a causal mechanism. Persistent-corruption performance is better than fixed/adaptive but worse than Hedge. Do not select a new policy after inspecting these results and report its superiority as confirmatory without a new held-out experiment.

## Paired statistical findings

Native endpoint is penalized cost (actions + 220 per failure). Difference = reference minus comparator; negative favors reference. Official endpoint = comparator success minus reference success, so negative also favors reference. Ten thousand stratified seed bootstrap resamples and 20,000 sign flips (plus-one correction) were recalculated and matched archived values for all 30 comparisons. The original two switching primary contrasts retain their own Holm family; stage-wide adjusted values are separate. The intervals are marginal 95% percentile intervals, not simultaneous intervals; sign-flip inference assumes symmetry, and generalization across newly trained models is untested. Supplementary paired standardized dz is descriptive and undefined for zero-variance contrasts, with raw paired differences primary.

| Contrast | Delta | 95% CI | Holm p |
|---|---:|---|---:|
| Reliability vs fixed, switching (primary) | +17.342 | [7.375, 29.667] | 0.03150 |
| Reliability vs original adaptive, switching (primary) | +17.342 | [7.375, 29.667] | 0.03150 |
| Reliability vs fixed/adaptive, persistent (exploratory, each) | -12.850 | [-22.375, -5.408] | 0.00060 |
| Reliability vs Hedge, persistent (exploratory) | +7.500 | [0.450, 14.717] | 0.02340 |
| Joint learned vs symbolic, native noise/occlusion (each) | -3.050 | [-4.225, -1.875] | 0.00045 |
| Joint learned vs joint template, native noise | -1.200 | [-1.675, -0.725] | 0.00045 |
| Joint learned vs joint template, native occlusion | -0.625 | [-0.875, -0.375] | 0.00090 |
| Joint learned vs RGB learned, native (all conditions) | 0.000 | [0, 0] | 1.0 |

The primary hypothesis is not supported; direction is significantly unfavorable. The earlier retrospective common-feedback Brier improvements do not establish improved planning. Native policy-dependent Brier rows are descriptive, not identical-observation comparisons across policies. External success contrasts do not survive multiplicity correction; do not infer equality from nonsignificance.

## Visual complementarity and diversity

The 400 native training frames are 12 distinct full-frame hashes (6 per class); the actual 16x16 clean front-tile crops contain only 2 distinct patterns, one per label. Augmentation creates 1,200 training examples, not 1,200 independent visual exemplars. External raw full-frame hashes: 37 distinct, no exact full-image overlap with training. This does not establish novelty of the classifier input crop; external pixels were not saved. Training data are simulator-generated, with deterministic renders and controlled image perturbations. Learned perception is a small pixel classifier, not a VLM.

In native joint-learned traces, noise and occlusion each have 137 RGB-only observations and zero symbolic-only observations. In official occlusion traces, 71 RGB-only, 2 symbolic-only, 167 both-available, 1 neither, no conflicts or accepted incorrect feedback. Joint vs RGB-only both succeed on all 360 official trials and use identical total actions within each condition; both accept 240 observations per condition, with 241 vs 243 probes under occlusion (99.59% vs 98.77% coverage). The evidence supports complementary observation recovery but not a closed-loop benefit over learned RGB alone. Zero observed conflict is not evidence of performance on contradictory observations. Trace counts are policy-dependent, not interchangeable independent samples. Official navigation uses a shared privileged map; transfer is a feedback component result, not autonomous end-to-end performance.

## Manuscript and release gates

- PASS: counts, integrity, new failure tables, complementarity, reproducible statistics, local release staging.
- PARTIAL: contemporary qualitative comparison, 40-key citation worklist and eight new source checks; full-text verification incomplete because of access and review scope. Retain unresolved source flags.
- NEEDS EVIDENCE: matched end-to-end published SOTA, robust performance under alternating corruption, additional closed-loop benefit over learned RGB alone, truly diverse sensor data, physical validation. These are not solved by analysis.
- BLOCKED FOR PUBLICATION: author/rights approval, code/data licensing and secret review, remote branch/tag state, DOI issuance. Do not imply DOI or release exists. Manuscript update is a subsequent phase and must cite an actually published immutable release, not this candidate.
