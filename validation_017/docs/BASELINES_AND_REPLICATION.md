# Stage 017 — Baseline and ablation protocol

All eight policies execute matched MiniGrid test conditions on identical environment seeds and budgets. Only `local` and `diffuse` have rigorously equal active parameter count/feature inputs. Frozen local isolates online updates. Shortest is a fixed rule, oracle uses hidden information, and the simple tabular, UCB-style, and Thompson-style references are algorithm-family examples, not paper reproductions.

Published foundational work consulted for technique identification:

- Sutton (1990), **Integrated Architectures for Learning, Planning, and Reacting Based on Approximating Dynamic Programming**: https://mlanthology.org/icml/1990/sutton1990icml-integrated/
- Auer, Cesa-Bianchi, Fischer (2002), **Finite-time Analysis of the Multiarmed Bandit Problem**: https://doi.org/10.1023/A:1013689704352
- Russo, Van Roy, Kazerouni, Osband, Wen (2018), **A Tutorial on Thompson Sampling**: https://mlanthology.org/ftml/2018/russo2018ftml-tutorial/

**Important:** These algorithm references do NOT imply exact reconstruction, original benchmark replication, theoretical-regret guarantees, or modern published MiniGrid/BabyAI baseline coverage. Faithful published-baseline replication remains a separate research task even if this stage completes.
