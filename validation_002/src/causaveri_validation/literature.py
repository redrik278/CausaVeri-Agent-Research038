"""Curated, externally confirmed starting references; NOT a systematic novelty review."""
from pathlib import Path
from .core import atomic_json

REFERENCES=[
    {'title':'MiniGrid & MiniWorld: Modular & Customizable Reinforcement Learning Environments for Goal-Oriented Tasks',
     'authors':'Chevalier-Boisvert et al.','year':2023,'url':'https://arxiv.org/abs/2306.13831',
     'relevance':'Standard visual/language environments; external evaluation'},
    {'title':'CAUSALWORLD: A Robotic Manipulation Benchmark for Causal Structure and Transfer Learning',
     'authors':'Ahmed et al.','year':2021,'url':'https://openreview.net/forum?id=SK7A5pdrgov',
     'relevance':'Causal intervention benchmark and project-naming conflict'},
    {'title':'Deep Reinforcement Learning in a Handful of Trials using Probabilistic Dynamics Models',
     'authors':'Chua et al.','year':2018,'url':'https://proceedings.neurips.cc/paper_files/paper/2018/hash/3de568f8597b94bda53149c7d7f5958c-Abstract.html',
     'relevance':'PETS ensemble planning; essential strong published comparator'},
    {'title':'Mastering diverse control tasks through world models',
     'authors':'Hafner et al.','year':2025,'url':'https://www.nature.com/articles/s41586-025-08744-2',
     'relevance':'DreamerV3 world-model and planning reference'},
    {'title':'Model-based Reinforcement Learning: A Survey',
     'authors':'Moerland et al.','year':2023,'url':'https://doi.org/10.1561/2200000086',
     'relevance':'Distinguishing model learning, planning and uncertainty'},
    {'title':'Large Language Model Based Multi-agents: A Survey of Progress and Challenges',
     'authors':'Guo et al.','year':2024,'url':'https://www.ijcai.org/proceedings/2024/0890',
     'relevance':'Agent coordination prior art and benchmarking'},
    {'title':'Generalizability of Large Language Model-Based Agents: A Comprehensive Survey',
     'authors':'Zhang et al.','year':2026,'url':'https://doi.org/10.1145/3794858',
     'relevance':'Generalization and transfer gap; recent agent evaluation'},
]

NOVELTY_GAPS=[
    'Our train-only permutation screen is NOT an independently identified causal graph.',
    'Existing PETS already uses uncertainty-aware ensembles and rollout planning.',
    'Existing DreamerV3 already uses learned world models for simulated futures.',
    'Multi-agent coordination and self-reflection have extensive prior art.',
    'A defensible novelty claim requires a mathematically explicit new method and matched strong published baselines, not a new project name.',
    'Review 2025-2026 agentic multimodal causal papers systematically (search, inclusion/exclusion, citation tracking).',
]

def write_literature(out):
    p=Path(out);p.mkdir(parents=True,exist_ok=True)
    atomic_json(p/'seed_literature.json',{'status':'curated_seed_references_not_systematic_review',
                                        'references':REFERENCES,'novelty_warnings':NOVELTY_GAPS})
    contents=['# Related work: verified starting sources',
              '\n**Status: preliminary reading list, NOT a systematic literature/novelty review.**\n']
    for i,r in enumerate(REFERENCES,1):
        contents.append(f'{i}. {r["authors"]} ({r["year"]}). *{r["title"]}*. {r["url"]}  — {r["relevance"]}')
    contents.extend(['\n## Novelty issues requiring human inspection\n']+['- '+x for x in NOVELTY_GAPS])
    (p/'LITERATURE_STARTER.md').write_text('\n'.join(contents)+'\n',encoding='utf-8')
    return {'reference_count':len(REFERENCES),'systematic_novelty_review_completed':False}
