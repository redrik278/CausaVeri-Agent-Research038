# Research 035 — Preregistered technical evaluation protocol

This protocol is shipped before executing native test outcomes. No manuscript generation.

## Objectives and scope

1. **Novel custom simulator mechanism families**: Refractory-wait gate, pulse-window gate, and cross-gate prerequisite. These are custom *action gating modifications* layered over native MiniGrid door objects, not native unmodified tasks. New physics definitions did not occur in earlier 034 evaluations, but were designed in response to prior model failures, so are not fully independent scientific hypotheses.
2. **Intervention validity**: Probe the same closed door once to initiate the mechanism, then use a second probe with 0 versus 4 wait steps on matched seed world resets. Require predicted positive effects in refractory and pulse-window families and exactly zero schedule effect for the cross-gate control. Record raw paired outcomes. This fixes the prior 0/150 uninformed first-action contrasts without claiming a learned SCM.
3. **Adaptive forecasting and planning**: Use exactly the same immutable Phase2 training rows, public map, start pose, action count and door feedback. Compare the existing guarded20, generic20, newly coded TinyMLP20 (all 20-scalar), and the new robust42 plus its frozen clone, and a fixed heuristic. All use the same action-selection routine. Endpoints: native success, penalized action cost `steps + 2*budget * failure`, wait actions, and route changes. Multiple new seed repeats with paired physical outcomes across policies.
4. **Modified BabyAI**: Apply pretrained models unchanged to native modified BabyAI environments with held-out custom gate physics; this is not standard BabyAI benchmark score replication.
5. **Visual**: Learn a renderer-specific RGB decoder only on disjoint training seeds. Feed RGB-estimated door outcomes into the new model on new custom mechanism families; do not silently substitute simulator symbolic labels. Separately measure raw Qwen-only RGB autonomous task episodes, and count accepted/changed actions on Qwen-gated tasks. Public route maps and start pose are still allowed, so do not label the hybrid full image-only localization.
6. **Neural fairness**: TinyMLP20 is a trainable 20-scalar neural history predictor and receives the same training/outcome data as guarded20/generic20. It is *not* a faithful published PPO or modern neural world model agent. Previous three PPO seeds are audited/reused without retraining. Therefore the published-strong-neural gate remains open.
7. **External camera images**: Evaluate independently supplied, manually annotated source images only if a real dataset exists under `validation_034/external_heldout` or is explicitly provided. Provenance validation remains manual; source IDs alone are not verified. Without images, record `NOT_EVALUATED`.
8. **Causal identification**: The custom manipulated environment can establish differences under action schedules, but observing designed potential outcomes is not formal identification of an unknown structural causal graph. Remains an explicit scientific gate.

## Predeclared interpretation

Primary strict capacity-count comparison is guarded20 versus generic20 under novel families, using repeat-cluster exploratory CI. Robust42 versus frozen42 is a separate, valid same-model adaptation ablation. Robust42 versus generic20 and mlp20 is *not* capacity matched. An improvement must be robust on independently set-aside mechanism definitions to support strong generalization and replicated beyond these engineered tests. The code's `all_goals` flag must remain false if published neural fairness, independently verified external imagery, or formal causal identification is absent—even if every computational experiment executes successfully.

## Limitations

Only five independent pretrained repeat groups. The deterministic seeded simulators create correlated episode outcomes. A single test suite and unit tests are not external independent validation or a journal peer review. Qwen model size on an 8GB GPU may limit reliability. No claims about medicine or clinical tasks; MiniGrid/BabyAI are general AI benchmarks.
