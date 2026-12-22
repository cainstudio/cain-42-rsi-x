#!/usr/bin/env python3
"""Stage 18 F1: standalone re-application of the RSI-SO-1 preregistered rule to the published raw rows.
Standard library only; no CAIN code and no audit-kit code is imported (own t distribution below).
Usage: python3 -I -B F1_rso1_rule_check.py <clone of cain42-hda1-stream-v2-rsi-evidence>
Reads the frozen files at the pinned commit with `git show` (the working tree is ignored)."""
import hashlib, json, math, subprocess, sys

PIN = "192fc506d4a0fec1683c39421deb9b3e8ba7d16a"
M = "CAIN42_HDA1_RSI_MISSION_2026-12-11/"


def show(repo, path):
    return subprocess.run(["git", "-C", repo, "show", f"{PIN}:{path}"], capture_output=True, check=True).stdout


def betacf(a, b, x):
    qab, qap, qam, c, d = a + b, a + 1, a - 1, 1.0, 1 - (a + b) * x / (a + 1)
    d = 1 / (d if abs(d) > 1e-300 else 1e-300); h = d
    for m in range(1, 300):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)), -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1 + aa * d; d = 1 / (d if abs(d) > 1e-300 else 1e-300)
            c = 1 + aa / c if abs(1 + aa / c) > 1e-300 else 1e-300
            h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return h


def ibeta(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    return math.exp(lb) * betacf(a, b, x) / a if x < (a + 1) / (a + b + 2) else 1 - math.exp(lb) * betacf(b, a, 1 - x) / b


def t_cdf(t, df):
    p = 0.5 * ibeta(df / 2, 0.5, df / (df + t * t))
    return 1 - p if t > 0 else p


def t_q(p, df):
    lo, hi = -50.0, 50.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_cdf(mid, df) < p else (lo, mid)
    return (lo + hi) / 2


def paired(d):
    n = len(d); m = sum(d) / n; s = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1)); q = t_q(0.975, n - 1) * s / math.sqrt(n)
    return {"n": n, "mean": m, "ci95_t": [m - q, m + q]}


def main():
    repo = sys.argv[1]
    pre_b, res_b = show(repo, M + "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json"), show(repo, M + "CAIN_SECOND_ORDER_RSI_RESULTS.json")
    pre, res = json.loads(pre_b), json.loads(res_b)
    H = pre["hypotheses"]["H_SO_PRIMARY"]
    T, C = H["treatment"], H["control"]
    by = {}
    for r in res["raw_rows"]:
        by.setdefault(r["arm"], {})[r["seed"]] = r
    seeds = pre["seeds"]
    fs = paired([by[T][s]["final_all_solve_rate"] - by[C][s]["final_all_solve_rate"] for s in seeds])
    cs = paired([by[T][s]["cold_start_p_final_solve"] - by[C][s]["cold_start_p_final_solve"] for s in seeds])
    ratio = (sum(by[T][s]["full_ops"] for s in seeds) / len(seeds)) / (sum(by[C][s]["full_ops"] for s in seeds) / len(seeds))
    fp = sum(by[T][s]["false_positives"] for s in seeds)
    cond = {f"1 mean(final_all_solve_rate diff) >= {H['sesoi']}": fs["mean"] >= H["sesoi"],
            "2 95% t-CI lower bound > 0": fs["ci95_t"][0] > 0,
            f"3 full_ops_ratio <= {H['max_full_ops_ratio']}": ratio <= H["max_full_ops_ratio"],
            "4 zero false positives": fp == 0,
            "5 cold_start_p_final_solve mean diff > 0 and CI lower bound > 0": cs["mean"] > 0 and cs["ci95_t"][0] > 0}
    supported = all(cond.values())
    out = {"tool": "F1_rso1_rule_check.py", "imports": "Python standard library only", "hda_commit": PIN,
           "prereg_sha256": hashlib.sha256(pre_b).hexdigest(), "prereg_sha256_cited_by_results": res["prereg_sha256"],
           "preregistered_rule_verbatim": H["rule"],
           "recomputed": {"final_solve": fs, "cold_start_p_final_solve": cs, "full_ops_ratio": ratio, "false_positives_treatment": fp},
           "conditions": cond, "conditions_met": sum(cond.values()), "SUPPORTED_reached": supported,
           "published_verdict": res["verdict"],
           "what_the_rule_permits_when_not_supported": "'Otherwise honestly report PARTIAL or SECOND_ORDER_RSI_NOT_SUPPORTED': two labels, no criterion between them",
           "stage18_disposition": "NOT SUPPORTED" if not supported else "SUPPORTED",
           "disposition_reason": ("The preregistered SUPPORTED outcome is not reached (primary effect below SESOI, CI includes 0). The rule names no criterion for "
                                  "PARTIAL, so choosing it was not governed by the preregistration. The conservative reading is NOT SUPPORTED, which matches the programme status "
                                  "SECOND-ORDER RSI: NOT SUPPORTED. The published artifact is not altered.") if not supported else "all conditions met"}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
