# CausaVeri-Agent — Working manuscript V3 (NOT SUBMISSION-READY)

> This document retains the independently authored V2 text and appends the machine-generated results from Stages 028–032. Claims in V2 must be rechecked and updated by human authors. Do NOT submit this concatenation as a final paper.

# CausaVeri-Agent: When mechanism-aware planning does not generalize across MiniGrid and BabyAI

**Research Article — Manuscript V2 | 19 November 2026 | AUTHOR REVIEW COPY — NOT YET APPROVED FOR SUBMISSION**  
**Authors:** [INSERT ALL VERIFIED AUTHORS, IN ORDER]  
**Affiliations:** [INSERT INSTITUTIONS AND ADDRESSES]  
**Correspondence:** [INSERT CORRESPONDING AUTHOR AND EMAIL]

## Abstract

Mechanism-aware world models are intended to improve decisions when action dynamics change, but their empirical value depends on performance against equally resourced alternatives under genuinely new conditions. We evaluate CausaVeri-Agent, a six-role software framework, through paired MiniGrid planning experiments and a modified BabyAI transfer task. In a fixed, two-route MiniGrid benchmark, structured mechanism-aware planning achieved the same 100% success as a six-parameter generic predictor while using 1.90 fewer actions per episode across five primary conditions (500 matched settings). In a subsequent evaluation with new layouts and held-out cooldown, stochastic, and switching mechanisms, this result reversed: the structured planner required 3.67 more actions than the generic comparator (300 primary matched settings; exploratory repeat-cluster 95% interval, 2.32–5.11). Direct reuse of MiniGrid-trained parameters in a modified BabyAI mission likewise increased action counts by 2.92 (75 matched settings). Structured and frozen variants were behaviorally identical in both held-out evaluations, and structured prediction errors were larger on matched histories (Brier scores 0.272 versus 0.180). We report these negative transfer findings alongside valid interventions, paired controls, and reproducibility checks. The evidence supports an evaluation of inductive-bias failure modes, not causal identification or generally superior autonomous planning.

**Keywords:** mechanism shift; model-based planning; distribution shift; reinforcement learning; MiniGrid; BabyAI; calibration; negative results; reproducibility.

## Introduction

When an embodied agent repeatedly fails to open a door, its best response may be to retry, delay, inspect, or take an alternative route. A useful dynamics model should change action selection when evidence discriminates between these possibilities. This motivation is straightforward, yet three different achievements are frequently conflated: predicting a new outcome distribution, choosing a different action, and improving task performance. A learner can change predictions without changing decisions; it can also make different decisions that are less effective. Controlled environments make these distinctions observable and allow invalid interventions to be detected before performance is interpreted as evidence of causal reasoning.

MiniGrid provides interpretable object, action, and transition semantics, while BabyAI adds goal-directed language-conditioned missions [1,2]. They are useful for analyzing adaptation, but they permit engineered state abstractions, public maps, and manually modified physical mechanisms. Such assumptions must be distinguished from vision-based autonomous navigation. CausaVeri-Agent began as a modular system combining perception, memory, outcome modeling, planning, verification, and coordination. In early experiments its causal-screened and unmasked planners selected the same actions in 995 aligned comparisons. A later apparently favorable comparison was weakened by a baseline that lacked support for many feature combinations; repairing the baseline largely eliminated the claimed advantage. An earlier delayed-door intervention was also invalid because it replaced an object referenced by a mission verifier. These observations motivated a more constrained sequence of decision-sensitive evaluations.

Patch 020 introduced two competing routes and explicit retry, detour, and waiting actions. It showed improved efficiency for the structured planner under five fixed mechanism conditions. Stages 021–023 then provided the crucial external check: layouts changed, training and evaluation seeds were separated, new mechanism families were held out, and learned model parameters were reused directly in a modified native BabyAI task. This paper treats the later evaluation as decisive for any **generalization** claim, while retaining the earlier within-distribution findings as mechanistic context.

The central questions are: (i) can structured and generic outcome models with the same small active parameter count select different actions in an actual MiniGrid environment? (ii) do apparent savings persist under previously unseen mechanism families and alternative layouts? (iii) does direct parameter reuse improve a native-verifier BabyAI mission when a detour is available? and (iv) do online updates and matched prediction scores support the claimed mechanism-aware benefit? Rather than introduce a new causally identified model, we offer a paired evidence chain, including null and adverse outcomes, and identify conditions under which architectural structure is insufficient for adaptation.

## Related work and contribution boundary

Model-based reinforcement learning combines transition learning and planning, from Dyna [3] to latent dynamics approaches such as World Models [4] and DreamerV3 [5]. Causal Dynamics Learning investigates sparse dynamics dependencies [6], while language-guided compositional models and causality-guided adaptive representations explicitly target unseen environments [7,8]. Causal Dreamer directly addresses partially observable control, including BabyAI-like long-horizon tasks [9]. CausalWorld provides an intervention-rich transfer benchmark [10]. These precedents rule out novelty claims based solely on world models, modular causal components, online updates, or BabyAI evaluation. Our model structures are **hand-specified**, not learned structural causal models; the “structured” label describes an inductive bias rather than an identified causal graph.

This study's potential contribution is different: an auditable sequence of matched planning experiments showing that encouraging fixed-condition action-cost savings can reverse on held-out mechanisms and after direct parameter transfer. We additionally separate performance against a genuinely capacity-matched comparator from reference-level Q-learning, Dyna-Q, and heuristic controllers. No published neural BabyAI checkpoint or modern causal world-model implementation was faithfully reproduced here; comparisons to those systems are conceptual, not quantitative [3,6–9]. The result is a bounded evaluation of model assumptions and benchmarking safeguards rather than a new state-of-the-art algorithm.

## Methods

### Software roles and experimental isolation

CausaVeri-Agent organizes six software roles: perception, spatial/inventory memory, action-outcome modeling, planning, verification, and coordination. The experiments in this paper test the outcome-model/planner interface, not an autonomous collaboration of six independently trained language-model agents. The primary route-choice controller receives a public known map and uses a known starting pose with action-based odometry; Stage 020 also used privileged simulator localization. Stages 021–023 used public MiniGrid symbolic observations and known-start odometry, not image-only Qwen3-VL decisions. In separate earlier continuity work, a fixed-renderer RGB decoder was integrated with a BabyAI controller, but this is not part of the direct learned-parameter transfer result reported here.

### Route-choice problem and intervention semantics

The decision task contains two alternative routes with separate gate interactions. A controller can attempt to toggle a gate, continue using feedback, wait or probe, or switch to a longer detour. The simulated gate mechanism changes the probability or availability of opening over attempts, elapsed time, load conditions, or stochastic transitions; the physical action is executed using the native MiniGrid engine. Identity-preserving interventions modify the original door's behavior without replacing the verifier-tracked object. No policy is supplied with the hidden mechanism identity. Public route geometry and the action-outcome history remain accessible to all controllers; this is therefore a **known-map planning isolate**, not a learned visual map or unrestricted embodied agent.

Patch 020 evaluated fixed profiles for attempted short-door failure, clock-based short-door release, detour-door failure, load-dependent switching, and a new mixture/severity of predefined hypotheses; the two nuisance-paint conditions formed a paired negative control. Stage 021 used different barrier positions and start rows, plus *held-out* cooldown, stochastic, and switching mechanisms that were absent from the structured model's three predefined hypotheses. Two additional paint-original/paint-flip conditions again changed appearance but not gate physics. The term “held-out” refers to the experiment generator's chosen families and seed spaces, not an exhaustive universe of possible physical dynamics.

### Models, learning, and reference controls

The **structured model** encodes a small predefined library of candidate door mechanisms and scores actions by estimated future cost under its model. The **generic model** uses a history-based noncausal predictor without the same mechanism hypothesis factorization. Both arms have six active scalar parameters, share paired training observations and action budgets, and can receive identical feedback. The experiment is capacity-matched at this scalar-count level but **not** matched in functional expressiveness or Bayesian prior assumptions. Their action choices result from both predictive inductive bias and planning policy logic, so behavioral differences cannot be attributed to causal structure identification.

The **structured-frozen** ablation starts with the same learned values but does not adapt during evaluation. Reference policies include a simple retry/detour rule, tabular Q-learning and Dyna-Q variants operating on engineered high-level states, and a policy termed “oracle” that uses privileged mechanism information. Because the latter failed many cooldown episodes, it cannot be interpreted as an optimal upper bound. The tabular methods are implementations of well-known algorithm families, not faithful neural-agent or paper-level replications [3]. Reference baseline capacity is not matched to the six-parameter pair.

### Evaluation campaign and direct BabyAI reuse

**Patch 020 (fixed conditions).** Five repeat blocks with 20 evaluation seeds per primary regime produced 500 distinct primary matched settings (3,000 policy episodes across six arms). Including two paint-control regimes yielded 700 settings and 4,200 episodes. The action cap was 80. Priors were fixed before evaluation and no separate offline learner dataset was trained for these arms. Mechanism profiles within each named regime were substantially deterministic. Thus the number of episodes should not be mistaken for independent mechanism samples.

**Stage 021 (held-out MiniGrid).** Five training repeats used 32 training episodes each, with [85, 91, 101, 96, 88] recorded learning transitions across the repeats. Training and evaluation seeds were disjoint. Five primary mechanism families, 12 evaluation seeds per family and repeat, and seven policy arms generated 300 primary settings and 2,100 primary episodes. Including two paired nuisance-color conditions yielded 420 matched settings and 2,940 episodes. The evaluation action cap was 110. The structured and generic learners were trained from the same initial actions and observations; their six learned scalar values were frozen or updated according to the policy arm. Protocol parameters appear in the included `PREREGISTERED021_023.json`, which is an internal protocol file and **not** a claim of public, timestamped preregistration.

**Stage 022 (native BabyAI task).** The native `BabyAI-GoToRedBallNoDists-v0` mission was modified to introduce two routes while preserving the original red-ball goal and its mission verifier. Crucially, the `StructuredBelief.logits` and `GenericHistoryBelief.weights` learned in MiniGrid were copied directly into corresponding BabyAI controllers. No domain-specific offline retraining of these initial values occurred. Five repeat blocks, five evaluation seeds and three families (clock shift, new cooldown, new stochastic) yielded 75 matched settings and 525 episodes over seven arms. The public map and exact known starting pose remained available. This is real native-verifier execution with transferred small-model parameters, **not** evaluation on an unmodified BabyAI task or a general visual-language agent.

### Outcomes and statistical evaluation

Primary outcomes are native task success, executed action count, and **penalized cost** defined in the Stage 021 protocol as the executed actions plus twice the 110-action budget for an unsuccessful episode. We report action count separately because failures in some reference controllers receive large penalties and can dominate a cost comparison. In the two primary matched arms, success was 100% on the studied families, so their paired action and cost differences coincide. The comparison unit is the matched task/seed/repeat instance. Common-history prediction evaluation uses 1,077 separately logged public action/outcome observations scored by the Brier loss, `(predicted probability - observed binary outcome)^2`, identically for both predictors.

The original reports described exploratory 95% intervals based on bootstrap resampling of five repeat blocks: 700 draws for Stages 021–023 and 600 for Patch 020. An independent 20,000-draw bootstrap of the five repeat means reproduced the primary effect means and produced closely similar intervals in the held-out studies, but a materially narrower interval for Patch 020. The original Patch 020 interval therefore requires resampling-code reconciliation before statistical claims rely on it. Five clusters and prespecified finite mechanism families do not support a broad inferential generalization guarantee. We independently re-aggregated the supplied episode-level CSVs, checked pairing and behavior equalities, and recomputed the reported mean contrasts. We treat every interval as descriptive/exploratory and do not claim confirmatory significance or equivalence.

## Results

### Within-distribution efficiency: Patch 020

The fixed-condition benchmark yielded 4,200 completed policy episodes and 700 distinct settings. Across the five primary regimes, structured and generic policies both succeeded in **100%** of their 500 respective matched episodes. The structured planner averaged **1.90 fewer actions** than the generic comparator (structured minus generic, −1.900). The original report supplied an exploratory interval of −2.082 to −1.712, whereas our independently specified bootstrap of the five repeat means gave −1.918 to −1.882. Because the interval discrepancy has not been reconciled with the original resampling code, we retain the mean as a verified descriptive contrast and **do not use the original interval as independently validated inference**. It also averaged 0.50 fewer actions than the simple retry/detour heuristic and 0.70 fewer than its own frozen counterpart. Those advantages depended strongly on the regime: the structured controller wasted three wait actions in attempt-driven short-door failures, equaled other policies on trivial detour failures, and saved four actions relative to generic in clock and mixed settings. The five primary regime means are given in Table 2 and Figure 1.

**Table 1. Evaluation scope and inference constraints.**

| Stage | Environment | Matched primary settings | All policy episodes | Key limitation |
|---|---|---:|---:|---|
| 020 | Native MiniGrid, fixed profiles | 500 | 4,200 | Profiles deterministic; privileged location/map |
| 021 | Native MiniGrid, unseen profiles/layouts | 300 | 2,940 | Five training clusters; known-start odometry/map |
| 022 | Modified native BabyAI red-ball mission | 75 | 525 | Modified task; symbolic observation and known-start pose |

**Table 2. Fixed-condition MiniGrid mean actions; all shown policies succeeded.**

| Mechanism condition | Structured | Generic | Retry heuristic | Structured frozen |
|---|---:|---:|---:|---:|
| Attempt-driven short failure | 16.00 | 16.00 | 14.00 | 13.00 |
| Clock-release short failure | 12.00 | 16.00 | 14.00 | 12.00 |
| Attempt-driven detour failure | 6.00 | 6.00 | 6.00 | 6.00 |
| Load-dependent switch | 10.00 | 11.50 | 10.50 | 8.50 |
| Mixed predefined mechanism | 15.00 | 19.00 | 17.00 | 23.00 |
| **Unweighted primary-condition mean** | **11.80** | **13.70** | **12.30** | **12.50** |

![Figure 1. Native MiniGrid mean actions under the five primary fixed conditions in Patch 020 (left) and five primary held-out conditions in Stage 021 (right). Lower is better; task and intervention regimes differ between panels, so these are not measurements of a single population.](../Figures/Figure_1_Fixed_vs_Heldout.png)

The recorded matched offline decision choices differed on 900 of 2,750 primary public-history comparisons (32.7%), but the first route selected was the same across all 500 primary paired settings. Action disagreements therefore appeared after some feedback, not as an independent proof of a superior prior causal world model. Both paint-only controls produced equal task success and mean action counts. Matched prediction errors in this fixed-profile experiment were already less favorable for the structured model (reported primary Brier scores 0.329 versus 0.227 for generic), foreshadowing the calibration problem under distribution shift.

### Held-out MiniGrid: reversal of the claimed gain

Stage 021 included 2,940 native MiniGrid episodes across seven policies. On all five primary mechanism families, structured and generic planning both succeeded in 100% of their episodes, yet **structured required 3.667 additional actions per episode** (structured minus generic; 300 paired primary settings; exploratory repeat-cluster 95% interval 2.317–5.107). The generic policy was faster in **every primary family** (Table 3). The extra actions are visible on the newly held-out cooldown, stochastic and switching families as well as the two shifted familiar families. Thus the main Patch 020 result does not survive the specified mechanism/layout shift.

**Table 3. Held-out native MiniGrid mean action counts (n = 60 matched settings per family and arm).**

| Held-out evaluation family | Structured | Generic | Structured frozen | Tabular Dyna-Q |
|---|---:|---:|---:|---:|
| Shifted attempt mechanism | 18.87 | 13.80 | 18.87 | 15.43 |
| Shifted clock mechanism | 18.90 | 14.03 | 18.90 | 16.88 |
| Unseen cooldown mechanism | 18.33 | 14.73 | 18.33 | 17.65 |
| Unseen stochastic mechanism | 12.93 | 11.50 | 12.93 | 12.72 |
| Unseen switch mechanism | 17.18 | 13.82 | 17.18 | 15.13 |
| **Primary-condition mean** | **17.24** | **13.58** | **17.24** | **15.56** |

![Figure 2. Mean structured-minus-generic action difference in each of five training/evaluation repeats. The direction of the effect reverses between fixed Patch 020 and held-out Stage 021. Repeat-level estimates are not independently sampled mechanism families.](../Figures/Figure_2_Repeat_Consistency.png)

Relative to the simple heuristic, the structured model appeared better on **penalized cost** by a mean 11.25; this was influenced by the heuristic's 20% failure rate on cooldown and the extra two-budget penalty per failure. Looking only at successful episode action counts or at non-cooldown families yields a less favorable comparison. The “oracle” was even less reliable on cooldown (45% success) and cannot serve as a credible optimal ceiling. These anomalies do not undermine the structured-versus-generic contrast (both succeeded), but they limit broader baseline rankings.

### Direct learned-weight transfer to modified BabyAI

Stage 022 ran 525 policy episodes over 75 matched red-ball mission settings, preserving the native BabyAI verifier while changing the environment to permit two routes. Transferred structured and generic model weights were reused directly from MiniGrid. Both arms again achieved 100% success on the three tested families, but the structured policy consumed **2.920 more actions** on average (exploratory 95% interval 1.187–4.653). It was also 1.56 actions more costly than the Dyna-Q-style reference. Table 4 separates the mechanisms; the structured disadvantage was observed in each.

**Table 4. Modified native BabyAI mean actions after direct parameter reuse (n = 25 per arm and family).**

| Transfer family | Structured | Generic | Structured frozen | Tabular Dyna-Q |
|---|---:|---:|---:|---:|
| Shifted clock | 20.60 | 14.72 | 20.60 | 16.00 |
| Unseen cooldown | 17.96 | 15.60 | 17.96 | 17.72 |
| Unseen stochastic | 12.48 | 11.96 | 12.48 | 12.64 |
| **Mean** | **17.01** | **14.09** | **17.01** | **15.45** |

![Figure 3. Left: actions after direct reuse of learned MiniGrid model parameters in a modified native BabyAI task. Right: mean Brier score on 1,077 common held-out public action/outcome observations. Lower is better.](../Figures/Figure_3_Transfer_and_Calibration.png)

### No observable online-update benefit under the held-out protocols

The strongest mechanistic ablation is the frozen comparison. In the raw 300 MiniGrid primary settings and 75 modified BabyAI settings, **structured and structured-frozen produced identical recorded successes, executed actions, waits, gate toggles, route switches, and first selected gates**. The equality also holds over 420 MiniGrid settings when the paint controls are included. Online feedback may update stored parameters, but it did not change any of those behavior-level measures in these evaluations. The positive Patch 020 within-profile structured-versus-frozen difference therefore did not transfer to unseen environments.

On **1,077 matched common-history observations**, the structured model's mean Brier score was **0.272232** versus **0.180191** for generic (lower is better). The paired data were evaluated against the same public outcomes and action histories. Better action-cost results in Patch 020 thus cannot be equated with better prediction calibration; in the held-out test, both predictive and planning performance favor the generic arm. Both paint-original and paint-flip runs retained identical policy success and mean actions, suggesting that the controllers ignored the designed nuisance-color manipulation, although this provides no evidence of general perceptual invariance.

## Discussion

This research sequence demonstrates a methodological problem for mechanism-aware planning claims: small improvements in a fixed hypothesis library can reflect favorable design choices rather than robust adaptation. Patch 020 succeeded at making the mechanism scores behaviorally consequential. But once the mechanism generator included families not represented by the model's hand-built hypotheses, that same structure became a liability. The generic comparator, despite the same six active scalar count, achieved lower held-out action costs and better probability calibration. The structured-versus-frozen equality further weakens any explanation that emphasizes online learning as the source of generalization.

The study also illustrates why **task success, episode length, and penalized cost** must be reported separately. Perfect task success on the matched arms creates an action-efficiency evaluation rather than a success-rate benchmark. Conversely, a heuristic that occasionally fails cooldown can appear extremely weak under a two-budget failure penalty despite short successful trajectories. A privileged policy called “oracle” that fails on nearly half of a mechanism family is not a defensible efficiency ceiling. Future work must validate or relabel such controls before presenting rank-based interpretations.

The valid native BabyAI result deserves a precise interpretation. It demonstrates reuse of learned parameter vectors in another environment's mission verifier, not transfer of a learned environment map, causal graph, vision-language perception, or generally useful behavior. Known-start odometry and a public route map greatly simplify the problem; the native red-ball mission was deliberately modified to introduce two competing routes. The model did not beat a matched noncausal comparator after that transfer.

Our main conclusion is not that all causal or modular world models fail, nor that generic history models always win. It is that **the particular prespecified structured hypotheses and planning rules tested here failed to generalize** under the specified independent seeds and shifted mechanisms. The strongest empirical contribution is a transparent negative case, supported by native physics, a matched small-model comparison, frozen ablations, paired traces, a nuisance control, and explicit documentation of earlier invalid interventions and baseline-support confounds. Closely related causal world-model methods already address richer settings [6–9]; the present work should be judged as an evaluation and failure analysis, not as a competing broad causal discovery result.

### Limitations and threats to validity

**External validity:** The maps and starting pose are known, and observations are symbolic. Unseen mechanisms are hand-defined categories; no real-world robotics, human observation, independent visual corpus, or out-of-domain VLM deployment is evaluated. **Model fairness:** matching six active parameters and initial observations does not match expressive capacity or computational operations. Q-learning and Dyna-Q references use engineered states and are not faithful published neural BabyAI benchmarks. **Intervention validity:** the recorded identity checks and native physics reduce, but do not eliminate, software or specification error. **Statistical validity:** only five training-repeat clusters underpin descriptive intervals; the fixed profiles and within-repeat episodes are correlated. The datasets do not justify equivalence tests, causal identification, or extrapolation to all mechanism families. **Reproducibility:** the available archive contains protocols and paired CSVs, and the accompanying audit independently recomputes selected summaries, but the dependency lockfile, complete original host, public permanent repository, and external independent replication have not been supplied. The separate Stage 015 positive update-locality comparison uses different models/tasks and must not be pooled as though it replicated the Patch 020 effect.

## Conclusions

In the tested CausaVeri-Agent route-choice isolate, predefined mechanism-aware planning initially reduced actions on fixed MiniGrid profiles but required more actions than a matched generic predictor under new mechanism families and layouts. Direct reuse of the same learned mechanism-model parameters in a modified BabyAI task did not reverse this disadvantage. Frozen-policy equality and worse held-out calibration provide additional evidence against an online causal-adaptation advantage in this implementation. The findings favor rigorous decision-sensitive benchmark design, carefully matched comparisons, and explicit negative transfer reporting over broadly stated causal-superiority claims. They do not establish a new structural causal model, robust image-only autonomy, or state-of-the-art reinforcement learning.

## Data availability

The underlying episode-level data analyzed here are included in the accompanying author-review reproducibility bundle (`MINIGRID021_EPISODES.csv`, `BABYAI022_EPISODES.csv`, `EPISODES020.csv`, paired comparisons, matched-history predictions and protocol JSON files). The bundle is locally downloadable for author review but **has not been deposited in a public archival repository**, and no DOI/accession is assigned. **Before submission:** [CORRESPONDING AUTHOR TO DEPOSIT DATA, PROVIDE PERMANENT URL/DOI, AND CONFIRM ACCESS AND LICENSE]. Until then, public data availability is **not satisfied**.

## Code availability

The accompanying package preserves the exact Patch 020 and 021–023 source ZIPs used for the experimental campaigns and an independently authored CSV summary verification script. The full project, dependency versions and host-specific reproducibility instructions must be independently validated before dissemination. **Before submission:** [AUTHOR TO PROVIDE PUBLIC VERSIONED CODE REPOSITORY, SOFTWARE LICENSE, DEPENDENCY LOCK/CONTAINER, AND EXECUTION INSTRUCTIONS]. No permanent public code URL is currently established.

## Declarations

**Author contributions:** [ALL HUMAN AUTHORS TO VERIFY CONTRIBUTIONS, AUTHORSHIP CRITERIA AND ORDER.]  
**Competing interests:** [AUTHORS TO DECLARE; NO STATEMENT HAS BEEN INFERRED.]  
**Funding:** [AUTHORS TO DECLARE FUNDING OR EXPLICITLY STATE NONE.]  
**Ethics:** No human participants, personal records, or animal experiments are reported in the available simulation protocols; authors must verify this covers the entire submission.  
**Acknowledgements:** [TO BE CONFIRMED.]  
**Generative AI use:** ChatGPT assisted with manuscript drafting, editorial restructuring, figures and a secondary script-based analysis of author-provided outputs. The human authors must review, verify and take responsibility for all claims, source code, data and references. [AUTHORS TO ADD ANY OTHER AI INVOLVEMENT IN DESIGN/EXPERIMENTATION, AND VERIFY DISCLOSURE AGAINST CURRENT JOURNAL POLICY.]  
**Supplementary information:** The accompanying audit report, episode-level CSVs, protocol files, source-archive hashes and source ZIPs are proposed as supplementary research materials, subject to journal instructions and public data deposition.

## References

1. Chevalier-Boisvert, M. et al. Minigrid & Miniworld: modular & customizable reinforcement learning environments for goal-oriented tasks. *Advances in Neural Information Processing Systems* **36** (2023). https://proceedings.neurips.cc/paper_files/paper/2023/hash/e8916198466e8ef218a2185a491b49fa-Abstract.html
2. Chevalier-Boisvert, M. et al. BabyAI: a platform to study the sample efficiency of grounded language learning. *International Conference on Learning Representations* (2019). https://mlanthology.org/iclr/2019/chevalierboisvert2019iclr-babyai/
3. Sutton, R. S. Integrated architectures for learning, planning, and reacting based on approximating dynamic programming. *Proceedings of the Seventh International Conference on Machine Learning* 216–224 (1990). https://mlanthology.org/icml/1990/sutton1990icml-integrated/
4. Ha, D. & Schmidhuber, J. World models. *arXiv* 1803.10122 (2018). https://arxiv.org/abs/1803.10122
5. Hafner, D., Pasukonis, J., Ba, J. & Lillicrap, T. Mastering diverse control tasks through world models. *Nature* **640**, 647–653 (2025). https://doi.org/10.1038/s41586-025-08744-2
6. Wang, Z., Xiao, X., Xu, Z., Zhu, Y. & Stone, P. Causal dynamics learning for task-independent state abstraction. *Proceedings of Machine Learning Research* **162**, 23151–23180 (2022). https://proceedings.mlr.press/v162/wang22ae.html
7. Wang, X. & Huang, B. Modeling unseen environments with language-guided composable causal components in reinforcement learning. *International Conference on Learning Representations* (2025). https://proceedings.iclr.cc/paper_files/paper/2025/hash/79d86433c2acd12b6fa98553435d226e-Abstract-Conference.html
8. Yang, Y. et al. Towards generalizable reinforcement learning via causality-guided self-adaptive representations. *International Conference on Learning Representations* (2025). https://proceedings.iclr.cc/paper_files/paper/2025/hash/83c230118e9f6688ba8f20bfef99e6da-Abstract-Conference.html
9. Gao, H. et al. Causal dreamer for partially observable model-based reinforcement learning. *Neurocomputing* **652**, 131012 (2025). https://doi.org/10.1016/j.neucom.2025.131012
10. Ahmed, O. et al. CausalWorld: a robotic manipulation benchmark for causal structure and transfer learning. *International Conference on Learning Representations* (2021). https://mlanthology.org/iclr/2021/ahmed2021iclr-causalworld/
11. Auer, P., Cesa-Bianchi, N. & Fischer, P. Finite-time analysis of the multiarmed bandit problem. *Machine Learning* **47**, 235–256 (2002). https://doi.org/10.1023/A:1013689704352
12. Russo, D. et al. A tutorial on Thompson sampling. *Foundations and Trends in Machine Learning* **11**, 1–96 (2018). https://doi.org/10.1561/2200000070


---

# CausaVeri-Agent — Stage 033 working manuscript addendum

**NOT SUBMISSION-READY. Draft for human scientific review.**

This section is an automatically assembled summary of the Stage 028–032 experiment outputs. It does not overwrite Manuscript V2, certify scientific novelty, or replace independent analysis.

## Evaluation scope

- Simulator engine: native MiniGrid.
- MiniGrid episodes: 1680.
- Modified BabyAI episodes: 60.
- Matched common-history probe rows: 1488.
- The adaptive ensemble uses more parameters than the generic comparator. Equal training observations do not make this a capacity-matched experiment.
- The mechanism family is hand-designed, not a recovered causal graph. Public route maps and start poses remain available.

## Held-out mechanisms: primary paired effects

- cost_delta_generic: mean 0.36333; exploratory training-repeat CI [0.05333, 0.84333].
- cost_delta_frozen: mean -32.31; exploratory training-repeat CI [-36.50333, -28.22667].
- cost_delta_heuristic: mean -14.13667; exploratory training-repeat CI [-21.97, -8.59].
- success_delta_generic: mean 0.0; exploratory training-repeat CI [0.0, 0.0].
- success_delta_frozen: mean 0.10667; exploratory training-repeat CI [0.09333, 0.12].

## Prediction calibration

- Common-history Brier scores: {'adaptive': 0.260213, 'generic': 0.244174}.

## RGB/Qwen visual autonomy

- Vision pipeline completed: True.
- Qwen-only policy successes: 0.
- A renderer-trained tile decoder and Qwen-gated hybrid are NOT Qwen-only autonomy or external visual generalization.

## Upstream PPO reference

- Neural protocol completed: True.
- Upstream PPO is not observation/budget matched to the symbolic public-map planner. No SOTA claim.

## Scientific gates

- heldout_adaptive_beats_generic_on_cost: **False**
- heldout_adaptive_does_not_reduce_success: **True**
- online_adaptive_beats_frozen: **True**
- paint_negative_control_passed: **True**
- native_heldout_physics: **True**
- qwen_only_autonomy_supported: **False**
- external_visual_generalization_supported: **False**
- formal_causal_identification_supported: **False**
- neural_multi_seed_executed: **True**
- fully_matched_published_neural_baseline: **False**
- integrated_six_role_software: **True**
- direct_rgb_to_mechanism_planner: **False**
- capacity_matched_adaptive_vs_generic: **False**
- all_objectives_achieved: **False**
- publication_gate: **AUTHOR_REVIEW_NO_GO**

## Author and submission requirements

- Validate every statistic independently, including effect intervals and failure penalties.
- Reconcile the manuscript V2 research question with these fresh results; retain negative findings.
- Obtain real external visual evaluations before any external autonomy claim.
- Require faithful, observation-matched published baselines before neural superiority claims.
- Complete human author list, contributions, conflicts, funding, licensing, ethics and AI-use declarations.
- Deposit immutable sources, model checkpoints, seeds and raw data with archival identifiers.
- Select the journal and approve final manuscript only after all required evidence and reviewer checks.
