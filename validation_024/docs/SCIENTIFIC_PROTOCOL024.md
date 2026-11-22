# CausaVeri-Agent — Consolidated Stage 024 scientific protocol

## Scope

**024A: Statistical reconciliation.** Includes immutable author-supplied evidence from
stages 020–022 and matched-history prediction data 023. Explicitly distinguishes
repeat-only bootstrap from the actual two-stage repeat+episode bootstrap in the
Patch 020 source. Reports five repeat means, held-out reversals, frozen-policy
identity and prediction calibration. This is not independent re-collection.

**024B: Upstream neural PPO.** Clones an unmodified third-party RL-Starter-Files
implementation, records the exact git commit, executes official upstream PPO
training/evaluation scripts on two *standard* MiniGrid/BabyAI tasks **and** a registration-only custom native two-route mechanism task and stores
all commands/logs/checkpoints under G:. Evaluates the third PPO arm on held-out native MiniGrid gates but uses public partial symbolic observation where CausaVeri uses a known map and initial pose; NOT fully observation/budget matched. It is **not** the BabyAI 1.1
publication protocol (the original BabyAI repository itself recommends its
legacy 1.1 branch for baseline reproduction). Therefore an upstream PPO result
is a methodological step forward but NOT yet an apples-to-apples published-paper
comparison for CausaVeri. It must never be compared numerically to the modified
physics tasks as a SOTA claim. Pretrained weights from unknown sources are not
assumed. Training on one seed is a pipeline check, not a scientific baseline.

**024C: Real Qwen visual audit.** Calls existing local llama.cpp Qwen3-VL
multimodal server and collects MiniGrid public egocentric RGB images from held-out
seeds. Runs full/crop front-object recognition on original images, predefined
lighting shift and predefined palette shift. Separately runs an RGB-only agent
loop on two conditions; it sees RGB, mission and previous actions ONLY, with
pixel-stall recovery behavior disclosed. The image labels are selected/scored
using symbolic state offline, never sent to the model. Renderer perturbations
are internal stress tests, NOT external-domain or real-camera generalization.

## Author-level requirements still open

- Validate strong published neural agents on the exact same held-out mechanism
  physics with compatible observations, budgets, training sets and seeds.
- Expand to truly different externally sourced vision settings; do not tune
  prompts on held-out cases.
- Show benefit from causal structure and online updating over capacity-matched
  noncausal and frozen controls; explicitly report negative findings.
- If a stage is blocked (network, missing Qwen server, package incompatibility),
  preserve logs and mark incomplete rather than substitute fake scores.

## References / published implementations

- RL Starter Files by Lucas Willems: https://github.com/lcswillems/rl-starter-files
- Torch-AC: https://github.com/lcswillems/torch-ac
- BabyAI 1.1 / ICLR 2019: https://github.com/mila-iqia/babyai
- Farama MiniGrid: https://github.com/Farama-Foundation/Minigrid
- llama.cpp server multimodal chat API: https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md

No external source code is repackaged; upstream software is cloned into the
user's own project at their request. Exact upstream commit recorded after clone.
