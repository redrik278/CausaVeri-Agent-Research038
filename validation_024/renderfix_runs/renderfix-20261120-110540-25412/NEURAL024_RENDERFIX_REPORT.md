# Upgrade 024 — two-route native neural PPO completion

- This is a compatibility-only recovery, not a new algorithm. PPO source remains unmodified.
- Original environment source remains unmodified; only a Gymnasium constructor wrapper is added.
- Train environment: `CausaVeri-MechTrain024-v0`; held-out evaluation: `CausaVeri-MechHeldout024-v0`.
- Training completed: **True**; evaluation completed: **False**.
- Training budget requested: 80000 frames; held-out evaluation: 40 episodes.
- Prior standard DoorKey and BabyAI PPO evaluations are preserved, not rerun.
- The PPO baseline has **different observation access and training budgets** from CausaVeri, so this is not evidence of causal superiority.
- One seed cannot establish neural baseline reproducibility or SOTA superiority.
- Scientific claim gate: **NO_GENERAL_CAUSAL_SUPERIORITY**.

- Blocker: `RuntimeError: Held-out evaluation failed; inspect evaluate_heldout_mechanism.log`
- Training log: `G:\CausaVeri-Agent\validation_024\renderfix_runs\renderfix-20261120-110540-25412\train_native_mechanism.log`
- Evaluation log: `G:\CausaVeri-Agent\validation_024\renderfix_runs\renderfix-20261120-110540-25412\evaluate_heldout_mechanism.log`
