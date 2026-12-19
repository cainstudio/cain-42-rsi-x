#!/usr/bin/env python3
"""SO2 validated-yield confirmatory study (preregistered).

Run ONLY from the committed revision recorded in COMMIT_BEFORE_DATA.md.
Writes results under experiments/so2_validated_confirmatory/ and does not modify G0-G10 artifacts.
"""
from __future__ import annotations
import argparse, json, math, os, random, statistics, sys
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_mechanism, evaluate_policy, make_task_suite
from improver.self_modification.self_modify import propose_policy_mutation, DEFAULT_POLICY

BASE_MECH = {"id": "baseline", "strategy": "epsilon_greedy", "epsilon": 0.3,
             "ucb_c": 1.0, "prior": 0.5, "warmup": 1, "kind": "param"}


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def sd(xs):
    return statistics.stdev(xs) if len(xs) > 1 else 0.0


def bootstrap_ci(xs, n=5000, alpha=0.05, seed=0):
    rng = random.Random(seed)
    if not xs:
        return (0.0, 0.0, 0.0)
    means = []
    for _ in range(n):
        sample = [xs[rng.randrange(len(xs))] for _ in range(len(xs))]
        means.append(mean(sample))
    means.sort()
    return (mean(xs), means[int((alpha / 2) * n)], means[int((1 - alpha / 2) * n) - 1])


def permutation_p_two_sided(a, b, n=10000, seed=0):
    """Deterministic paired sign-flip permutation p for mean(a-b) != 0."""
    rng = random.Random(seed)
    diffs = [a[i] - b[i] for i in range(len(a))]
    obs = abs(mean(diffs))
    extreme = 0
    for _ in range(n):
        s = 0.0
        for d in diffs:
            s += d if rng.random() < 0.5 else -d
        if abs(s / len(diffs)) >= obs - 1e-12:
            extreme += 1
    return extreme / n


def paired_normal_p_two_sided(a, b):
    diffs = [a[i] - b[i] for i in range(len(a))]
    s = sd(diffs)
    se = s / math.sqrt(len(diffs)) if len(diffs) > 1 else 1e-9
    t = mean(diffs) / se if se else 0.0
    return t, math.erfc(abs(t) / math.sqrt(2))


def holm(pvals, alpha=0.05):
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    running = 0.0
    for rank, idx in enumerate(order):
        val = (m - rank) * pvals[idx]
        running = max(running, val)
        adj[idx] = min(1.0, running)
    return adj


def cap_policy(p, discovery_budget, eval_budget, max_invention=4):
    q = dict(p)
    q["discovery_budget"] = int(discovery_budget)
    q["eval_budget"] = int(eval_budget)
    q["invention_quota"] = min(int(q.get("invention_quota", 2)), max_invention, int(discovery_budget))
    q["inner_selection"] = q.get("inner_selection", "dev")
    return q


def screen_policies(args):
    rng = random.Random(20261219)
    candidates = propose_policy_mutation(DEFAULT_POLICY, rng, n=args.screen_candidates)
    out = []
    for c in candidates:
        c = cap_policy(c, args.discovery_budget, args.eval_budget)
        vals = []
        for k in range(args.screen_episodes):
            res = evaluate_policy(c, salt=f"so2_screen_{c['id']}_{k}",
                                  dev_per_domain=args.dev_per_domain, seeds=[0])
            vals.append(res["improvement"])
        out.append({"policy": c, "screen_yields": vals, "screen_mean": mean(vals)})
    out.sort(key=lambda x: x["screen_mean"], reverse=True)
    return out


def evaluate_one(policy, label, ep, args, discovery_budget=None):
    q = cap_policy(policy, discovery_budget or args.discovery_budget, args.eval_budget)
    disc_res = evaluate_policy(q, salt=f"so2_confirm_{label}_{ep}",
                               dev_per_domain=args.dev_per_domain, seeds=[0])
    val_tasks = make_task_suite(f"so2_val_{ep}", "confirm", args.val_per_domain,
                                budget=args.eval_budget)
    val_seeds = list(range(args.val_seeds))
    base_res = evaluate_mechanism(BASE_MECH, val_tasks, val_seeds)
    best_res = evaluate_mechanism(disc_res["best_mechanism"], val_tasks, val_seeds)
    base_val = base_res["mean_quality"]
    best_val = best_res["mean_quality"]
    val_oracle = base_res["oracle_calls"] + best_res["oracle_calls"]
    disc_oracle = disc_res.get("oracle_calls", 0)
    return {
        "label": label,
        "episode": ep,
        "policy_id": q.get("id"),
        "discovery_budget": q["discovery_budget"],
        "eval_budget": q["eval_budget"],
        "inner_selection": q["inner_selection"],
        "in_sample_yield": disc_res["improvement"],
        "accepted": disc_res["accepted"],
        "discovery_oracle_calls": disc_oracle,
        "best_mechanism_id": disc_res["best_mechanism"].get("id"),
        "base_val": base_val,
        "best_val": best_val,
        "validated_yield": best_val - base_val,
        "val_tasks": len(val_tasks),
        "val_seeds": val_seeds,
        "val_oracle_calls": val_oracle,
        "total_oracle_calls": disc_oracle + val_oracle,
    }


def group_summary(rows, label):
    rs = [r for r in rows if r["label"] == label]
    vs = [r["validated_yield"] for r in rs]
    ins = [r["in_sample_yield"] for r in rs]
    return {
        "n": len(rs),
        "validated_yield_mean": mean(vs),
        "validated_yield_sd": sd(vs),
        "validated_yield_ci95_boot": bootstrap_ci(vs),
        "in_sample_yield_mean": mean(ins),
        "in_sample_yield_sd": sd(ins),
        "mean_discovery_oracle_calls": mean([r["discovery_oracle_calls"] for r in rs]),
        "mean_val_oracle_calls": mean([r["val_oracle_calls"] for r in rs]),
        "mean_total_oracle_calls": mean([r["total_oracle_calls"] for r in rs]),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", type=int, default=72)
    ap.add_argument("--screen-candidates", type=int, default=8)
    ap.add_argument("--screen-episodes", type=int, default=3)
    ap.add_argument("--discovery-budget", type=int, default=24)
    ap.add_argument("--eval-budget", type=int, default=16)
    ap.add_argument("--dev-per-domain", type=int, default=3)
    ap.add_argument("--val-per-domain", type=int, default=6)
    ap.add_argument("--val-seeds", type=int, default=3)
    ap.add_argument("--out", default="experiments/so2_validated_confirmatory/results.json")
    args = ap.parse_args()
    if args.episodes < 72:
        print("ERROR: preregistration requires N >= 72 paired episodes", file=sys.stderr)
        sys.exit(2)

    screen = screen_policies(args)
    selected = screen[0]["policy"]
    random_rng = random.Random(20261220)
    random_policy = cap_policy(propose_policy_mutation(DEFAULT_POLICY, random_rng, n=1)[0],
                               args.discovery_budget, args.eval_budget)

    frozen = cap_policy(DEFAULT_POLICY, args.discovery_budget, args.eval_budget)
    frozen["id"] = "policy_g0_frozen"
    no_change = cap_policy(DEFAULT_POLICY, args.discovery_budget, args.eval_budget)
    no_change["id"] = "policy_no_change"
    extra = cap_policy(DEFAULT_POLICY, args.discovery_budget * 2, args.eval_budget)
    extra["id"] = "policy_g0_extra_compute"

    configs = [
        ("frozen_g0", frozen, args.discovery_budget),
        ("selected_improver", selected, args.discovery_budget),
        ("random_policy", random_policy, args.discovery_budget),
        ("no_change", no_change, args.discovery_budget),
        ("extra_compute", extra, args.discovery_budget * 2),
    ]

    rows = []
    for ep in range(args.episodes):
        for label, pol, db in configs:
            rows.append(evaluate_one(pol, label, ep, args, discovery_budget=db))

    labels = [c[0] for c in configs]
    agg = {label: group_summary(rows, label) for label in labels}

    primary_pairs = [
        ("selected_minus_frozen_g0", "selected_improver", "frozen_g0"),
        ("selected_minus_random", "selected_improver", "random_policy"),
        ("selected_minus_no_change", "selected_improver", "no_change"),
    ]
    by_label = {lab: [r["validated_yield"] for r in rows if r["label"] == lab] for lab in labels}
    primaries = []
    for name, a, b in primary_pairs:
        av, bv = by_label[a], by_label[b]
        diffs = [av[i] - bv[i] for i in range(len(av))]
        t, p_norm = paired_normal_p_two_sided(av, bv)
        p_perm = permutation_p_two_sided(av, bv, seed=1701 + len(primaries))
        primaries.append({
            "comparison": name,
            "mean_delta": mean(diffs),
            "sd_delta": sd(diffs),
            "ci95_boot": bootstrap_ci(diffs, seed=2601 + len(primaries)),
            "paired_t_normal_approx": t,
            "p_two_sided_normal_approx": p_norm,
            "p_two_sided_permutation": p_perm,
        })
    adj = holm([p["p_two_sided_permutation"] for p in primaries])
    for p, a in zip(primaries, adj):
        p["holm_adjusted_p"] = a

    supported = all(
        p["mean_delta"] > 0 and p["ci95_boot"][1] > 0 and p["holm_adjusted_p"] < 0.05
        for p in primaries
    )
    agg["primary_validated_yield_comparisons"] = primaries
    agg["holm_family_alpha"] = 0.05
    agg["decision"] = {
        "supported": supported,
        "claim": "validated-yield second-order improver benefit supported (this harness)" if supported
                 else "INCONCLUSIVE / NOT SUPPORTED",
    }
    extra_delta = [by_label["extra_compute"][i] - by_label["frozen_g0"][i]
                   for i in range(len(by_label["extra_compute"]))]
    agg["secondary_extra_compute_minus_frozen_g0"] = {
        "mean_delta": mean(extra_delta),
        "ci95_boot": bootstrap_ci(extra_delta, seed=4711),
    }

    out = {
        "meta": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "git_commit": os.popen("git -C " + str(ROOT) + " rev-parse HEAD").read().strip(),
            "argv": sys.argv,
            "preregistration": "experiments/so2_validated_confirmatory/PREREGISTRATION.md",
            "power_analysis": "experiments/so2_validated_confirmatory/POWER_ANALYSIS.md",
        },
        "config": vars(args),
        "screening": screen,
        "selected_policy": selected,
        "random_policy": random_policy,
        "rows": rows,
        "aggregate": agg,
    }
    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2))
    out_path.with_name("summary.json").write_text(json.dumps({
        "meta": out["meta"],
        "config": out["config"],
        "selected_policy_id": selected.get("id"),
        "random_policy_id": random_policy.get("id"),
        "aggregate": agg,
    }, indent=2))
    print(json.dumps({
        "out": str(out_path),
        "decision": agg["decision"],
        "primaries": primaries,
        "extra_compute": agg["secondary_extra_compute_minus_frozen_g0"],
    }, indent=2))


if __name__ == "__main__":
    main()
