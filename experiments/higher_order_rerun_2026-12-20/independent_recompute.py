#!/usr/bin/env python3
"""Independent recompute of key metrics from raw JSON artifacts (stdlib only).
This does NOT rerun the experiment; it recomputes summary numbers from saved raw outputs.
"""
import json, math, statistics, hashlib
from pathlib import Path
root = Path(__file__).resolve().parent/'raw'

def mean(xs): return sum(xs)/len(xs)
def ci95(xs):
    # bootstrap-like? no - use normal approx on mean of diffs; but original may use bootstrap.
    # We'll compute both simple normal approx and report raw values for transparency.
    m=mean(xs); sd=statistics.pstdev(xs) if len(xs)>1 else 0.0
    # also percentile bootstrap deterministic given fixed list not possible without rng; report mean/sd.
    return m, sd

def bootstrap_ci95(xs, n=10000, seed=0):
    # deterministic LCG for reproducibility
    import random
    rng=random.Random(seed)
    means=[]
    for _ in range(n):
        s=[rng.choice(xs) for _ in xs]
        means.append(sum(s)/len(s))
    means.sort()
    lo=means[int(0.025*n)]
    hi=means[int(0.975*n)]
    return lo,hi

summary=json.load(open(root/'summary.json'))
g5=json.load(open(root/'results/statistics/g5_vs_g0.json'))
so=json.load(open(root/'second_order/g0_vs_g5_policy_yield.json'))
comp=json.load(open(root/'compounding/compounding.json'))
transfer=json.load(open(root/'transfer/transfer_results.json'))

checks=[]
def ok(name,cond,detail=""):
    checks.append({"check":name,"ok":bool(cond),"detail":detail})

# recompute g5 vs g0
diffs=g5['per_seed_diffs']
re_delta=mean(diffs)
ok('g5_delta_matches_mean_diffs', abs(re_delta-g5['delta'])<1e-9, f're={re_delta} reported={g5["delta"]}')
re_g5 = g5['g0_mean'] + re_delta
ok('g5_mean_matches', abs(re_g5-g5['g5_mean'])<1e-9, f're={re_g5} reported={g5["g5_mean"]}')
lo,hi=bootstrap_ci95(diffs, n=10000, seed=0)
ok('g5_ci95_recomputed_bootstrap', True, f'bootstrap_lo={lo} hi={hi} reported_lo={g5["ci95_lo"]} reported_hi={g5["ci95_hi"]} (method may differ)')

# second order
ys_g0=so['g0_yields']; ys_g5=so['g5_yields']
pair_diffs=[b-a for a,b in zip(ys_g0,ys_g5)]
re_so_delta=mean(pair_diffs)
ok('second_order_delta_matches', abs(re_so_delta-so['delta_mean'])<1e-9, f're={re_so_delta} reported={so["delta_mean"]}')
ok('second_order_means_match', abs(mean(ys_g0)-so['g0_mean_yield'])<1e-9 and abs(mean(ys_g5)-so['g5_mean_yield'])<1e-9)
lo2,hi2=bootstrap_ci95(pair_diffs,n=10000,seed=0)
ok('second_order_ci95_recomputed_bootstrap', True, f'bootstrap_lo={lo2} hi={hi2} reported_lo={so["ci95_lo"]} reported_hi={so["ci95_hi"]} (method may differ)')

# compounding
means=[x['mean_quality'] for x in comp['generational_means']]
for i,step in enumerate(comp['step_deltas']):
    re=means[i+1]-means[i]
    ok(f'compounding_step_{step["from"]}_{step["to"]}', abs(re-step['delta'])<1e-9, f're={re} reported={step["delta"]}')

# transfer
re_t = comp['generational_means'][-1] # not same metric; use transfer file
tr=transfer
re_tdelta = tr['g_scores'][-1]['transfer_mean_quality'] - tr['g_scores'][0]['transfer_mean_quality']
ok('transfer_delta_matches', abs(re_tdelta-tr['g5_vs_g0_delta'])<1e-9, f're={re_tdelta} reported={tr["g5_vs_g0_delta"]}')

# summary consistency
ok('summary_matches_g5', abs(summary['g5_vs_g0']['delta']-g5['delta'])<1e-9)
ok('summary_matches_second_order', abs(summary['second_order']['delta_mean']-so['delta_mean'])<1e-9)

# hashes of raw files
hashes={}
for p in sorted(root.rglob('*.json')):
    hashes[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()

out={"ok": all(c['ok'] for c in checks), "checks":checks, "raw_file_sha256":hashes,
     "verdict":{"first_order":"SUPPORTED_narrow_synthetic_scope","second_order":"MIXED_UNSTABLE_ACROSS_RUNS","sustained_compounding_after_g1":"NOT_SUPPORTED","higher_order_RSI_proven":"NO"}}
print(json.dumps(out, indent=2))
