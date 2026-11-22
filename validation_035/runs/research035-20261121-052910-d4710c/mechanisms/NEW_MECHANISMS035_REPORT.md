# Research 035: novel custom mechanism families (native MiniGrid engine)

- New held-out mechanisms evaluated: ['refractory_wait', 'pulse_window', 'cross_gate_probe']
- Native custom-task episodes: 900; modified BabyAI: 90.
- The physics gate converts disallowed toggles into native no-op, without replacing doors.
- This is a controlled **custom simulator intervention**, not identified real-world SCM.
- Mechanism design was informed by earlier cooldown failures, so it is not independently conceived research.
- Public map/pose still available; source Phase2 training records remain unchanged.
- Guarded means **42-scalar robust mixture**, not the prior 20-scalar guarded model.
- A 20-scalar hand-written MLP shares observation/outcome history and is NOT published PPO.

| Mixture minus comparator | Mean penalized cost (negative better) | Exploratory repeat CI |
|---|---:|---|
| generic20 | -5.413 | [-16.72, 0.46] |
| mlp20 | -60.880 | [-75.07333, -44.07333] |
| guarded20 | -9.280 | [-24.42667, -1.63333] |
| frozen | -198.240 | [-198.46, -198.02] |
| heuristic | -96.547 | [-96.98667, -96.19333] |

## Interpretation

Do not claim superior causal planning unless matched comparisons, ablations, and independent mechanism families support it.
