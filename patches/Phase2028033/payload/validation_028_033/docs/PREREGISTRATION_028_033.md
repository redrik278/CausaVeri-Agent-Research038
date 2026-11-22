# Research protocol: 028–033

**Scope:** Exploratory, preregistered within this package before Windows run. The model remains a *hand-designed hypothesis mixture*, not causal structure identification. Training and validation are both within the MiniGrid family.

## 028 and 029: mechanism learning and online adaptation

- Proposed adaptive ensemble: 8 latent hypothesis logits (four per gate), eight generic logistic coefficients, and four prequential expert-loss states. **20 scalars**, versus eight in the generic control. This is **not capacity matched**. Interpret comparative benefits cautiously.
- Public data: gate toggle success/failure, action count, history of prior attempts, and public geometry; no hidden mechanism label at policy time.
- Train on independent simulated mechanism training episodes with identical interventions to generic. Learn with prequential log-loss weighting and temporal discount; use generic fallback under model mismatch.
- Evaluate on attempt shifts, clock shifts, held-out cooldown, stochastic and switching mechanisms; paint-original vs paint-flip as paired nuisance control. Both policies start with identical training examples, paired world seeds, budgets, and policy-independent noise potential.
- Arms: adaptive, generic, frozen-adaptive, and preregistered heuristic. Failure cost = episode length + 2*budget; report success separately.
- Use five training-repeat clusters by default; exploratory repeat-level bootstrap. Retain unfavorable regimes and report per-family results.
- The plan samples parameters within each held-out family but does not establish generalization to arbitrary open-world mechanisms.

## 030: Qwen RGB

- This stage reuses the separately validated Path B RGB/Qwen evaluation pipeline: raw Qwen-only, supervised fixed-renderer decoder, and Qwen-gated hybrid.
- Report raw Qwen-only success and total calls separately from template success and hybrid success. Variant shifts are synthetic palette and brightness transformations, **not external image domains**.
- Qwen autonomy and general vision should not be claimed from a template-assisted policy or a successful model-server call.

## 031: six-role integration

- The six roles are **software modules** called inside the native MiniGrid/BabyAI route-choice controller: perception (public symbolic front tile), memory (action history), world model, uncertainty, planning, verification.
- This validates auditable role orchestration, not six independent language-model agents or direct Qwen RGB-to-causal policy integration.

## 032: neural evidence

- Default: hash-verified reuse of already executed upstream PPO seeds; optional PPO retraining using pinned upstream source/checkpoints if requested.
- PPO observation access is different from the public-map route-choice planner; compute, data, and parameter budgets are not matched. **Never present as a fully fair published neural superiority comparison.**

## 033: working manuscript and publication gate

- Include machine-generated numerical addendum and working manuscript V3 source only. No journal-specific final artifact or author acceptance can be inferred.
- **No automatic manuscript submission and no claimed Q1 readiness.** A result must independently pass: better held-out cost over generic, no success reduction, better than frozen, no nuisance effect, real image-only Qwen success, external RGB generalization, matched neural comparison and verified identification/integration to support the broad original claim.
- Negative findings remain research outputs.
