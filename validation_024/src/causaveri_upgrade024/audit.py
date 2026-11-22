"""Independent, repeat-aware reconciliation of Patch020 and held-out 021--022.

The two-level bootstrap resamples independent training-repeat clusters and then
paired instances within selected clusters. A repeat-mean-only bootstrap instead
estimates variation across just five training repeats. Neither can establish
out-of-domain generalization and both intervals are exploratory.
"""
from __future__ import annotations
import csv,hashlib,json,random
from collections import defaultdict
from pathlib import Path

PRIMARY020=('attempt_short','clock_short','attempt_detour','load_switch','mixed_unseen')
PRIMARY021=('shift_attempt','shift_clock','ood_cooldown','ood_stochastic','ood_switch')
PRIMARY022=('shift_clock','ood_cooldown','ood_stochastic')

def read(path):
    with open(path,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def avg(x):return sum(x)/len(x) if x else float('nan')

def paired(rows,family_col,primary,policy_a='structured',policy_b='generic'):
    blocks=defaultdict(dict)
    for r in rows:
        if r[family_col] not in primary:continue
        key=(int(r['repeat']),int(r['seed']),r[family_col])
        if r['policy'] in blocks[key]:raise AssertionError(f'Duplicate policy in block {key}')
        blocks[key][r['policy']]=r
    data=[]
    for (repeat,seed,fam),b in blocks.items():
        if not (policy_a in b and policy_b in b):raise AssertionError(f'Incomplete paired block {(repeat,seed,fam)}')
        data.append({'repeat':repeat,'seed':seed,'family':fam,'steps':float(b[policy_a]['steps'])-float(b[policy_b]['steps']),
                    'success':float(b[policy_a]['success'])-float(b[policy_b]['success'])})
    return data

def ci_two_stage(rows,metric='steps',draws=600,seed=20520):
    """Exact Patch020 intervals(), including RNG call order and quantiles."""
    groups=defaultdict(list)
    for row in rows:groups[row['repeat']].append(row)
    keys=sorted(groups)
    if len(keys)<3:return [None,None]
    rng=random.Random(seed);values=[]
    for _ in range(draws):
        samples=[]
        for _ in keys:
            group=rng.choice(keys)
            samples.extend(rng.choices(groups[group],k=len(groups[group])))
        values.append(avg([s[metric] for s in samples]))
    values.sort()
    return [round(values[int(.025*(len(values)-1))],6),round(values[int(.975*(len(values)-1))],6)]

def ci_cluster(rows,metric='steps',draws=20000,seed=20261119):
    groups=defaultdict(list)
    for row in rows:groups[row['repeat']].append(row[metric])
    means=[avg(groups[g]) for g in sorted(groups)]
    if len(means)<3:return [None,None]
    rng=random.Random(seed);values=[]
    for _ in range(draws):
        values.append(avg([means[rng.randrange(len(means))] for _ in means]))
    values.sort()
    return [round(values[int(.025*(len(values)-1))],6),round(values[int(.975*(len(values)-1))],6)]

def stage(rows,group,families,expected):
    data=paired(rows,group,families)
    if len(data)!=expected:raise AssertionError(f'Expected {expected} matched settings, got {len(data)}')
    return {'n_matched':len(data),'n_repeats':len({r['repeat'] for r in data}),
            'steps_mean':round(avg([r['steps'] for r in data]),6),
            'success_mean':round(avg([r['success'] for r in data]),6),
            'two_stage_bootstrap_ci95':ci_two_stage(data),
            'repeat_mean_bootstrap_ci95':ci_cluster(data),
            'per_family':{f:round(avg([r['steps'] for r in data if r['family']==f]),6) for f in families},
            'repeat_means':{str(rep):round(avg([r['steps'] for r in data if r['repeat']==rep]),6)
                            for rep in sorted({r['repeat'] for r in data})}}

def frozen_mismatches(rows,group,families):
    data=paired(rows,group,families,policy_b='structured_frozen')
    return sum(int(r['steps']!=0 or r['success']!=0) for r in data)

def audit(evidence,out,fast=False):
    evidence=Path(evidence);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    expected={
      'EPISODES020.csv':4200,'MINIGRID021_EPISODES.csv':2940,
      'BABYAI022_EPISODES.csv':525,'PREDICTION023_COMMON_HISTORY.csv':1077}
    a=read(evidence/'EPISODES020.csv');b=read(evidence/'MINIGRID021_EPISODES.csv')
    c=read(evidence/'BABYAI022_EPISODES.csv');pred=read(evidence/'PREDICTION023_COMMON_HISTORY.csv')
    if {k:len(read(evidence/k)) for k in expected}!=expected:raise AssertionError('Unexpected evidence counts')
    res={
      'classification':'historical_raw_data_reanalysis_not_new_trial',
      'data_sha256':{p.name:sha(p) for p in sorted(evidence.glob('*.csv'))},
      'row_counts':expected,
      'fixed020':stage(a,'regime',PRIMARY020,500),
      'heldout021':stage(b,'family',PRIMARY021,300),
      'babyai022':stage(c,'family',PRIMARY022,75),
      'frozen_mismatches':{'fixed020':frozen_mismatches(a,'regime',PRIMARY020),
                          'heldout021':frozen_mismatches(b,'family',PRIMARY021),
                          'babyai022':frozen_mismatches(c,'family',PRIMARY022)},
      'matched_brier':{'n':len(pred),'structured':round(avg([float(r['brier_structured']) for r in pred]),6),
                       'generic':round(avg([float(r['brier_generic']) for r in pred]),6)},
      'source_methodology':'Patch020 two-stage resamples repeat clusters THEN paired cases within each; V2 independent audit resampled repeat means ONLY.',
      'unreliable_oracle':True,'causal_superiority_proven':False,
      'external_reproduction':False}
    if res['fixed020']['two_stage_bootstrap_ci95']!=[-2.082,-1.712]:
        raise AssertionError('Cannot reproduce original reported Patch020 bootstrap interval')
    if res['fixed020']['steps_mean']!=-1.9 or res['heldout021']['steps_mean']<=0:
        raise AssertionError('Primary mean contrasts mismatch')
    if res['frozen_mismatches']['heldout021']!=0 or res['frozen_mismatches']['babyai022']!=0:
        raise AssertionError('Frozen behavior mismatch unexpectedly changed')
    (out/'AUDIT024_STATUS.json').write_text(json.dumps(res,indent=2)+'\n',encoding='utf8')
    md=f'''# Stage 024A — Independent statistics reconciliation

- Historical paired evidence verified: {len(a)} Patch020, {len(b)} Patch021, {len(c)} Patch022 policy episodes.
- Fixed MiniGrid structured minus generic: **{res['fixed020']['steps_mean']:+.3f} actions**.
- Original Patch020 two-stage bootstrap (600 resamples, seed 20520): **{res['fixed020']['two_stage_bootstrap_ci95']}** — *exactly reproduced*.
- Alternative resampling of just five training-repeat means (20,000 resamples): **{res['fixed020']['repeat_mean_bootstrap_ci95']}**.
- This explains the apparent discrepancy as **different bootstrap estimands/assumptions**; it does not demonstrate valid uncertainty for unseen mechanisms.
- Held-out MiniGrid: **{res['heldout021']['steps_mean']:+.3f}**; modified BabyAI: **{res['babyai022']['steps_mean']:+.3f}** actions (positive favors generic).
- Matched Brier: structured **{res['matched_brier']['structured']}**, generic **{res['matched_brier']['generic']}**.
- Structured vs frozen mismatched outcomes: Patch020 **{res['frozen_mismatches']['fixed020']}**, Patch021 **{res['frozen_mismatches']['heldout021']}**, Patch022 **{res['frozen_mismatches']['babyai022']}**.

## Scientific caveats

Five training-repeat clusters are insufficient for precise out-of-domain inference. Original CI cannot be taken as independent scientific validation; multiple seed cases sharing deterministic physics are not separate mechanism families. The prior oracle label was not a valid optimal ceiling for cooldowns. No effect establishes an identified SCM, neural visual autonomy, or general causal superiority.
'''
    (out/'AUDIT024_REPORT.md').write_text(md,encoding='utf8')
    return res
