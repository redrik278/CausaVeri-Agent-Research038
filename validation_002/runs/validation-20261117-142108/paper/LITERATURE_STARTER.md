# Related work: verified starting sources

**Status: preliminary reading list, NOT a systematic literature/novelty review.**

1. Chevalier-Boisvert et al. (2023). *MiniGrid & MiniWorld: Modular & Customizable Reinforcement Learning Environments for Goal-Oriented Tasks*. https://arxiv.org/abs/2306.13831  — Standard visual/language environments; external evaluation
2. Ahmed et al. (2021). *CAUSALWORLD: A Robotic Manipulation Benchmark for Causal Structure and Transfer Learning*. https://openreview.net/forum?id=SK7A5pdrgov  — Causal intervention benchmark and project-naming conflict
3. Chua et al. (2018). *Deep Reinforcement Learning in a Handful of Trials using Probabilistic Dynamics Models*. https://proceedings.neurips.cc/paper_files/paper/2018/hash/3de568f8597b94bda53149c7d7f5958c-Abstract.html  — PETS ensemble planning; essential strong published comparator
4. Hafner et al. (2025). *Mastering diverse control tasks through world models*. https://www.nature.com/articles/s41586-025-08744-2  — DreamerV3 world-model and planning reference
5. Moerland et al. (2023). *Model-based Reinforcement Learning: A Survey*. https://doi.org/10.1561/2200000086  — Distinguishing model learning, planning and uncertainty
6. Guo et al. (2024). *Large Language Model Based Multi-agents: A Survey of Progress and Challenges*. https://www.ijcai.org/proceedings/2024/0890  — Agent coordination prior art and benchmarking
7. Zhang et al. (2026). *Generalizability of Large Language Model-Based Agents: A Comprehensive Survey*. https://doi.org/10.1145/3794858  — Generalization and transfer gap; recent agent evaluation

## Novelty issues requiring human inspection

- Our train-only permutation screen is NOT an independently identified causal graph.
- Existing PETS already uses uncertainty-aware ensembles and rollout planning.
- Existing DreamerV3 already uses learned world models for simulated futures.
- Multi-agent coordination and self-reflection have extensive prior art.
- A defensible novelty claim requires a mathematically explicit new method and matched strong published baselines, not a new project name.
- Review 2025-2026 agentic multimodal causal papers systematically (search, inclusion/exclusion, citation tracking).
