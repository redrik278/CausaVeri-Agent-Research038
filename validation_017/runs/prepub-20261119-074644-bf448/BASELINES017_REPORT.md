# Stage 017 — Baseline comparison and ablations

**The UCB, Thompson and tabular-model baselines are small reference implementations inspired by published algorithm families, NOT faithful replications of those papers.**

- Same physical environments, seed blocks and budget for every policy.
- Matched parameter/feature capacity is guaranteed only for local and diffuse.
- Frozen-local isolates online update value; shortest and oracle bracket simple control/privileged upper bound.
- Published strong BabyAI methods (e.g. modern RL/world-model agents) have NOT been reproduced.
- Do not use these tables to claim SOTA superiority.

| Comparator | Classification |
|---|---|
| local vs diffuse | 12-parameter matched update-locality primary ablation |
| local_frozen | no-online-feedback ablation |
| model_based_reference | tabular receding-horizon, Dyna-inspired **not Dyna-Q replication** |
| ucb_style | cost-aware confidence bonus, UCB1-inspired **not UCB1 replication** |
| thompson_style | beta sampling, Thompson-inspired **not paper reproduction** |
| shortest | nonlearning baseline |
| oracle | privileged environment-knowledge ceiling |

### Verifiable source literature
- Sutton_Dyna_1990: https://mlanthology.org/icml/1990/sutton1990icml-integrated/
- Auer_UCB1_2002: https://doi.org/10.1023/A:1013689704352
- Russo_Thompson_Tutorial_2018: https://mlanthology.org/ftml/2018/russo2018ftml-tutorial/
