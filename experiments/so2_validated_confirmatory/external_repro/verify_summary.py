#!/usr/bin/env python3
"""Recompute SO2 summary from raw results without importing CAIN code or conclusions."""
from __future__ import annotations
import json, math, random, statistics, sys
from pathlib import Path

PRIMARY = [
    ("selected_minus_frozen_g0", "selected_improver", "frozen_g0"),
    ("selected_minus_random", "selected_improver", "random_policy"),
    ("selected_minus_no_change", "selected_improver", "no_change"),
]
TOL = 1e-9


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def sd(xs):
    return statistics.stdev(xs) if len(xs) > 1 else 0.0


def boot_ci(xs, n=5000, seed=0):
    rng = random.Random(seed)
    ms = []
    for _ in range(n):
        ms.append(mean([xs[rng.randrange(len(xs))] for _ in range(len(xs))]))
    ms.sort()
    return (mean(xs), ms[int(0.025 * n)], ms[int(0.975 * n) - 1])


def perm_p(a, b, n=10000, seed=0):
    rng = random.Random(seed)
    d = [a[i] - b[i] for i in range(len(a))]
    obs = abs(mean(d))
    cnt = 0
    for _ in range(n):
        s = sum(x if rng.random() < 0.5 else -x for x in d)
        if abs(s / len(d)) >= obs - 1e-12:
            cnt += 1
    return cnt / n


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj = [0.0] * len(ps)
    run = 0.0
    for rank, idx in enumerate(order):
        run = max(run, (len(ps) - rank) * ps[idx])
        adj[idx] = min(1.0, run)
    return adj


def close(a, b, tol=TOL):
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    return abs(float(a) - float(b)) <= tol


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: verify_summary.py results.json summary.json", file=sys.stderr)
        return 2
    raw = json.loads(Path(sys.argv[1]).read_text())
    summary = json.loads(Path(sys.argv[2]).read_text())
    rows = raw["rows"]
    sa = summary["aggregate"]
    errors = []

    by = {lab: [r["validated_yield"] for r in rows if r["label"] == lab]
          for lab in {r["label"] for r in rows}}
    for label, vals in by.items():
        if label not in sa:
            errors.append(f"missing group {label}")
            continue
        g = sa[label]
        checks = [
            ("validated_yield_mean", mean(vals), g["validated_yield_mean"]),
            ("validated_yield_sd", sd(vals), g["validated_yield_sd"]),
            ("validated_yield_ci95_boot", boot_ci(vals), g["validated_yield_ci95_boot"]),
        ]
        for name, got, published in checks:
            if not close(got, published, 1e-8):
                errors.append(f"{label}.{name}: recomputed={got} published={published}")

    primaries = sa.get("primary_validated_yield_comparisons", [])
    if len(primaries) != len(PRIMARY):
        errors.append("primary comparison count mismatch")
    else:
        pvals = []
        deltas = []
        cis = []
        for entry, (name, lab_a, lab_b) in zip(primaries, PRIMARY):
            if entry["comparison"] != name:
                errors.append(f"comparison order mismatch: {entry['comparison']}")
            a, b = by[lab_a], by[lab_b]
            d = [a[i] - b[i] for i in range(len(a))]
            p = perm_p(a, b, seed=1701 + len(pvals))
            ci = boot_ci(d, seed=2601 + len(pvals))
            for field, got in (("mean_delta", mean(d)), ("sd_delta", sd(d)),
                               ("ci95_boot", ci), ("p_two_sided_permutation", p)):
                if not close(got, entry[field], 1e-8):
                    errors.append(f"{name}.{field}: recomputed={got} published={entry[field]}")
            pvals.append(p)
            deltas.append(mean(d))
            cis.append(ci)
        adjusted = holm(pvals)
        for entry, adj in zip(primaries, adjusted):
            if not close(adj, entry["holm_adjusted_p"], 1e-8):
                errors.append(f"{entry['comparison']}.holm_adjusted_p: recomputed={adj} published={entry['holm_adjusted_p']}")
        expected_supported = all(d > 0 and ci[1] > 0 and p < 0.05
                                 for d, ci, p in zip(deltas, cis, adjusted))
        if expected_supported != sa["decision"]["supported"]:
            errors.append(f"decision mismatch: recomputed={expected_supported} published={sa['decision']['supported']}")

    print(json.dumps({"ok": not errors, "n_errors": len(errors), "errors": errors}, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
