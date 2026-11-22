"""Common-feedback replay and conservative, matched native episode statistics."""
from __future__ import annotations
import copy,csv,math,random
from collections import defaultdict
from pathlib import Path
from statistics import mean
from .model import GuardedHypothesisModel,Noncausal20,LegacyGeneric8

def load_training_rows(path):
    with Path(path).open(newline='',encoding='utf8') as stream:
        rows=list(csv.DictReader(stream))
    fields={'repeat','seed','gate','attempt','elapsed','gap','outcome'}
    if not rows or not fields.issubset(rows[0]):raise ValueError('missing training fields')
    converted=[]
    for r in rows:
        x={k:int(r[k]) for k in ('repeat','seed','attempt','elapsed','gap','outcome')}
        x['gate']=r['gate'];converted.append(x)
    return converted

def train_models(records,repeat,rate=None):
    xs=sorted((r for r in records if int(r['repeat'])==int(repeat)),key=lambda r:(int(r['seed']),int(r['attempt']),r['gate']))
    if not xs:raise ValueError(f'no training records for repeat {repeat}')
    models={'guarded':GuardedHypothesisModel(), 'generic20':Noncausal20(), 'generic8':LegacyGeneric8()}
    for r in xs:
        gate=r['gate'];att=int(r['attempt']);t=int(r['elapsed']);g=int(r['gap']);y=int(r['outcome'])
        for m in models.values():m.update(gate,att,t if t>=0 else None,g if g>=0 else None,y)
    assert all(m.updates==len(xs) for m in models.values())
    return models,{'repeat':repeat,'training_feedback_count':len(xs),'model_scalar_counts':{k:v.parameters for k,v in models.items()}}

def prequential_evaluate(holdout,pretrained):
    """Cross-episode prequential predictions using only available public records.

    Historical COMMON_HISTORY028.csv lacks elapsed/gap. Predictions use observed
    per-gate toggle counts (index is ordering ONLY) and omit elapsed/gap. This
    replay is a limited diagnostic, not the full-native planning experiment.
    """
    grouped=defaultdict(list)
    for r in holdout:
        grouped[(int(r['repeat']),str(r['family']),int(r['seed']))].append(r)
    output=[]
    for (rep,family,seed),batch in sorted(grouped.items()):
        models=copy.deepcopy(pretrained[rep]) if isinstance(pretrained,dict) and rep in pretrained else copy.deepcopy(pretrained)
        counts={'short':0,'detour':0}
        for r in sorted(batch,key=lambda r:int(r['index'])):
            gate=r['gate'];y=int(r['outcome']);attempts=counts[gate]
            for label,model in models.items():
                p=model.predict(gate,attempts,None,None)
                output.append({'repeat':rep,'family':family,'seed':seed,'index':int(r['index']),
                               'gate':gate,'policy':label,'prob':round(p,9),'outcome':y,
                               'brier':round((p-y)**2,9),'logloss':round(-math.log(p if y else 1-p),9)})
                model.update(gate,attempts,None,None,y)
            counts[gate]+=1
    return output

def paired_summary(rows,policies,budget):
    groups=defaultdict(dict)
    for r in rows:
        key=(int(r['repeat']),str(r['family']),int(r['seed']))
        p=str(r['policy'])
        if p in groups[key]:raise ValueError('duplicate policy for a matched task')
        groups[key][p]=r
    if not groups:raise ValueError('no episode rows')
    final=[]
    for (rep,family,seed),v in sorted(groups.items()):
        if set(v)!=set(policies):raise ValueError(f'unmatched policy arms for {rep}/{family}/{seed}: {set(v)}')
        x={'repeat':rep,'family':family,'seed':seed}
        for p in policies:
            y=v[p];x[p+'_steps']=float(y['steps']);x[p+'_success']=int(y['success'])
            x[p+'_cost']=float(y['steps'])+(2*budget if not int(y['success']) else 0)
        if 'guarded' in policies:
            for p in policies:
                if p=='guarded':continue
                x['cost_delta_'+p]=x['guarded_cost']-x[p+'_cost']
                x['success_delta_'+p]=x['guarded_success']-x[p+'_success']
        final.append(x)
    return final

def randomization_interval(repeat_means,draws=1000,seed=34034):
    """Exploratory repeat-cluster bootstrap, NOT an exact randomized-trial CI."""
    if len(repeat_means)<3 or draws<50:raise ValueError('at least 3 independent repeats and 50 draws')
    rng=random.Random(seed);items=list(map(float,repeat_means));samples=[]
    for _ in range(draws):samples.append(mean(rng.choices(items,k=len(items))))
    samples.sort();return [round(samples[int(.025*(draws-1))],5),round(samples[int(.975*(draws-1))],5)]

def aggregate_paired(paired,primary,arms,draws=1000):
    selected=[r for r in paired if r['family'] in set(primary)]
    if not selected:raise ValueError('missing primary families')
    out={'n_primary_matched_settings':len(selected),'n_repeat_clusters':len({x['repeat'] for x in selected}),
         'arms':list(arms),'comparisons':{}}
    for comparator in arms:
        if comparator=='guarded':continue
        metrics={}
        for metric in ('cost','success'):
            key=metric+'_delta_'+comparator
            cluster=defaultdict(list)
            for r in selected:cluster[r['repeat']].append(float(r[key]))
            values=[mean(a) for _,a in sorted(cluster.items())]
            metrics[metric+'_delta']={'mean':round(mean(float(r[key]) for r in selected),5),
                                    'repeat_cluster_ci95':randomization_interval(values,draws)}
        out['comparisons'][comparator]=metrics
    return out

def compute_evidence_gate(x):
    """Scientifically conservative: no claims inferred from code completion."""
    cost=x.get('matched_cost_ci')
    frozen=x.get('frozen_cost_ci')
    flags={'new_native_evaluation':x.get('native_n',0)>0,
           'guarded_better_than_generic20':bool(cost and cost[1]<0),
           'online_better_than_frozen':bool(frozen and frozen[1]<0),
           'integrated_rgb_actions':x.get('rgb_integrated_n',0)>0,
           'qwen_only_success':x.get('qwen_success',0)>0,
           'external_visual_data_evaluated':x.get('external_verified_n',0)>0,
           'fair_published_neural':bool(x.get('matched_neural',False)),
           'causal_identification':bool(x.get('causal_identified',False)),
           'unseen_mechanism_families':bool(x.get('new_mechanism_family',False))}
    return {**flags,'all_goals':all(flags.values()),
            'note':'Only independent evidence can set these flags. Native matched seeds are not new mechanism families.'}

def dump_csv(path,rows):
    if not rows:return
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    with Path(path).open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
