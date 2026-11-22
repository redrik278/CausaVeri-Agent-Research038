# Research 038 — manuscript evidence map (not manuscript text)

| Paper component | Evidence source | Caution |
|---|---|---|
| Research question and design | `PROTOCOL038.json`, old 037 protocol, locked seed plan | Several prior experiments informed design |
| Mechanism-aware planner | `native/NATIVE038_EPISODES.csv` + `native/NATIVE038_STATUS.json` | Developer rules; known public route map |
| Strong generic and neural baselines | `native/NATIVE038_ROBUSTNESS.json`, `evidence/PRIOR037_ROBUSTNESS038.json` | Only parameter-count matched; no fair published PPO |
| Intervention effects | `causal/INTERVENTION_FINGERPRINTS038.csv` | Engineered and closed-set |
| RGB-only Qwen | `visual/VISUAL038_EPISODES.csv`, trajectories | Small sample; real camera untested |
| Generalization and limitations | `external/EXTERNAL035_STATUS.json`, `fairness/FAIRNESS037_STATUS.json` | Missing source provenance/compute parity |
| Figures | `FIGURE038_COSTS.svg`, CSV records | Raw action means not failure-penalized costs |
| Statistics | repeat-cluster bootstrap, exact sign flip, Holm, penalty sweep | Exploratory, multiple comparators |
| Reproducibility | `REPRODUCIBILITY038.json` | Source checksums do not validate outside data |

**Next phase:** three user-selected agentic-AI use cases. **After that:** manuscript writing, with scope and venue chosen from actual evidence.
