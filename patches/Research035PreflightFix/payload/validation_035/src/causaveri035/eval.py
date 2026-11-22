"""Direct, repeat-cluster paired comparison of two 20-scalar controls."""
from __future__ import annotations
import csv
from collections import defaultdict
from statistics import mean
from causaveri034.eval import randomization_interval

def direct_comparison(path,first,second,draws=900):
    with open(path,encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
    if not rows:raise ValueError('no paired rows')
    blocks=defaultdict(list)
    for r in rows:
        blocks[int(r['repeat'])].append(float(r[first+'_cost'])-float(r[second+'_cost']))
    if len(blocks)<3:raise ValueError('need at least 3 independent repeat blocks')
    return randomization_interval([mean(v) for _,v in sorted(blocks.items())],draws=draws)
