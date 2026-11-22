# Mechanism learning and six-role integration — Stages 028/029/031

- Engine: `minigrid`; native MiniGrid evidence: **True**.
- Matched MiniGrid episodes: 1680; BabyAI modified episodes: 60.
- Model sizes: adaptive ensemble **20** maintained scalars vs generic **8**. Equal data, NOT equal capacity.
- Both policies use known starting pose, public map, simulator-derived *public* front tile; not full RGB autonomy.
- Online vs frozen uses identical starting parameters and intervention observations.
- Paint-only control preserved: **True**.

## Primary held-out paired MiniGrid effects (adaptive minus comparator)

- cost_delta_generic: +0.363, repeat-bootstrap interval [0.05333, 0.84333]
- cost_delta_frozen: -32.310, repeat-bootstrap interval [-36.50333, -28.22667]
- cost_delta_heuristic: -14.137, repeat-bootstrap interval [-21.97, -8.59]
- success_delta_generic: +0.000, repeat-bootstrap interval [0.0, 0.0]
- success_delta_frozen: +0.107, repeat-bootstrap interval [0.09333, 0.12]

## Modified native BabyAI paired effects

- cost_delta_generic: +0.333, repeat-bootstrap interval [-0.13333, 0.73333]
- cost_delta_frozen: -81.067, repeat-bootstrap interval [-101.93333, -40.4]
- cost_delta_heuristic: -20.200, repeat-bootstrap interval [-63.73333, 3.33333]
- success_delta_generic: +0.000, repeat-bootstrap interval [0.0, 0.0]
- success_delta_frozen: +0.267, repeat-bootstrap interval [0.13333, 0.33333]

## Matched-history prediction Brier (lower is better)

{'adaptive': 0.260213, 'generic': 0.244174}

## Scientific limitations

- Fixed hand-designed hypothesis family and a learned generic fallback are not a learned SCM.
- Neither fair parameter matching nor published neural comparison is achieved by this experiment.
- Planned test families remain within a shared simulator and a known-map route-choice isolate.
- The six roles are auditable software roles, not independent neural/LLM agents.
- Report negative findings and all failure penalties. Do not claim Q1 readiness.
