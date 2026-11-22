# Upgrade 024 â€” Windows neural PPO recovery

- Compatibility patch record: `G:\CausaVeri-Agent\validation_024\neural_windows_recovery\runs\neural024-winfix-20261120-085345-0d1a4f\TORCHAC024_WINDOWS_COMPAT.json`
- PyTorch preflight: `G:\CausaVeri-Agent\validation_024\neural_windows_recovery\runs\neural024-winfix-20261120-085345-0d1a4f\PREFLIGHT024N.json`
- Neural experimental run: `upgrade024-20261120-085359-cb2fe6`
- Neural completed: **False**
- Blocker (if any): One or more upstream PPO train/eval commands failed; inspect exact logs; no simulated scores
- Original statistical audit and Qwen experiment were not re-executed.
- Windows vendor compatibility changes only the process startup method; PPO optimization and model source are unchanged.
- This upstream PPO baseline still has unmatched observation access/training budgets relative to CausaVeri.
- Scientific verdict: NO_GENERAL_CAUSAL_SUPERIORITY until independently substantiated.

Source results: `G:\CausaVeri-Agent\validation_024\runs\upgrade024-20261120-085359-cb2fe6\neural\NEURAL024_STATUS.json`
