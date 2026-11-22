# Neural024 held-out evaluation-only recovery

- This recovery **does not retrain PPO** or alter its model checkpoint.
- Native two-route environment and upstream PPO are unchanged.
- Source trained model run: `renderfix-20261120-110540-25412`.
- Held-out evaluation completed: **True**.
- Model comparison is not fully matched for observation access or training budget.
- Upstream mean return is not automatically a success-rate estimate.
- Scientific gate: **NO_GENERAL_CAUSAL_SUPERIORITY**.

- PPO held-out mean return: **0.0000**.
- PPO held-out mean episode length: **110.00**.
- Evaluation log: `G:\CausaVeri-Agent\validation_024\evalfix_runs\evalfix-20261120-132629-22552\evaluate_heldout_only.log`

## Provenance

- Upstream commit: `317da04a9a6fb26506bbd7f6c7c7e10fc0de86e0`.
- Source training status SHA-256: `2609dc6070382cb8616e9b2b52c7c4fabfc0ff6cc75b405b74e3a027a8c70a8a`.
- Original environment SHA-256: `c85e57678a1eae7f19f0aae165e68cd8655fd14614b8346330a6609db1cc9c06`.
- Original compatibility wrapper SHA-256: `7553a72f16408de7b9f2a26ad66e297ae8cf2b098f9da7a61e6163f340795086`.

No scientific superiority is inferred from command completion.
