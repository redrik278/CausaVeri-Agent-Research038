# CausaVeri-Agent Neural024 render-mode compatibility recovery

This recovery addresses a **verified** Gymnasium API mismatch from the user's PPO training log:

```
TypeError: TwoGateEnv.__init__() got an unexpected keyword argument 'render_mode'
```

The upstream PPO runner calls `gym.make(env_id, render_mode=None)`. The existing
CausaVeri `TwoGateEnv` does not accept the argument. This package registers a
**subclass** with an additional `render_mode=None` parameter. The superclass
retains the original native MiniGrid physics, observations, hidden profiles,
and rewards. The existing environment file is SHA-256 checked and never edited.
The upstream RL Starter Files PPO source is never edited.

## Preserved evidence

- 80,000-frame upstream PPO on `MiniGrid-DoorKey-5x5-v0`, with 40 eval episodes: **already completed**.
- 80,000-frame upstream PPO on `BabyAI-GoToRedBallNoDists-v0`, with 40 eval episodes: **already completed**.
- Statistical audit, Qwen visual tests, original 024 model/data: **never rerun**.

Only the third native train/held-out environment task is attempted. Native MiniGrid
requires the user's Windows environment; no local model benchmark was simulated.

## Installation

Save this ZIP to `F:\Downloads`, expand it into
`G:\CausaVeri-Agent\patches\Neural024RenderFix`, and invoke the included PowerShell
script directly from PowerShell with `-NeuralFrames 80000 -NeuralEvalEpisodes 40`.

## Results

`G:\CausaVeri-Agent\validation_024\renderfix_runs\<timestamp>`:

- `NEURAL024_RENDERFIX_STATUS.json`
- `NEURAL024_RENDERFIX_REPORT.md`
- `train_native_mechanism.log`
- `evaluate_heldout_mechanism.log`

The installer performs source-hash verification and seven offline tests. It then
smoke-tests both native training and evaluation environments before expensive
training. All errors are retained as structured status/logs. Completion means
that the upstream PPO training and held-out evaluation **executed**, not that
neural PPO is superior or that a causal contribution is established. Observation
access and training budgets are still not fairly matched to CausaVeri, and one
seed cannot establish statistical reliability.
