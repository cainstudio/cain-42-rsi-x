#!/usr/bin/env python3
"""Independent evaluator: recomputes metrics from raw run artifacts only.
Does NOT run experiments. Separate from generator.
"""
import json, statistics, hashlib, random
from pathlib import Path
root = Path(__file__).resolve().parent

def mean(xs): return sum(xs)/len(xs)
def bootstrap_ci95(xs, n=10000, seed=0):
    rng=random.Random(seed)
    means=[]
    for _ in range(n):
        s=[rng.choice(xs) for _ in xs]
        means.append(sum(s)/len(s))
    means.sort()
    return means[int(0.025*n)], means[int(0.975*n)]

runs=[]
for i in range(1,6):
    d=root/'raw'/f'run_{i}'
    summary=json.load(open(d/'summary.json'))
    so=json.load(open(d/'second_order/g0_vs_g5_policy_yield.json'))
    g5=json.load(open(d/'statistics/g5_vs_g0.json'))
    comp=json.load(open(d/'compounding/compounding.json'))
    runs.append({'run':i,'summary':summary,'second_order':so,'g5':g5,'compounding':comp})

checks=[]; per_run=[]
def ok(name,cond,detail=""): checks.append({"check":name,"ok":bool(cond),"detail":detail})

for r in runs:
    so=r['second_order']; g5=r['g5']
    diffs=[b-a for a,b in zip(so['g0_yields'],so['g5_yields'])]
    re_delta=mean(diffs)
    ok(f"run{r['run']}_delta_recompute_match", abs(re_delta-so['delta_mean'])<1e-9, f"re={re_delta} reported={so['delta_mean']}")
    g5diffs=g5['per_seed_diffs']
    ok(f"run{r['run']}_g5_delta_match", abs(mean(g5diffs)-g5['delta'])<1e-9)
    lo,hi=bootstrap_ci95(diffs,n=10000,seed=42)
    per_run.append({
        'run':r['run'],
        'second_order_delta_mean': so['delta_mean'],
        'second_order_ci95_reported': [so['ci95_lo'], so['ci95_hi']],
        'second_order_ci95_bootstrap_independent': [lo,hi],
        'second_order_p_one_sided_reported': so['p_one_sided'],
        'first_order_g0': g5['g0_mean'],
        'first_order_g5': g5['g5_mean'],
        'first_order_delta': g5['delta'],
        'compounding_step_deltas': [s['delta'] for s in r['compounding']['step_deltas']],
    })

# criteria
deltas=[r['second_order_delta_mean'] for r in per_run]
ci_los=[r['second_order_ci95_bootstrap_independent'][0] for r in per_run]
first_ok=all(r['first_order_g5']>=r['first_order_g0'] for r in per_run)
crit1 = sum(1 for d in deltas if d>0) >= 4
crit2 = statistics.median(deltas) > 0
crit3 = all(c['ok'] for c in checks)
crit4 = first_ok
crit5 = sum(1 for lo in ci_los if lo>0) >= 3
ok('crit1_80pct_runs_positive_delta', crit1, f'positive={sum(1 for d in deltas if d>0)}/5 deltas={deltas}')
ok('crit2_median_delta_positive', crit2, f'median={statistics.median(deltas)}')
ok('crit3_recompute_matches', crit3)
ok('crit4_no_first_order_regression', crit4)
ok('crit5_ci95_lo_gt0_in_3of5', crit5, f'ci_los={ci_los}')

all_crit = crit1 and crit2 and crit3 and crit4 and crit5
partial = crit1 and crit2 and crit3 and crit4 and not crit5
mixed = sum(1 for d in deltas if d>0) not in (0,5)
if all_crit:
    verdict='SUPPORTED_SYNTHETIC_PROTOCOL'
elif partial:
    verdict='PARTIALLY_SUPPORTED'
elif mixed:
    verdict='MIXED_UNSTABLE'
elif statistics.median(deltas) <= 0:
    verdict='NOT_SUPPORTED'
else:
    verdict='INCONCLUSIVE'

# hashes
hashes={}
for p in sorted((root/'raw').rglob('*.json')):
    hashes[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()

out={
 'protocol':'experiments/higher_order_protocol_2026-12-20/PREREGISTRATION.md',
 'n_runs':5,
 'per_run':per_run,
 'aggregate':{
   'delta_mean_values':deltas,
   'median_delta':statistics.median(deltas),
   'mean_delta':mean(deltas),
   'min_delta':min(deltas),
   'max_delta':max(deltas),
   'positive_runs':sum(1 for d in deltas if d>0),
   'ci95_lo_positive_runs':sum(1 for lo in ci_los if lo>0),
 },
 'criteria':{'crit1':crit1,'crit2':crit2,'crit3':crit3,'crit4':crit4,'crit5':crit5,'all_met':all_crit},
 'checks':checks,
 'verdict':verdict,
 'interpretation':{
   'higher_order_rsi_proven': False,
   'independent_external_replication': False,
   'scope':'synthetic_only',
   'note':'Even if SUPPORTED_SYNTHETIC_PROTOCOL, this is not proof of general/higher-order RSI and not external replication.'
 },
 'raw_file_sha256':hashes
}
print(json.dumps(out, indent=2))
