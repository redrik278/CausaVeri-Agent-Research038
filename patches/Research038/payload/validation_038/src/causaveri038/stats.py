"""Cluster-respecting statistical and failure-penalty sensitivity methods."""
import itertools,math,random
from collections import defaultdict
from statistics import mean

def paired_deltas(rows,comparator,budget,penalty=2):
    if not rows:raise ValueError('No episode records')
    d=defaultdict(dict)
    for row in rows:
        k=(int(row['repeat']),str(row['family']),int(row['seed']))
        arm=str(row['policy'])
        if arm in d[k]:raise ValueError('Duplicated matched policy/setting: '+str((k,arm)))
        if int(row['success']) not in (0,1):raise ValueError('Invalid success indicator')
        d[k][arm]=row
    paired=[]
    for (repeat,family,seed),by in sorted(d.items()):
        if 'guarded' not in by or comparator not in by:
            raise ValueError('Unpaired comparison: '+str((repeat,family,seed,comparator)))
        a,b=by['guarded'],by[comparator]
        penalty_cost=penalty*int(budget)
        ca=int(a['steps']) + penalty_cost*(1-int(a['success']))
        cb=int(b['steps']) + penalty_cost*(1-int(b['success']))
        paired.append({'repeat':repeat,'family':family,'seed':seed,'delta':ca-cb,
                      'success_delta':int(a['success'])-int(b['success']),
                      'actions_delta':int(a['steps'])-int(b['steps'])})
    return paired

def by_repeat(paired):
    d=defaultdict(list)
    for r in paired:d[int(r['repeat'])].append(float(r['delta']))
    if len(d)<3:raise ValueError('Need at least three independent training-repeat clusters')
    return dict(sorted(d.items()))

def cluster_bootstrap(groups,draws=2000,seed=38038):
    if len(groups)<3:raise ValueError('Insufficient independent repeats')
    means=[mean(v) for v in groups.values()]
    rng=random.Random(seed)
    values=sorted(mean(rng.choices(means,k=len(means))) for _ in range(draws))
    return [round(values[int(.025*(draws-1))],6),round(values[int(.975*(draws-1))],6)]

def cluster_signflip(groups):
    """Exact one-sided repeat-level sign randomization, limited to <=20 clusters."""
    if len(groups)<3:raise ValueError('Need three independent repeats')
    if len(groups)>20:raise ValueError('Exact test capped at 20 clusters')
    vals=[mean(v) for v in groups.values()]
    observed=mean(vals)
    totals=2**len(vals)
    extreme=0
    for signs in itertools.product((-1,1),repeat=len(vals)):
        simulated=mean(a*s for a,s in zip(vals,signs))
        extreme+=simulated<=observed+1e-12
    return {'n_repeat_clusters':len(vals),'repeat_means':[round(x,6) for x in vals],
            'observed_mean':round(observed,6),'one_sided_p':round(extreme/totals,8),
            'smallest_possible_one_sided_p':round(1/totals,8),
            'caveat':'Exploratory exact repeat-sign randomization; exchangeable symmetric cluster effects assumed'}

def holm_adjust(pvalues):
    ordered=sorted(pvalues,key=pvalues.get)
    result={};last=0.;m=len(ordered)
    for i,k in enumerate(ordered):
        last=min(1.,max(last,(m-i)*float(pvalues[k])))
        result[k]=round(last,8)
    return result

def sensitivity(rows,comparators,budget,bootstrap=2000):
    if not rows:return {'completed':False,'reason':'No episodes'}
    result={'completed':True,'n_episode_rows':len(rows),'method':'repeat-cluster bootstrap and exact repeat-sign test',
            'penalty_multipliers':[0,1,2,4], 'comparisons':{},
            'note':'All tests on developer-authored rules; confirmatory inference and independent validation not established'}
    for comp in comparators:
        details={'penalty_sweep':{},'leave_one_family_out':{}}
        for penalty in (0,1,2,4):
            matched=paired_deltas(rows,comp,budget,penalty)
            gs=by_repeat(matched)
            details['penalty_sweep'][str(penalty)]={'mean_delta':round(mean(v['delta'] for v in matched),6),
                  'repeat_cluster_ci95':cluster_bootstrap(gs,bootstrap,seed=38038+penalty),
                  'signflip':cluster_signflip(gs),
                  'n_paired_settings':len(matched)}
        main=paired_deltas(rows,comp,budget,2)
        fams=sorted(set(r['family'] for r in main))
        details['by_family']={f:round(mean(r['delta'] for r in main if r['family']==f),6) for f in fams}
        for f in fams:
            kept=[r for r in main if r['family']!=f]
            details['leave_one_family_out'][f]=({'mean_delta':round(mean(r['delta'] for r in kept),6),
                  'repeat_cluster_ci95':cluster_bootstrap(by_repeat(kept),bootstrap)}
                  if kept else {'state':'NOT_APPLICABLE_SINGLE_FAMILY'})
        result['comparisons'][comp]=details
    tests={c:detail['penalty_sweep']['2']['signflip']['one_sided_p'] for c,detail in result['comparisons'].items()}
    result['holm_adjusted_p_three_comparators']=holm_adjust(tests)
    result['multiple_comparisons_exploratory']=True
    return result
