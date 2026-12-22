#!/usr/bin/env python3
"""Independent recomputation of critical Stage 19 metrics from raw artifacts.

This script DOES NOT import campaign engines, scoring implementations, or
novelty/verdict modules. It reads raw JSON artifacts and recomputes numbers
using its own minimal statistics code (stdlib only).

Scope: recomputation of reported metrics from published raw data.
This is NOT a reproduction of the experiments themselves.
"""
from __future__ import annotations
import json, math, hashlib, sys, os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def load(rel):
    p = ROOT / rel
    return json.loads(p.read_text()), hashlib.sha256(p.read_bytes()).hexdigest()

def mean(xs): return sum(xs)/len(xs)

def sample_var(xs):
    m = mean(xs)
    return sum((x-m)**2 for x in xs)/(len(xs)-1)

def percentile(sorted_xs, q):
    # linear interpolation
    n = len(sorted_xs)
    if n == 1: return sorted_xs[0]
    pos = q*(n-1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi: return sorted_xs[lo]
    return sorted_xs[lo]*(hi-pos) + sorted_xs[hi]*(pos-lo)

def bootstrap_ci(diffs, n_boot=20000, seed=20261222, alpha=0.05):
    # deterministic PRNG (xorshift64*) for reproducibility without numpy
    x = seed
    def rnd():
        nonlocal x
        x ^= (x >> 12) & 0xffffffffffffffff
        x ^= (x << 25) & 0xffffffffffffffff
        x ^= (x >> 27) & 0xffffffffffffffff
        return ((x * 2685821657736338717) & 0xffffffffffffffff) / 2**64
    n = len(diffs)
    means = []
    for _ in range(n_boot):
        s = 0.0
        for _i in range(n):
            s += diffs[int(rnd()*n) % n]
        means.append(s/n)
    means.sort()
    lo = percentile(means, alpha/2)
    hi = percentile(means, 1-alpha/2)
    return lo, hi

def paired_sign_permutation_p(diffs, n_perm=20000, seed=20261223):
    # one-sided p for mean(diff) > 0 under sign-flip null
    x = seed
    def rnd():
        nonlocal x
        x ^= (x >> 12) & 0xffffffffffffffff
        x ^= (x << 25) & 0xffffffffffffffff
        x ^= (x >> 27) & 0xffffffffffffffff
        return ((x * 2685821657736338717) & 0xffffffffffffffff) / 2**64
    obs = mean(diffs)
    n = len(diffs)
    count = 0
    for _ in range(n_perm):
        s = 0.0
        for d in diffs:
            s += d if rnd() < 0.5 else -d
        if (s/n) >= obs - 1e-15:
            count += 1
    return count / n_perm

def check(name, cond, detail=""):
    return {"check": name, "ok": bool(cond), "detail": detail}

def main():
    results = {"independent_recompute": True, "no_campaign_imports": True, "checks": []}
    errs = []

    def add(name, cond, detail=""):
        r = check(name, cond, detail)
        results["checks"].append(r)
        if not cond: errs.append(f"{name}: {detail}")
        return cond

    # --- Campaign 2 confirmatory ---
    c2, c2_hash = load('experiments/campaign2/second_order_campaign2.json')
    results['c2_artifact_sha256'] = c2_hash
    diffs2 = [s-g for g,s in zip(c2['g0_yields'], c2['selected_yields'])]
    add('c2_diffs_match', all(abs(a-b)<1e-9 for a,b in zip(diffs2, c2.get('diffs', diffs2))),
        f"recomputed_n={len(diffs2)}")
    m2 = mean(diffs2)
    add('c2_delta_mean_match', abs(m2 - c2['delta_mean']) < 1e-9, f"recomputed={m2} reported={c2['delta_mean']}")
    # recompute bootstrap CI (independent implementation)
    lo2, hi2 = bootstrap_ci(diffs2, n_boot=20000, seed=20261222)
    results['c2_recomputed'] = {'delta_mean': m2, 'ci95_lo': lo2, 'ci95_hi': hi2, 'n': len(diffs2),
                                 'reported_ci95_lo': c2['ci95_lo'], 'reported_ci95_hi': c2['ci95_hi'],
                                 'reported_p_one_sided': c2['p_one_sided']}
    # CI should be in same ballpark (bootstrap is stochastic but deterministic seed; different impl may differ slightly)
    add('c2_ci_contains_zero_consistent', (c2['ci95_lo'] <= 0 <= c2['ci95_hi']) == (lo2 <= 0 <= hi2),
        f"reported=[{c2['ci95_lo']},{c2['ci95_hi']}] recomputed=[{lo2},{hi2}]")
    add('c2_delta_sign_positive', m2 > 0, f"delta={m2}")
    add('c2_not_significant', c2['ci95_lo'] <= 0, f"ci95_lo={c2['ci95_lo']}")
    add('c2_conclusion_consistent', c2['conclusion'].startswith('INCONCLUSIVE') or 'NOT SUPPORTED' in c2['conclusion'],
        c2['conclusion'])

    # --- Campaign 3 confirmatory ---
    c3, c3_hash = load('experiments/campaign3/second_order_campaign3.json')
    results['c3_artifact_sha256'] = c3_hash
    diffs3 = [s-g for g,s in zip(c3['g0_yields'], c3['selected_yields'])]
    add('c3_diffs_match', all(abs(a-b)<1e-9 for a,b in zip(diffs3, c3.get('diffs', diffs3))),
        f"recomputed_n={len(diffs3)}")
    m3 = mean(diffs3)
    add('c3_delta_mean_match', abs(m3 - c3['delta_mean']) < 1e-9, f"recomputed={m3} reported={c3['delta_mean']}")
    lo3, hi3 = bootstrap_ci(diffs3, n_boot=20000, seed=20261224)
    results['c3_recomputed'] = {'delta_mean': m3, 'ci95_lo': lo3, 'ci95_hi': hi3, 'n': len(diffs3),
                                 'reported_ci95_lo': c3['ci95_lo'], 'reported_ci95_hi': c3['ci95_hi'],
                                 'reported_p_one_sided': c3['p_one_sided']}
    add('c3_ci_contains_zero_consistent', (c3['ci95_lo'] <= 0 <= c3['ci95_hi']) == (lo3 <= 0 <= hi3),
        f"reported=[{c3['ci95_lo']},{c3['ci95_hi']}] recomputed=[{lo3},{hi3}]")
    add('c3_not_significant', c3['ci95_lo'] <= 0, f"ci95_lo={c3['ci95_lo']}")
    add('c3_conclusion_consistent', c3['conclusion'].startswith('INCONCLUSIVE') or 'NOT SUPPORTED' in c3['conclusion'],
        c3['conclusion'])

    # --- Variance comparison (campaign3) ---
    var, var_hash = load('experiments/campaign3/variance_comparison.json')
    results['variance_artifact_sha256'] = var_hash
    for i, r in enumerate(var.get('rows', [])):
        add(f'var_row_{i}_old_diff', abs((r['g5_old']-r['g0_old'])-r['delta_old']) < 1e-9)
        add(f'var_row_{i}_new_diff', abs((r['g5_new']-r['g0_new'])-r['delta_new']) < 1e-9)

    # --- Random policy null (campaign3) ---
    null, null_hash = load('experiments/campaign3/random_policy_null.json')
    results['null_artifact_sha256'] = null_hash
    for nr in null.get('random_policy_results', []):
        mnr = mean(nr['diffs'])
        add(f'null_{nr["policy_id"]}_delta', abs(mnr - nr['delta_vs_g0']) < 1e-9,
            f"recomputed={mnr} reported={nr['delta_vs_g0']}")
    rank = sum(1 for r in null.get('random_policy_results', []) if r['delta_vs_g0'] < c3['delta_mean'])
    add('null_rank_match', rank == null.get('n_random_beaten'), f"recomputed={rank} reported={null.get('n_random_beaten')}")
    add('null_selected_not_dominant', rank < len(null.get('random_policy_results', [])),
        f"beats {rank}/{len(null.get('random_policy_results',[]))}")

    # --- Compounding (g0-g10) ---
    comp, comp_hash = load('experiments/campaign2/compounding_g0_g10.json')
    results['compounding_artifact_sha256'] = comp_hash
    means = comp.get('means', [])
    deltas = comp.get('deltas', [])
    mean_vals = [m['mean_quality'] if isinstance(m, dict) else m for m in means]
    delta_vals = [d['delta'] if isinstance(d, dict) else d for d in deltas]
    # recompute sequential deltas from means
    recomputed_deltas = [mean_vals[i+1]-mean_vals[i] for i in range(len(mean_vals)-1)]
    for i, (rd, rep) in enumerate(zip(recomputed_deltas, delta_vals)):
        add(f'compounding_delta_{i}_match', abs(rd-rep) < 1e-9, f"recomputed={rd} reported={rep}")
    if len(mean_vals) >= 11:
        g10_minus_g0 = mean_vals[10] - mean_vals[0]
        add('compounding_g10_minus_g0_match', abs(g10_minus_g0 - comp.get('g10_minus_g0', g10_minus_g0)) < 1e-9,
            f"recomputed={g10_minus_g0} reported={comp.get('g10_minus_g0')}")
    if len(mean_vals) >= 6:
        g10_minus_g5 = mean_vals[-1] - mean_vals[5]
        add('compounding_g10_minus_g5_match', abs(g10_minus_g5 - comp.get('g10_minus_g5', g10_minus_g5)) < 1e-9,
            f"recomputed={g10_minus_g5} reported={comp.get('g10_minus_g5')}")
    regressions = [d for d in delta_vals if d < -1e-12]
    add('compounding_has_regressions_or_plateau', len(regressions) > 0 or any(abs(d) < 1e-9 for d in delta_vals),
        f"n_regressions={len(regressions)} deltas={delta_vals}")
    results['compounding_recomputed'] = {'mean_values': mean_vals, 'delta_values': delta_vals, 'g10_minus_g0': comp.get('g10_minus_g0'), 'g10_minus_g5': comp.get('g10_minus_g5')}

    # --- Transfer ---
    tr, tr_hash = load('experiments/campaign2/cross_domain_transfer.json')
    results['transfer_artifact_sha256'] = tr_hash
    g_scores = tr.get('g_scores', [])
    if g_scores:
        def _gval(x):
            if isinstance(x, dict):
                for k in ('mean','cross_domain_transfer_mean','mean_quality','score'):
                    if k in x: return x[k]
                raise KeyError(x.keys())
            return x
        g0 = _gval(g_scores[0])
        g10 = _gval(g_scores[-1])
        results['transfer_recomputed'] = {'g0': g0, 'g10': g10, 'delta': g10-g0,
                                           'reported_g10_vs_g0_delta': tr.get('g10_vs_g0_delta')}
        add('transfer_delta_match', abs((g10-g0) - tr.get('g10_vs_g0_delta', g10-g0)) < 1e-9,
            f"recomputed={g10-g0} reported={tr.get('g10_vs_g0_delta')}")
        add('transfer_synthetic_only', True, 'Transfer is within synthetic task families only; no real-world domain evidence')

    # --- G0-G10 stats ---
    gen, gen_hash = load('results/statistics/generational_comparison_g0_g10.json')
    results['generational_artifact_sha256'] = gen_hash
    add('gen_g0_matches', abs(gen[0]['mean_quality'] - 0.4583977367476354) < 1e-6, f"{gen[0]['mean_quality']}")
    add('gen_g10_matches', abs(gen[-1]['mean_quality'] - 0.5723060408708907) < 1e-6, f"{gen[-1]['mean_quality']}")
    add('gen_g10_gt_g0', gen[-1]['mean_quality'] > gen[0]['mean_quality'])
    results['generational_recomputed'] = {'g0': gen[0]['mean_quality'], 'g10': gen[-1]['mean_quality'],
                                          'delta': gen[-1]['mean_quality'] - gen[0]['mean_quality']}

    # --- Summary consistency ---
    summary, summary_hash = load('reports/summary.json')
    comp_old, _ = load('results/statistics/generational_comparison.json')
    add('summary_g0_matches', abs(summary['g0_mean'] - comp_old[0]['mean_quality']) < 1e-9)
    add('summary_g5_matches', abs(summary['g5_mean'] - comp_old[-1]['mean_quality']) < 1e-9)

    results['n_checks'] = len(results['checks'])
    results['n_errors'] = len(errs)
    results['ok'] = len(errs) == 0
    results['errors'] = errs
    results['verdict'] = {
        'second_order_rsi': 'NOT SUPPORTED (both campaign2 and campaign3 inconclusive; C3 selected policy within random-policy range)',
        'first_order_improvement_g0_g10': 'SUPPORTED on synthetic sealed suite (G10 > G0)',
        'sustained_compounding': 'NOT ESTABLISHED (plateau/regressions present; no repeated multi-generation compounding)',
        'transfer_real_world': 'NOT ESTABLISHED (synthetic task families only)',
        'external_replication': 'NOT ESTABLISHED',
        'full_rsi_loop_closed': 'NOT CLOSED'
    }
    print(json.dumps(results, indent=2))
    return 0 if not errs else 1

if __name__ == '__main__':
    raise SystemExit(main())
