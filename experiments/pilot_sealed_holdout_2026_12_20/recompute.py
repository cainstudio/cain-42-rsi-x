#!/usr/bin/env python3
"""Independent recomputation from saved per-seed results (no task re-execution)."""
import json, random
from pathlib import Path

def mean(xs): return sum(xs)/len(xs)
def paired_bootstrap_ci(deltas, n=5000, seed=999):
    rng=random.Random(seed); m=len(deltas); stats=[]
    for _ in range(n): stats.append(mean([deltas[rng.randrange(m)] for _ in range(m)]))
    stats.sort(); return {"mean":mean(deltas),"ci95_lo":stats[int(0.025*n)],"ci95_hi":stats[int(0.975*n)],"n":m}

r=json.loads((Path(__file__).parent/'result.json').read_text())
ps={k:[x['mean_normalized'] for x in v['per_seed']] for k,v in r['mechanisms'].items()}
for a,b in [('G10','G0'),('G5','G0'),('G10','G5')]:
    d=[x-y for x,y in zip(ps[a],ps[b])]
    ci=paired_bootstrap_ci(d)
    reported=r['comparisons'][f'{a}_minus_{b}']
    match=abs(ci['mean']-reported['mean'])<1e-12 and abs(ci['ci95_lo']-reported['ci95_lo'])<1e-12 and abs(ci['ci95_hi']-reported['ci95_hi'])<1e-12
    print(a,'-',b,'recomputed=',ci,'match=',match)
print('VERDICT_IN_FILE=', r['decision']['verdict'])
print('NOTE: Recomputes stats from saved per-seed means only; does not re-execute tasks. Not proof of higher-order RSI.')
