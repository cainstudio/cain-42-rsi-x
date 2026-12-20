#!/usr/bin/env python3
"""Preregistered pilot: fresh sealed-holdout re-evaluation of published G0/G5/G10 mechanisms.

NOT a proof of RSI/second-order/higher-order RSI. Uses existing mechanisms and evaluator.
"""
from __future__ import annotations
import json, hashlib, random, sys, os, platform, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.evaluator import make_task_suite, solve_task  # noqa

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())

def mean(xs):
    return sum(xs)/len(xs) if xs else 0.0

def paired_bootstrap_ci(deltas, n=5000, seed=999):
    rng = random.Random(seed)
    m = len(deltas)
    stats = []
    for _ in range(n):
        samp = [deltas[rng.randrange(m)] for _ in range(m)]
        stats.append(mean(samp))
    stats.sort()
    lo = stats[int(0.025*n)]
    hi = stats[int(0.975*n)]
    return {"mean": mean(deltas), "ci95_lo": lo, "ci95_hi": hi, "n": m, "bootstrap_n": n, "bootstrap_seed": seed}

def eval_mechanism(mech, tasks, seeds):
    per_seed = []
    for seed in seeds:
        task_results = []
        for t in tasks:
            r = solve_task(t, mech, seed)
            task_results.append(r)
        seed_mean = mean([r["normalized"] for r in task_results])
        per_seed.append({"seed": seed, "mean_normalized": seed_mean, "n_tasks": len(task_results),
                         "mean_quality": mean([r["quality"] for r in task_results]),
                         "mean_regret": mean([r["regret"] for r in task_results])})
    return per_seed

def main():
    pre = json.loads((Path(__file__).parent/"preregistration.json").read_text())
    hold = pre["holdout"]
    seeds = pre["seeds"]
    tasks = make_task_suite(hold["salt"], hold["split"], hold["per_domain"], hold["budget"])
    mechanisms = {}
    for g in ["G0","G5","G10"]:
        mechanisms[g] = json.loads((ROOT/f"generations/{g}/mechanism.json").read_text())

    results = {"preregistration": pre, "environment": {
        "python": sys.version, "platform": platform.platform(), "cwd": os.getcwd(),
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    }, "task_suite": {"n_tasks": len(tasks), "salt": hold["salt"], "split": hold["split"],
                      "per_domain": hold["per_domain"], "budget": hold["budget"],
                      "task_uids": [t.uid for t in tasks]}, "mechanisms": {}, "comparisons": {}}

    per_seed_means = {}
    for name, mech in mechanisms.items():
        ps = eval_mechanism(mech, tasks, seeds)
        per_seed_means[name] = [x["mean_normalized"] for x in ps]
        results["mechanisms"][name] = {
            "mechanism_id": mech.get("id"),
            "kind": mech.get("kind"),
            "mechanism_sha256": sha256_bytes(json.dumps(mech, sort_keys=True).encode()),
            "per_seed": ps,
            "mean_over_seeds": mean(per_seed_means[name]),
        }

    # paired comparisons
    for a,b in [("G10","G0"),("G5","G0"),("G10","G5")]:
        deltas = [x-y for x,y in zip(per_seed_means[a], per_seed_means[b])]
        results["comparisons"][f"{a}_minus_{b}"] = paired_bootstrap_ci(deltas)

    # decision (exploratory pilot rule)
    g10vsg0 = results["comparisons"]["G10_minus_G0"]
    ci_excludes_0 = g10vsg0["ci95_lo"] > 0 or g10vsg0["ci95_hi"] < 0
    results["decision"] = {
        "primary_endpoint": "mean_normalized_quality_on_fresh_sealed_holdout",
        "g10_minus_g0_mean": g10vsg0["mean"],
        "g10_minus_g0_ci95": [g10vsg0["ci95_lo"], g10vsg0["ci95_hi"]],
        "ci_excludes_zero": ci_excludes_0,
        "pilot_rule_pass": bool(g10vsg0["mean"] > 0 and g10vsg0["ci95_lo"] > 0),
        "verdict": "SUPPORTED_FOR_PILOT_HOLDOUT_ONLY" if (g10vsg0["mean"] > 0 and g10vsg0["ci95_lo"] > 0) else ("INCONCLUSIVE" if (g10vsg0["ci95_lo"] <= 0 <= g10vsg0["ci95_hi"]) else "NOT_SUPPORTED"),
        "interpretation": "This is a pilot re-evaluation of existing mechanisms on a fresh holdout. It is NOT evidence of second-order or higher-order RSI, not autonomous invention, and not independent external replication."
    }

    out = Path(__file__).parent/"result.json"
    out.write_text(json.dumps(results, indent=2))
    print(json.dumps({"verdict": results["decision"]["verdict"], "g10_minus_g0": g10vsg0, "means": {k:v["mean_over_seeds"] for k,v in results["mechanisms"].items()}}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
