# CausaVeri-Agent Patch 013B — Fair-support mechanism study

**Exploratory synthetic decision pilot; NOT a BabyAI causal-model transfer test or Q1 submission proof.**

## Fairness repair

- Both screened and unmasked share **the same route/material/load empirical counts** and online updates.
- Unmasked additionally uses a shrunken paint-conditional estimate; a rare paint cell no longer triggers route-only fallback.
- Support status is defined by identical shared-parent counts. Parameters/feature dimensionality are NOT exactly matched.
- Frozen arms and the paint-only reversal negative control are reported separately.

## Primary paired outcomes

- Success difference (screened minus unmasked): **-0.0074**; exploratory 95% CI [-0.02037, 0.003704].
- Total-cost difference: **-0.026**; exploratory 95% CI [-0.25, 0.135185].
- Matched primary seed blocks: 1080; independent training repeats: 6.
- Frozen common-context different decisions: 96 / 11520.
- Shared-support disagreements: 0 (expected zero).
- **Matched offline both-action Brier** screened=0.22601, unmasked=0.22606 (same contexts and counterfactual oracle outcomes; no policy leakage).

## Per-family paired outcomes

| Family | Screened−unmasked success | Exploratory success CI | Screened−unmasked cost | Exploratory cost CI |
|---|---:|---|---:|---|
| load_penalty | -0.0083 | [-0.022222, 0.0] | -0.089 | [-0.483333, 0.138889] |
| long_jam | -0.0083 | [-0.041667, 0.013889] | +0.056 | [-0.105556, 0.272222] |
| paint_flip_only | +0.0028 | [-0.011111, 0.022222] | -0.050 | [-0.316667, 0.105556] |
| short_jam | -0.0056 | [-0.030556, 0.013889] | -0.044 | [-0.477778, 0.311111] |

## Policy performance

| Mechanism family | Policy | Episodes | Success | Avg cost | Support rate |
|---|---|---:|---:|---:|---:|
| paint_flip_only | screened_fair | 360 | 71.4% | 36.70 | 100.0% |
| paint_flip_only | unmasked_fair | 360 | 71.1% | 36.75 | 100.0% |
| paint_flip_only | screened_frozen | 360 | 71.4% | 36.70 | 100.0% |
| paint_flip_only | unmasked_frozen | 360 | 71.1% | 36.78 | 100.0% |
| paint_flip_only | heuristic | 360 | 53.6% | 40.54 | 100.0% |
| paint_flip_only | oracle | 360 | 70.6% | 36.85 | 100.0% |
| short_jam | screened_fair | 360 | 15.6% | 48.36 | 100.0% |
| short_jam | unmasked_fair | 360 | 16.1% | 48.40 | 100.0% |
| short_jam | screened_frozen | 360 | 15.6% | 48.38 | 100.0% |
| short_jam | unmasked_frozen | 360 | 15.3% | 48.51 | 100.0% |
| short_jam | heuristic | 360 | 23.6% | 44.79 | 100.0% |
| short_jam | oracle | 360 | 52.5% | 40.61 | 100.0% |
| long_jam | screened_fair | 360 | 54.4% | 40.32 | 100.0% |
| long_jam | unmasked_fair | 360 | 55.3% | 40.26 | 100.0% |
| long_jam | screened_frozen | 360 | 54.4% | 40.33 | 100.0% |
| long_jam | unmasked_frozen | 360 | 55.8% | 40.26 | 100.0% |
| long_jam | heuristic | 360 | 24.7% | 44.36 | 100.0% |
| long_jam | oracle | 360 | 68.3% | 37.84 | 100.0% |
| load_penalty | screened_fair | 360 | 44.7% | 42.41 | 100.0% |
| load_penalty | unmasked_fair | 360 | 45.6% | 42.49 | 100.0% |
| load_penalty | screened_frozen | 360 | 44.7% | 42.46 | 100.0% |
| load_penalty | unmasked_frozen | 360 | 44.7% | 42.53 | 100.0% |
| load_penalty | heuristic | 360 | 43.3% | 41.83 | 100.0% |
| load_penalty | oracle | 360 | 66.1% | 38.52 | 100.0% |

## Validity boundaries

- Real causal graph identification is **not** claimed.
- Improved synthetic decision outcomes may be attributable to regularization rather than causal identification.
- The model family is not a strong published baseline; a stronger learned model and capacity-matched controls remain necessary.
- Supported queries and online updates are policy-dependent; selected-action Brier is NOT a matched-distribution comparison.
- 8 gates within an episode are not independent trials. Nested paired bootstrapping is exploratory.
- Actual BabyAI transfer must be measured independently and is not inferred from this synthetic test.
- Qwen3-VL image autonomy has not been established.
- Completion of this patch does not establish Q1 submission readiness.
