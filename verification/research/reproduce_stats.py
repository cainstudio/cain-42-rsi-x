#!/usr/bin/env python3
"""Recompute key reported statistics from stored artifacts (no new observations)."""
from __future__ import annotations
import json, hashlib
from pathlib import Path

root = Path(__file__).resolve().parents[2]

def load(rel):
    return json.loads((root/rel).read_text())

def sha(rel):
    return hashlib.sha256((root/rel).read_bytes()).hexdigest()

def main():
    summary = load('reports/summary.json')
    comp = load('results/statistics/generational_comparison.json')
    g5 = load('results/statistics/g5_vs_g0.json')
    so = load('results/statistics/second_order.json')
    g0_eval = load('generations/G0/evaluation.json')
    g5_eval = load('generations/G5/evaluation.json')

    checks = []
    def ok(name, cond, detail=""):
        checks.append({"check":name,"ok":bool(cond),"detail":detail})
        print(("PASS" if cond else "FAIL") + f"  {name}  {detail}")

    ok('summary.g0_mean == comp[0].mean_quality', abs(summary['g0_mean'] - comp[0]['mean_quality']) < 1e-9,
       f"summary={summary['g0_mean']} comp={comp[0]['mean_quality']}")
    ok('summary.g5_mean == comp[-1].mean_quality', abs(summary['g5_mean'] - comp[-1]['mean_quality']) < 1e-9,
       f"summary={summary['g5_mean']} comp={comp[-1]['mean_quality']}")
    ok('summary.g0_mean == G0.evaluation.sealed.mean_quality', abs(summary['g0_mean'] - g0_eval['sealed']['mean_quality']) < 1e-9)
    ok('summary.g5_mean == G5.evaluation.sealed.mean_quality', abs(summary['g5_mean'] - g5_eval['sealed']['mean_quality']) < 1e-9)
    ok('g5_vs_g0.delta == g5_mean-g0_mean', abs(g5['delta'] - (g5['g5_mean']-g5['g0_mean'])) < 1e-9)
    # recompute mean of per-seed diffs
    diffs = g5.get('per_seed_diffs', [])
    if diffs:
        recomputed = sum(diffs)/len(diffs)
        ok('g5_vs_g0.delta == mean(per_seed_diffs)', abs(recomputed - g5['delta']) < 1e-9,
           f"recomputed={recomputed} reported={g5['delta']}")
    ok('second_order delta == g5_mean_yield-g0_mean_yield', abs(so['delta_mean'] - (so['g5_mean_yield']-so['g0_mean_yield'])) < 1e-9)

    for who in ('g0', 'g5'):
        raw = so[f'{who}_yields']
        ok(f'second_order {who}_mean_yield == mean({who}_yields)', len(raw) == so['n_meta_episodes'] and abs(sum(raw)/len(raw) - so[f'{who}_mean_yield']) < 1e-9)
    paired = [b - a for a, b in zip(so['g0_yields'], so['g5_yields'], strict=True)]
    ok('second_order delta == mean of paired raw differences', abs(sum(paired)/len(paired) - so['delta_mean']) < 1e-9)

    # no new observations generated
    result = {
        'ok': all(c['ok'] for c in checks),
        'n_checks': len(checks),
        'n_failed': sum(1 for c in checks if not c['ok']),
        'checks': checks,
        'artifacts_hashed': {
            'reports/summary.json': sha('reports/summary.json'),
            'results/statistics/generational_comparison.json': sha('results/statistics/generational_comparison.json'),
            'results/statistics/g5_vs_g0.json': sha('results/statistics/g5_vs_g0.json'),
        },
        'note': 'Recomputed from stored artifacts only; no experiments rerun, no observations generated.'
    }
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['ok'] else 1)

if __name__ == '__main__':
    main()
