# CausaVeri-Agent: Local Multimodal Agentic Planning — Validation Supplement

**STATUS: INVESTIGATIVE DRAFT. DO NOT SUBMIT WITHOUT EXPERT REVIEW.**

## Abstract (data-grounded working draft)
We report a local multimodal agent prototype and a set of separate validation experiments. The experiments include a synthetic KeyDoor environment with episode-disjoint training, calibration, and testing; explicit held-out mechanical disturbances; a predictive-dependency-screen-masked dynamics ensemble versus a matched unmasked ensemble; a synthetic closed-loop policy ablation; and an external BabyAI/MiniGrid diagnostic with local vision-language model control. The masked graph is not independently identified, and the tested external policy does not include the transferred causal world model. Results must therefore be interpreted as diagnostic rather than proof of causal reasoning improvements.

## 1. Experimental protocol
Train synthetic episode seeds [11000, 11059]; calibration [21000, 21021]; test [31000, 31029]; mechanism-shift [41000, 41029].
The synthetic world-model receives privileged offline simulator states. Online synthetic policies consume RGB-derived beliefs with optional live VLM verification; external BabyAI policies use genuine partial RGB observations and task instructions. Never combine these result groups into a single multimodal advantage claim.

## 2. Synthetic dynamics results
| Model | Test condition | MSE | Episode-level joint coverage |
|---|---|---:|---:|
| causal_screen_masked | iid_heldout | 0.00607 | 1.000 |
| causal_screen_masked | jam_heldout | 0.00893 | 1.000 |
| matched_unmasked | iid_heldout | 0.00155 | 1.000 |
| matched_unmasked | jam_heldout | 0.00389 | 1.000 |

The masked model uses permutation-based predictive feature screening on training transitions only. It is not a uniquely identified structural causal model. Performance on the jam-shift is measured using held-out seeds and a declared changed unlock mechanism.

## 3. Closed-loop policy comparisons (synthetic)
| Condition | n | Success | Mean steps |
|---|---:|---:|---:|
| normal:direct | 24 | 1.000 | 10.00 |
| normal:masked_full | 24 | 1.000 | 10.00 |
| normal:unmasked_dynamics | 24 | 1.000 | 10.00 |
| normal:no_memory | 24 | 1.000 | 10.00 |
| normal:no_uncertainty | 24 | 1.000 | 10.00 |
| jam:direct | 24 | 1.000 | 10.46 |
| jam:masked_full | 24 | 1.000 | 10.46 |
| jam:unmasked_dynamics | 24 | 1.000 | 10.46 |
| jam:no_memory | 24 | 1.000 | 10.46 |
| jam:no_uncertainty | 24 | 1.000 | 10.46 |

The direct policy contains hand-coded grid topology. Results are NOT an unbiased comparison with general published planning agents. Memory is shared by mode within the test sequence and may create adaptation effects; the benefit must be investigated in a separate train/test experience transfer protocol.

## 4. External benchmark diagnostic
| Policy | n | Success | Mean steps |
|---|---:|---:|---:|
| random | 6 | 0.000 | 35.00 |
| vlm_direct | 6 | 0.000 | 35.00 |
| vlm_heuristic_verifier | 6 | 0.000 | 35.00 |

External environments: ['BabyAI-GoToRedBallGrey-v0', 'BabyAI-Unlock-v0', 'BabyAI-UnlockPickup-v0']. Policies are random, direct VLM, and VLM with a simple stagnation heuristic. **The original CausaVeri causal model, BICEP formulation and six-agent controller have not been transferred and evaluated end-to-end on BabyAI**, so the external diagnostic cannot substantiate those claims.

## 5. Scientific limitations and submission gates
- Ensemble world models are tree predictors on privileged synthetic states; intervention screening alone is not causal identification.
- Even paired bootstrap intervals do not resolve cross-dataset transfer or mechanism identifiability.
- The external environment is a diagnostic, not a validation of the FULL CausaVeri planner.
- The VLM pilot must be expanded and the model's contribution separated from reference RGB safeguards.
- Strong published methods (e.g. PETS, DreamerV3) were cited as prior work, NOT implemented here as matched baselines.
- A systematic novelty review and credible independent structural interventions remain open.
- Manuscript acceptance, rank and publication status are not guaranteed.

## 6. Reproducibility
All numeric outputs: `../dynamics`, `../synthetic`, and `../external`. Each episode retains seed and mode. See `VALIDATION_STATUS.json` for exact completed gates and blockers.

## 7. Verified literature starting points
See `LITERATURE_STARTER.md`. This is a reading list, not a completed systematic survey.
