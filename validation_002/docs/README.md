# CausaVeri-Agent: Scientific Validation 002

## Intended user workflow

Download the ZIP and the independent PowerShell installer to `F:\Downloads`.
Run `Run-CausaVeri-Validation002.ps1` from PowerShell with project directory
`G:\CausaVeri-Agent`. The installer creates a self-contained `validation_002`
subfolder, installs the standard MiniGrid/Gymnasium dependency into the *existing*
G: Python virtual environment, starts the *existing* 4B Qwen VLM with the existing
llama-server on G:, and performs the following experiments sequentially.

### Automated diagnostics
1. Preserve earlier project code and results unchanged.
2. Verify five independent validation unit tests.
3. Record seven prior-art references as a **reading list**, not a survey.
4. Collect episode-disjoint data from the original synthetic KeyDoor world.
5. Train two matched-capacity multi-output transition dynamics ensembles, one with
   train-only dependency-screen feature masks and one without masks.
6. Calibrate 90% episode-block worst-state-error bounds on distinct episodes.
7. Test both models on new episode IDs and a declared jammed-unlock mechanism shift.
8. Produce paired bootstrap CIs on *per-episode* MSE differences.
9. Compare the original synthetic closed-loop coordinator using trained masked and
   unmasked models with separate memory databases, plus ablations.
10. Run a small set of genuinely live-Qwen synthetic multimodal pilot episodes.
11. Run the official external MiniGrid/BabyAI tasks with partial RGB observations,
    random, direct VLM and VLM+heuristic verifier policies.
12. Write CSV, JSON, trace artifacts and an evidence-grounded manuscript supplement.
13. Mark every unresolved high-impact journal submission criterion explicitly.

### Important scientific distinctions

* The original CausaVeri **causal model does not yet transfer to MiniGrid**.
  External tasks are a standalone VLM baseline/adaptor diagnostic. They are NOT an
  end-to-end six-agent CausaVeri external benchmark result.
* The mask is a *predictive feature-dependence screening heuristic*, not a causally
  identified DAG, and does not prove the effects of interventions.
* The synthetic model receives privileged simulator states during offline training.
  Online policies receive RGB-derived beliefs; they are distinct experimental settings.
* The direct synthetic planner includes manually specified grid topology.
  It is NOT a learned published baseline.
* MiniGrid samples are small by default. Increase seed counts before scientific claims.
* The package does **not** implement DreamerV3, PETS, or other strong published
  baselines; these remain a substantial research task.
* The paper is a **DRAFT** and the submission-ready flag stays false.
* We intentionally do not run the original 14-stage installer again.

### Local storage policy

- Source scripts: `G:\CausaVeri-Agent\validation_002\src`
- Results: `G:\CausaVeri-Agent\validation_002\runs\validation-YYYYMMDD-HHMMSS`
- Cache: `G:\CausaVeri-Agent\.cache`
- Temporary files: `G:\CausaVeri-Agent\.tmp`
- Downloaded archives: `F:\Downloads`

No project output is intentionally written to F:. Some Windows OS-managed driver
files and third-party components may still write outside G: independently.

### External benchmark references

- https://minigrid.farama.org/
- https://minigrid.farama.org/environments/babyai/Unlock/
- https://minigrid.farama.org/environments/babyai/UnlockPickup/
- https://proceedings.neurips.cc/paper_files/paper/2018/hash/3de568f8597b94bda53149c7d7f5958c-Abstract.html
- https://www.nature.com/articles/s41586-025-08744-2

### If a stage fails

Read `G:\CausaVeri-Agent\validation_002\logs` and the latest run's
`RUN_STATUS.json`. The prior run and the original pilot remain untouched.
Do not replace invalid experimental output with fabricated values.
