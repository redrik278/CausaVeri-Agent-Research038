"""Paired exploratory statistics, grouped by independent evaluation seed."""
from __future__ import annotations
from collections import defaultdict
import numpy as np


def summarize(rows):
    groups=defaultdict(list)
    for row in rows:
        groups[(row['environment'],row['regime'],row['policy'])].append(row)
    out=[]
    for (environment,regime,policy),group in sorted(groups.items()):
        n=len(group)
        out.append({'environment':environment,'regime':regime,'policy':policy,'n':n,
            'success_rate':float(np.mean([r['success'] for r in group])),
            'mean_steps':float(np.mean([r['steps'] for r in group])),
            'mean_runtime_s':float(np.mean([r['runtime_seconds'] for r in group])),
            'mean_model_calls':float(np.mean([r['model_calls'] for r in group])),
            'total_model_cache_hits':int(sum(r['model_cache_hits'] for r in group)),
            'mean_verified_failures':float(np.mean([r['verified_failures'] for r in group])),
            'mean_blocked':float(np.mean([r['blocked_forward'] for r in group])),
            'total_visual_front_cells':sum(int(r.get('visual_n',0)) for r in group),
            'visual_front_accuracy':(sum(r.get('visual_correct',0) for r in group)/sum(r.get('visual_n',0) for r in group)
                                     if sum(r.get('visual_n',0) for r in group) else None)})
    return out


def paired_intervals(rows,base_policy='symbolic_recovery',resamples=1200,seed=888):
    idx={(r['environment'],r['regime'],r['seed'],r['policy']):r for r in rows}
    group=defaultdict(list)
    for r in rows:
        if r['policy']==base_policy:continue
        b=idx.get((r['environment'],r['regime'],r['seed'],base_policy))
        if b is None:continue
        group[(r['environment'],r['regime'],r['policy'])].append(
            (int(r['seed']),r['success']-b['success'],r['steps']-b['steps'],r['runtime_seconds']-b['runtime_seconds']))
    rng=np.random.default_rng(seed);out=[]
    for (env,regime,policy),pairs in sorted(group.items()):
        arr=np.asarray([p[1:] for p in sorted(pairs)],dtype=float)
        n=len(arr)
        if not n:continue
        ix=rng.integers(0,n,size=(int(resamples),n))
        distribution=arr[ix].mean(axis=1)
        out.append({'environment':env,'regime':regime,'policy':policy,'baseline':base_policy,'n_pairs':n,
           'delta_success':float(arr[:,0].mean()),
           'delta_success_ci95':list(map(float,np.quantile(distribution[:,0],[.025,.975]))),
           'delta_steps':float(arr[:,1].mean()),
           'delta_steps_ci95':list(map(float,np.quantile(distribution[:,1],[.025,.975]))),
           'delta_runtime_s':float(arr[:,2].mean()),
           'delta_runtime_ci95':list(map(float,np.quantile(distribution[:,2],[.025,.975]))),
           'note':'Exploratory seed-paired episode bootstrap; no multiple-testing correction; small n.'})
    return out


def aligned_differences(traces_a,traces_b):
    """Descriptive aligned-step actions; once divergent, may represent unlike states."""
    a=[x['action'] for x in traces_a if x.get('action') is not None]
    b=[x['action'] for x in traces_b if x.get('action') is not None]
    n=min(len(a),len(b))
    first=next((i for i in range(n) if a[i]!=b[i]),None)
    return {'aligned_steps':n,'action_differences':sum(x!=y for x,y in zip(a,b)),
            'first_difference_at':first,'identical_prefix':n if first is None else first,
            'traces_same_length':len(a)==len(b),
            'note':'Aligned-step mismatch after the first difference does not imply same-state decision disagreement.'}
