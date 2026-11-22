# Upgrade 024 â€” Windows neural PPO recovery

- Compatibility patch record: `G:\CausaVeri-Agent\validation_024\neural_windows_recovery\runs\neural024-winfix-20261120-084102-690ea8\TORCHAC024_WINDOWS_COMPAT.json`
- PyTorch preflight: `G:\CausaVeri-Agent\validation_024\neural_windows_recovery\runs\neural024-winfix-20261120-084102-690ea8\PREFLIGHT024N.json`
- Neural experimental run: ``
- Neural completed: **False**
- Blocker (if any): [024N/STOP] Neural preflight import failed; inspect PREFLIGHT024N.json
- Original statistical audit and Qwen experiment were not re-executed.
- Windows vendor compatibility changes only the process startup method; PPO optimization and model source are unchanged.
- This upstream PPO baseline still has unmatched observation access/training budgets relative to CausaVeri.
- Scientific verdict: NO_GENERAL_CAUSAL_SUPERIORITY until independently substantiated.

Source results: ``
