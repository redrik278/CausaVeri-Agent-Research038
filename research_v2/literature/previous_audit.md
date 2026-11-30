# Citation extension audit — 30 November 2026

The original 40-key claim audit is retained in `inputs/prior_citation_audit.csv` and the exact bibliography in `inputs/references.bib`. Its status distribution is 9 PASS at abstract/context scope, 24 CONTEXT_CHECKED, 6 TOPIC_ONLY, 1 PARTIAL. These are not full-text approvals. The following new targeted checks were performed using public records. No claim is made that all 40 papers have been fully read.

| Source | Verification | Consequence |
|---|---|---|
| Herbster & Warmuth (1998), Tracking the Best Expert, Machine Learning 32:151–178, DOI 10.1023/A:1007424614876, https://mwarmuth.bitbucket.io/pubs/J39.pdf | Full-text algorithm figure 1 and Eq. 6 inspected: multiplicative loss update plus redistribution among other experts. For two experts, alpha=.05 yields .9w+.05. | Implemented matched component baseline, no claim of reproducing published numerical experiments or SOTA. |
| Chevalier-Boisvert et al., MiniGrid & MiniWorld (NeurIPS 2023), https://proceedings.neurips.cc/paper_files/paper/2023/hash/e8916198466e8ef218a2185a491b49fa-Abstract-Datasets_and_Benchmarks.html | Publisher record supports modular benchmark environments. | Correct official benchmark identity, not field sensor validation. |
| Farama DoorKey documentation https://minigrid.farama.org/v2.4.0/environments/minigrid/DoorKeyEnv/ | Environment identity and state encoding 0 open, 1 closed, 2 locked checked. | 8x8/16x16 tasks selected; actual registration/API gate must run locally. |
| Akbari et al., https://jmlr.org/papers/volume26/22-1516/22-1516.pdf | PDF page 1 and introduction checked; problem minimizes intervention cost for a desired causal effect under given graph. | Prior claim is supported; does not validate CausaVeri. Bibliographic author spelling should be checked against publisher (PDF title page differs from metadata). |
| Qwen3-VL technical report https://arxiv.org/pdf/2511.21631 | PDF first page inspected; 4B dense model among several variants. Current v2 identifies Qwen Team on title page. | Verify bibliographic author list against version used; no Qwen execution in this extension. |
| Wong et al. https://proceedings.mlr.press/v306/wong26a.html | Indexed publisher abstract supports hard-routing versus soft-routing calibration distinction; direct full text not retrieved. | Context only; do not transfer theoretical guarantees to CausaVeri. |
| CausalGame https://proceedings.mlr.press/v306/chen26l.html | Publisher indexed record supports causal thinking in LLM agents in games. Direct fetch failed. | Context only, no matched numerical comparison. |
| NavHarness https://arxiv.org/abs/2609.39915 | Indexed abstract identifies goal, verify, memory and visuomotor agents. HTML failed. | Context only. |
| Navi-Agent https://arxiv.org/abs/2609.20388 | Indexed records support monocular navigation and visual anchor graphs; HTML failed. | Context only. |
| Chang et al. https://proceedings.mlr.press/v306/chang26a.html | Direct fetch cache miss. | Retain unverified topic-only flag. |

**Remaining:** full claim-level reading of the other sources and complete bibliographic checks before final manuscript. Do not silently replace sources or invent page numbers. The current manuscript/figures are untouched.
