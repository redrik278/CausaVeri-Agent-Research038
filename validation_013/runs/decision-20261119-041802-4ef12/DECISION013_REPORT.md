# CausaVeri-Agent — Patch 013: Controlled causal-decision pilot

**Experimental result: NOT a BabyAI transfer test or journal-submission certificate.**

## Design and integrity

- Eight sequential route choices per episode; short, long and safe routes have distinct success and cost tradeoffs.
- The hidden action mechanism can change mid-episode; policies receive only public material, load, paint, and action outcome.
- Spurious paint correlations reverse at shift; the paint-only scenario is a negative-control condition.
- Outcomes use exogenous SHA-256 keyed potential outcomes, shared across policies on matched environment seeds.
- Screening uses paired training interventions; it is not recovery of an SCM from unknown latent data.
- Screened and unmasked policy learners use identical train cases, Bayesian update rules, and per-episode feedback access, but different input feature sets.
- Oracle sees the hidden mechanism and is an unattainable upper bound for **expected route cost**, not an operational baseline.
- Independent training repeats: 4. Evaluation seeds per family per repeat: 60.
- Total policy episodes: 5760, distinct generated task instances: 960.

## Preregistered primary endpoint (3 mechanism-change families)

- Screened minus unmasked success: **+0.0458** (positive favors screened).
- Exploratory repeat-cluster bootstrap 95% interval: **[-0.004167, 0.109722]**.
- Screened minus unmasked total cost: **-0.908** (negative favors screened).
- Screened minus heuristic success: +0.0903.
- Screened minus random-size-mask success: +0.1472.

## Decision discrimination

- Shared public-context frozen decisions differed **2454 / 7680** times.
- Initial online decision differences: **25 / 960** paired instances.
- Do not compare online action indices after policies have accumulated different feedback histories as if they shared the same state.

## Outcome by regime

| Mechanism family | Policy | N | Success | Mean cost | Unsupported query rate |
|---|---|---:|---:|---:|---:|
| load_penalty | heuristic | 240 | 35.8% | 42.95 | 0.0% |
| load_penalty | oracle | 240 | 61.3% | 39.40 | 0.0% |
| load_penalty | random_size_mask | 240 | 22.1% | 46.63 | 0.0% |
| load_penalty | screened | 240 | 36.7% | 42.76 | 0.0% |
| load_penalty | screened_frozen | 240 | 37.5% | 43.00 | 0.0% |
| load_penalty | unmasked | 240 | 29.2% | 44.96 | 48.6% |
| long_jam | heuristic | 240 | 27.5% | 43.92 | 0.0% |
| long_jam | oracle | 240 | 63.3% | 38.48 | 0.0% |
| long_jam | random_size_mask | 240 | 30.4% | 44.93 | 0.0% |
| long_jam | screened | 240 | 55.8% | 40.83 | 0.0% |
| long_jam | screened_frozen | 240 | 53.3% | 41.01 | 0.0% |
| long_jam | unmasked | 240 | 24.6% | 46.50 | 48.5% |
| paint_flip_only | heuristic | 240 | 53.8% | 40.64 | 0.0% |
| paint_flip_only | oracle | 240 | 70.4% | 36.29 | 0.0% |
| paint_flip_only | random_size_mask | 240 | 43.3% | 42.23 | 0.0% |
| paint_flip_only | screened | 240 | 67.1% | 36.87 | 0.0% |
| paint_flip_only | screened_frozen | 240 | 72.1% | 36.38 | 0.0% |
| paint_flip_only | unmasked | 240 | 57.5% | 40.17 | 48.6% |
| short_jam | heuristic | 240 | 20.8% | 45.07 | 0.0% |
| short_jam | oracle | 240 | 52.5% | 40.79 | 0.0% |
| short_jam | random_size_mask | 240 | 14.6% | 48.27 | 0.0% |
| short_jam | screened | 240 | 18.8% | 47.66 | 0.0% |
| short_jam | screened_frozen | 240 | 20.0% | 48.20 | 0.0% |
| short_jam | unmasked | 240 | 43.8% | 42.52 | 48.6% |

## Prespecified pilot gate and limitations

- Positive exploratory pilot signal: **False**. This is not a publication gate.
- This task is a designed mechanism-route sandbox, not native MiniGrid, full BabyAI, or six-agent multimodal transfer.
- The synthetic outcome mechanism is known to the simulator; parent-screen validity here is a positive control, not causal discovery in general environments.
- The comparison uses same Bayesian learner class but feature counts and effective sample sizes differ, so model-capacity matching remains incomplete.
- Limited independent training repeats produce wide/fragile intervals; these cannot establish robust significance or novel algorithmic superiority.
- The selected-action Brier scores are policy-conditional and MUST NOT be compared as if evaluated on identical observations.
- No external baseline reproduction, image generalization, Qwen3-VL autonomy, or Q1 journal verification was conducted.
- Regardless of a positive pilot, next: transfer intervention protocol and decision-difference instrumentation into valid BabyAI tasks; scale independent repeats and published baselines.
