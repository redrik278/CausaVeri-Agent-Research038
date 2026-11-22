# Stage 018 — Pre-manuscript evidence audit and go/no-go decision

**Research packaging finished; manuscript preparation deliberately excluded.**

## Decision: NO-GO for a Q1 causal superiority claim

- Engine: `minigrid`; actual MiniGrid physics tested: True
- Success difference: +0.0000; exploratory interval [0.0, 0.0].
- Steps difference: -0.81; exploratory interval [-1.030556, -0.608333].
- Stage 016 is only continuity of independently trained BabyAI-domain adaptation, not direct transfer.
- Stage 017 implements reference algorithm families; no faithful strong published baseline replication.
- Stage 015 has a fixed public layout and privileged route-localization helper, not image-driven navigation.
- Audit is not a formal peer review or software correctness proof.
- Verified 5 prior status snapshots by SHA-256; this is NOT independent reanalysis of their raw traces.

## Remaining scientific gates

- [x] actual minigrid engine
- [x] matched local diffuse
- [x] independent repeats ge 5
- [ ] babyai continuity completed
- [ ] direct babyai transfer of 015 model
- [ ] published strong baselines reproduced
- [ ] independently verified causal identification
- [ ] qwen rgb autonomous policy validated
- [ ] primary success and steps gain ci exclude zero
- [ ] independent external visual generalization

## Reproducibility

- SHA-256 file inventory in `OUTPUT_SHA256.json`.
- All preregistered parameters and seed ranges in Stage 015 `PRE_REGISTER015.json`.
- Paired episode-level measurements in Stage 015 `EPISODES015.csv`.
- Exact source/installation information in Stage 018 `PRESUBMISSION018_STATUS.json`.
- To submit a strong causal paper, repeat on independent held-out mechanism families with matched published methods, actual BabyAI planning intervention, and externally validated perception.
