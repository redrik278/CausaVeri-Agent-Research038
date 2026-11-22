# CausaVeri-Agent: Auditing Intervention-Aware Predictive Models for RGB-Grounded Instruction-Following Agents

**Status: EVIDENCE-BOUNDED WORKING DRAFT — NOT READY FOR JOURNAL SUBMISSION**  
**Version:** Patch 012 / 2026-11-19  
**Authors, affiliations, acknowledgments and funding:** [TO BE SUPPLIED BY AUTHORS]  
**Intended journal:** [UNSELECTED; verify JCR quartile and author instructions]

## Abstract — preliminary, accurately scoped

Causal world models are a promising approach to robustness under changing environment dynamics, but improved one-step predictions do not necessarily result in better long-horizon decisions. We present an exploratory reproducibility study of **CausaVeri-Agent**, a locally executable six-role framework for instruction-following in MiniGrid/BabyAI. The implementation combines a supervised, renderer-specific RGB tile estimator, persistent spatial and inventory memory, hierarchical planning, a learned outcome model, and public-observation-based verification. We compare intervention-conditioned **predictive parent-screened** ensembles with matched unmasked transition ensembles and planning controls. Across three repeats of a controlled MiniGrid dynamics study, mean macro Brier scores for parent-screened and unmasked models were respectively 0.00143 and 0.00154 on independent-distribution tests, 0.02634 and 0.02599 on held-out context combinations, and 0.04107 and 0.04142 under a custom mechanism change; the screened model did **not** improve generalization consistently. A task-level audit exposed a critical validity issue: an earlier delayed-door intervention replaced simulator door objects referenced by BabyAI mission verifiers. After preserving object identity, all five controllers completed their eight matched-seed runs in each of four task/regime conditions (160 valid paired-policy episodes), but screened and unmasked policies made **zero** aligned action differences across 32 matched pairs. We conclude that this platform currently supports controlled evaluation and validity auditing, **not** the stronger claims of causal identification, reliable VLM-driven control, or improved causal planning. We outline an intervention-discriminative experiment required to test those claims.

**Keywords:** model-based reinforcement learning; intervention validity; BabyAI; MiniGrid; counterfactual prediction; RGB grounding; reproducibility; uncertainty calibration.

## 1. Introduction

Long-horizon agents must plan with partial observations, track inventory and prerequisites, and recover when an action fails. Learning an environment model may permit anticipation of outcomes, but a causal explanation and a decision improvement are separate scientific claims. Prior work has already investigated sparse causal dynamics models [cdl2022], language-guided composable causal models [wm3c2025], causal adaptation [csr2025], and causal models for partially observable environments including BabyAI [causaldreamer2025]. World-model planning and embodied language-agent feedback are established more broadly [dreamerv3_2025, reflexion2023, voyager2024]. The present study therefore does not assert novelty for using a causal graph, a multimodal interface, or multiple named agent roles alone.

The motivating questions are:

- **RQ1 — Predictive generalization.** Does a screened predictive dependency model improve held-out action-outcome prediction against a capacity-matched unmasked transition model?
- **RQ2 — Decision consequence.** Do any model differences alter action choices or improve long-horizon task outcomes?
- **RQ3 — Intervention validity.** Can intervention implementations modify task mechanics while preserving the simulator's task-verifier semantics?
- **RQ4 — Perception provenance.** Which observed successes require symbolic inputs, RGB template supervision, or an operating multimodal LLM?

**Current answer to RQ1:** mixed; the screened model is not consistently superior. **RQ2:** no observed screened/unmasked action differences on the corrected task benchmark. **RQ3:** replacement-based delay was invalid; an identity-preserving modification passes tested integrity checks. **RQ4:** RGB-decoder policies work on the fixed renderer, but Qwen3-VL did not control these task policies.

## 2. Prior work and research gap

MiniGrid and BabyAI are established goal-directed environments and language-conditioning testbeds [babyai2019, minigrid2023]. Intervention and transfer benchmarks are not new [causalworld2021]. CDL explicitly models restricted causal dynamics [cdl2022]; WM3C investigates compositional causal components with language and identification assumptions [wm3c2025]; CSR addresses adaptation to changes in the dynamics and even state space [csr2025]. The 2025 *Neurocomputing* Causal Dreamer work is particularly close to the present question because its published abstract discusses partially observed causal dynamics, counterfactual operations and BabyAI. Only the publisher search extract, **not full-text methods**, was reviewed here. An exhaustive overlap assessment is therefore still open.

Unlike a new causal discovery algorithm, the present CausaVeri implementation is a **systems and evaluation testbed**. The potential new scientific contribution would have to be an empirically supported and precisely defined decision-level intervention-adaptation mechanism. That mechanism is **not demonstrated in the current version**.

## 3. Framework and methodology

### 3.1 Six functional roles

The implementation instantiates six named software roles: **perception**, **spatial memory**, **learned dynamics**, **counterfactual-risk planning**, **verification**, and **coordination**. These are modular functions orchestrated in one local controller; they are *not* six independently trained multimodal large-language-model agents. The terminology “counterfactual-risk planning” refers to a hierarchical controller using short-horizon estimated outcomes and feedback, **not** a learned multistep structural causal simulator.

### 3.2 Observations and state tracking

The symbolic baseline reads MiniGrid's public partial symbolic observations. In the RGB arm, a separately trained, template-based decoder converts the fixed simulator-rendered local RGB observation to a tile representation. It was trained with symbolic labels on disjoint training seeds; evaluation decisions use rendered RGB, task description, and action history. It is not a broadly generalizing learned visual foundation model. An external Qwen3-VL component was tested in earlier small visual-grounding pilots, but its classification accuracy was insufficient to justify using it as the decision oracle. In Patch 011 the local Qwen server was unavailable; **no Qwen results are included in that task benchmark**.

### 3.3 Predictive outcome models

Patch 008 collected controlled action outcomes from *MiniGrid-Empty-6x6-v0*, perturbing local context variables (front object type, door state, carried object and action) while separating training, structure selection, calibration, testing and held-out conditions by random seeds. A parent screen used permutation-based predictive relevance; factorized bootstrap tree ensembles were fit using either selected or all candidate inputs. The learned structure is an **association/predictive-dependency screen under the sampling protocol**, not proof that a causally identified DAG or stochastic structural equations have been recovered. The unmasked comparator used matched model capacity and training instances.

### 3.4 Planning and feedback

The hierarchical planner maps observed tiles, navigates to task prerequisites, and maintains an inventory-aware policy. A cached learned outcome estimator can alter local traversal costs or provide probabilities, while verification compares consecutive publicly observed states. It does not perform arbitrary optimal full-horizon rollouts over a learned SCM. Controlled action-outcome pairs in Patch 008 estimate differences between candidate actions in a simulator, not identified unit-level stochastic counterfactuals.

### 3.5 Identity-preserving intervention protocol

An initial delayed-door experiment incorrectly substituted new `Door` instances into MiniGrid's grid after reset. BabyAI's `OpenInstr.verify_action` checks that the door opened by the agent is the very same object held by the instruction verifier. The substitution therefore broke verifier semantics and could cause failure even when the apparent door opened. Patch 011B instead delays the `toggle()` method of the **existing door instance** for two attempts, preserving the verifier's reference. The old approach was replayed only as a negative control and is excluded from valid success-rate comparisons. Synthetic delay is a custom intervention and not native BabyAI physics.

## 4. Experiments

### 4.1 Controlled intervention prediction study (Patch 008)

Three independent repeats were run, each with separate calibration (200), IID test (300), held-out context (180), and custom shifted mechanism (180) examples. The primary reported predictive metric is the **macro-average Brier score** across moved, pickup, drop and toggle outcome indicators. Lower is better. The table reports arithmetic means of the per-repeat macro results; no pooled confidence interval or significance assertion is derived from just three repeats.

| Split | Screened macro Brier ↓ | Matched unmasked macro Brier ↓ | Difference: unmasked−screened |
|---|---:|---:|---:|
| Calibration | 0.00103 | 0.00124 | +0.00021 |
| IID test | 0.00143 | 0.00154 | +0.00010 |
| Held-out intervention combinations | 0.02634 | 0.02599 | -0.00035 |
| Modified jammed-door mechanism | 0.04107 | 0.04142 | +0.00036 |

In 270 one-step task-selection cases across three repeats, both models selected identical actions. For 70 deterministic simulator action-pair queries per repeat, the screened prediction error was slightly larger or equal to that of the unmasked model. The weaker performance on held-out combinations is a warning against claiming a causal-transfer advantage.

### 4.2 Long-horizon navigation and role integration (Patches 009B–011)

Earlier task experiments on GoToRedBallGrey, Unlock and UnlockPickup demonstrated task-completing symbolic and RGB template-based policies. Some experiments used a delayed-door substitution that **must be discarded for task-success inference**. The Patch 011 eight-seed comparison for normal environments remains exploratory; no Qwen model controlled those policies. Predictions marked out of support were excluded from some calibration summaries, limiting interpretation of apparent confidence estimates.

### 4.3 Corrected delayed-door evaluation (Patch 011B)

The final corrected benchmark used eight matched seeds for two BabyAI tasks and two conditions, with five policies on the same episode seeds. This yields **32 unique task/regime/seed settings**, each reused by five policies (160 policy episodes); treating the 160 runs as statistically independent would be incorrect.

| Task | Regime | RGB baseline success | Screened-model success | Unmasked-model success | Screened mean steps |
|---|---|---:|---:|---:|---:|
| Unlock | Normal | 8/8 | 8/8 | 8/8 | 63.75 |
| Unlock | Identity-preserving delay | 8/8 | 8/8 | 8/8 | 72.00 |
| UnlockPickup | Normal | 8/8 | 8/8 | 8/8 | 17.00 |
| UnlockPickup | Identity-preserving delay | 8/8 | 8/8 | 8/8 | 19.00 |

Symbolic baselines also succeeded on all evaluated cases. Screened and unmasked dynamics policies differed in **0 aligned actions across 32 paired task-condition-seed episodes**. The corrected intervention caused **0 verifier-identity violations**. Two legacy replay episodes with replaced doors had missing verifier references and failed, supporting the diagnosis of the previous benchmark artifact. Performance is thus comparable across model arms, not causally improved.

## 5. Discussion

The principal methodological lesson is that **a simulator intervention must preserve the semantics of the measured task**. Replacement of objects may create a performance artifact unrelated to planning ability; integrity checks must therefore include mission-verifier references, successful object state transitions and a separation of diagnostic negative controls from valid benchmarks. This study documents one such failure and repair; it does not establish prevalence across simulators.

The principal *negative* scientific result is that improved or altered one-step predictive probabilities did not translate into different actions under the tested hierarchical policy. Possible explanations include non-discriminative task choice points, policy bottlenecks, already-sufficient symbolic heuristics, weak uncertainty estimates and distribution mismatch. These are hypotheses, **not experimentally established explanations**.

The RGB-decoder path illustrates that accurate simulator-specific state extraction can be sufficient for navigation; it does not make the full method a VLM-driven agent. Its strong performance may be sensitive to textures, lighting, sprites and simulator changes not evaluated here.

## 6. Limitations and validity threats

1. **No identified SCM:** selected predictive parents do not guarantee causal identification or a valid structural counterfactual semantics.
2. **No causal action advantage:** screened and unmasked models consistently chose the same actions in reported aligned comparisons.
3. **Observation mismatch:** symbolic baselines versus RGB template decoders are different modalities; only screened versus unmasked uses the same RGB input pathway and matched model family.
4. **Finite benchmark diversity:** 8 seeds × 4 corrected settings; multiple policy runs are paired and not independent.
5. **VLM not in the control loop:** Qwen3-VL reliability and server availability prevent drawing conclusions about image-only LLM decision-making.
6. **Uncertainty calibration limitations:** out-of-support predictions are often omitted from Brier reporting; bootstrap ensemble spread alone is not a coverage certificate.
7. **Simulator specificity:** custom local mechanism changes and texture templates do not imply real-world robustness.
8. **Prior art review incomplete:** the full 2025 Causal Dreamer article and reproducible source baselines have not been audited in detail.
9. **No pre-registered hypothesis, power calculation or external method reproduction** yet.

## 7. Prospective study (not part of current results)

A new, preregistered experiment should create decision points where two routes have different action-failure mechanisms, with balanced nuisance color correlations, held-out mechanisms and no test-time privileged state. Compare an online adaptation-aware causal policy against a capacity-matched unmasked policy, random-mask model, RGB heuristic, and a privileged oracle **only as an upper bound**. Evaluate paired success, steps, intervention/sample cost, action disagreement, adaptation regret, Brier/coverage including unsupported predictions, and latency with seed-clustered uncertainty. A method claim requires reproducible improvement and an explanation of *why* the model changed an action.

## 8. Conclusion

CausaVeri-Agent currently provides a reproducible foundation for testing perception, navigation, predictive dynamics and intervention validity under constrained local computing. The corrected evaluation establishes successful task completion in the tested regimes, but not an advantage from causal screening. The evidence supports further experimental work before any claim of a Q1-ready new causal-planning algorithm.

## Data, code and reproducibility statement

The Patch 012 bundle includes evidence snapshots, source hash checks, literature records and a run-time readiness audit. Earlier installed patches contain experimental scripts and raw runs on the user's local G: drive; a public repository, full environment lockfile, licensed model references, full raw trajectories and external baseline reproductions have **not yet been deposited or checked**. The audit is not a third-party replication.

## References

See `REFERENCES.bib` and `LITERATURE_REGISTRY.json` for canonical links and verification limits. Bibliographic citation keys used above will require journal-style formatting. **Do not submit this draft without completing the scientific study and replacing all explicit draft markers.**
