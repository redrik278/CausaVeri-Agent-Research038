# CausaVeri-Agent: Intervention-Grounded Multimodal Agents for Counterfactual Planning and Verification

**STATUS: DRAFT — NOT READY FOR JOURNAL SUBMISSION**

## Abstract (non-claiming draft)
We describe an experimental architecture coupling a locally hosted vision-language model,
a learned bootstrapped transition ensemble, intervention-based causal dependence screening,
counterfactual action evaluation, a hierarchical planner, uncertainty checks, persistent
memory, and online adaptation. The system is evaluated on an original Key-Door-Goal synthetic
environment. No claim of state-of-the-art performance or identified causal structure is made.

## 1. Introduction
Long-horizon decision-making requires linking multimodal observations to proposed actions,
model-based forecasts, and post-action verification. Our research questions concern whether
intervention-guided world models improve robustness to changes in environment mechanisms,
and whether uncertainty and memory reduce repeated failures.

## 2. Architecture
Six policy modules share one local multimodal inference server: perception is encoded
in a belief state; planning, counterfactual simulation, uncertainty assessment, verification,
coordinator scheduling, and episodic memory communicate through typed data structures.
CPU-based ensemble dynamics are trained separately from the vision-language inference process.

## 3. Formal model
Let $s_{t+1}=f_\theta(s_t,a_t,u_t;G)$ represent the environment transition. Candidate
action sequences maximize estimated reward minus uncertainty, risk, and compute cost.
We use an ensemble of fitted ExtraTrees regressors with intervention-based feature importance
screening. The graph is a **predictive dependence screen**, not an identified causal DAG.
The counterfactual demo uses an additive noise approximation; assumptions and partial
identifiability must be investigated further before causal claims.

## 4. Experiment and reproducibility
Original synthetic environment: Key-Door-Goal, 6x5 grid, manipulable key-color and door
dynamics, generated RGB images, time-sequential rendered frames, short waveform audio event
cues, natural-language instructions. This is **not** the native MiniGrid/BabyAI benchmark.
The offline transition collector uses privileged simulator states. Online policy input is the
visual-derived belief. Training and validation presently use a non-independent random
transition split, unsuitable for final scientific claims.

## 5. Preliminary measured results
**These numbers were generated locally. Do not interpret small pilots as population estimates.**

| Condition | Episodes | Successful | Success rate | Mean steps |
|---|---:|---:|---:|---:|
| direct | 4 | 4 | 1.000 | 16.0 |
| full | 4 | 4 | 1.000 | 16.0 |
| no_causal | 4 | 4 | 1.000 | 16.0 |
| no_memory | 4 | 4 | 1.000 | 16.0 |
| no_uncertainty | 4 | 4 | 1.000 | 16.0 |

Validation MSE (diagnostic, leaky split): 0.018343667328042327

Guarded adaptation accepted: True

Experiment mode: LIVE LOCAL VLM (inference must be independently audited).

## 6. Scientific limitations
- Not benchmarked against strong published agent baselines or a second simulator.
- Pilot samples too small for defensible statistical significance and robustness claims.
- Causal graph edges are predictive and may be non-identifiable under confounding.
- No well-calibrated perception probabilities or formal safety guarantee.
- Synthetic audio reflects an instrumented benchmark extension rather than natural audio.
- A full independent episode-level calibration/test split and multiple seeds are required.
- No formal novelty clearance or independent literature survey has been completed.

## 7. Next experiments before submission
1. Fix held-out episode-level and intervention-disjoint train/calibration/test splits.
2. Run substantially more task episodes across diverse seeds, scenarios and mechanisms.
3. Add genuine noncausal world-model MPC baselines matched for compute.
4. Evaluate image/audio ablation and controlled VLM inference errors.
5. Test generalization to a standard external benchmark, such as MiniGrid/BabyAI.
6. Run paired significance tests, confidence intervals and uncertainty calibration.
7. Review related work and verify any originality claims before making them.

## References to verify (no fabricated bibliographic entries)
- Qwen3-VL model card: https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF
- MiniGrid documentation: https://minigrid.farama.org/
- llama.cpp project: https://github.com/ggml-org/llama.cpp

**DO NOT SUBMIT this draft as a completed Q1 manuscript.**
