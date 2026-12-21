#!/usr/bin/env python3
"""Stage 14: E1-E6 verdicts from the truth-scored replay (EXPLORATORY diagnostics on seen Stage 13 data).
Written and committed BEFORE the full 8-replicate replay finished (replicates 0-2 partial summaries had been seen; disclosed
in DIAGNOSTIC_ANALYSIS_PLAN.md). This file operationalises the decision rules of DIAGNOSTIC_ANALYSIS_PLAN.md; it does not change them.

Operationalisation (fixed here, before the full data):
  delta = 0.02 (primary); sensitivity at 0, 0.01, 0.03 is reported, but verdicts use delta = 0.02 only.
  Per generation, phase = before / after the lineage's first retain.
  f1 = P(some candidate has truth gain > delta)                                     ("exists")
  f2 = P(some candidate with truth gain > delta is a finalist | exists)              ("reaches the gate")
  f3 = P(the retained candidate has truth gain > delta | a finalist with gain > delta exists)   ("gate keeps it")
  TR = P(a candidate with truth gain > delta is retained) = f1 * f2 * f3 (exact identity).
  ratio_i = f_i(after) / f_i(before); share_i = log(ratio_i) / log(TR_after / TR_before)  (only if TR ratio < 1).
  "Accounts for most of the drop" = share_i > 0.5.
  95% CIs: lineage-clustered percentile bootstrap (10,000 resamples of lineages, seed fixed).
  A threshold verdict whose CI straddles the threshold is UNRESOLVED.
Rules (from the plan):
  E1 SUPPORTED if ratio_1 < 0.5 and share_1 > 0.5; PARTIALLY SUPPORTED if ratio_1 < 0.5 and share_1 <= 0.5; REJECTED if ratio_1 >= 0.5.
  E2 SUPPORTED if f3(after) < 0.5 and share_3 > 0.5; PARTIALLY SUPPORTED if f3(after) < 0.5 and share_3 <= 0.5; REJECTED otherwise.
  E3 SUPPORTED if f2(after) < 0.5 and share_2 > 0.5; PARTIALLY SUPPORTED if f2(after) < 0.5 and share_2 <= 0.5; REJECTED otherwise.
  E4 SUPPORTED if precision(before) < 0.8 or null-like retain rate >= 0.05; REJECTED otherwise.
       precision = P(retained candidate has truth gain > 0); null-like generation = no candidate with truth gain > 0.
  E5 descriptive: SUPPORTED (shift present) if the before/after difference of at least one generator metric (library-operator
       share, screen-identical duplicates vs incumbent, vs earlier candidates, clone-rejection rate) has a CI excluding 0;
       REJECTED otherwise. Never counted as a cause on its own.
  E6 SUPPORTED if the pooled within-generation-index correlation between clone-rejection rate and max truth gain is negative
       with CI excluding 0 in BOTH phases; PARTIALLY SUPPORTED if in exactly one phase; REJECTED otherwise.
Usage: python3 -I verdicts14.py OUT_JSON REPLAY.jsonl [...]"""
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

OUT = Path(sys.argv[1]); rows = [json.loads(l) for p in sys.argv[2:] for l in open(p)]
DELTA = 0.02; NB = 10000
lin = defaultdict(dict)
for r in rows:
    lin[(r["arm"], r["rep"])][r["g"]] = r
LIN = sorted(lin)


def gen_records(key, delta):
    out, prior = [], 0
    for g in range(8):
        r = lin[key][g]; cs = r["candidates"]
        good = [c for c in cs if c["truth_gain"] > delta]
        ret = [c for c in cs if c["gate"] and c["gate"]["retained"]]
        out.append({"phase": "before" if prior == 0 else "after", "g": g, "exists": bool(good),
                    "reaches": any(c["finalist"] for c in good), "good_finalist": any(c["finalist"] and c["truth_gain"] > delta for c in cs),
                    "kept_good": bool(ret) and ret[0]["truth_gain"] > delta, "retained": r["retained"],
                    "ret_truth_pos": (ret[0]["truth_gain"] > 0) if ret else None, "null_like": not any(c["truth_gain"] > 0 for c in cs),
                    "libop": sum(1 for c in cs if c["op"] in ("libleaf", "compose")) / len(cs),
                    "dup_inc": sum(c["screen_identical_to_incumbent"] for c in cs), "dup_prev": sum(c["screen_identical_to_earlier_candidate"] for c in cs),
                    "clone": r["clone_rejection_rate"], "maxgain": max(c["truth_gain"] for c in cs)})
        if r["retained"]:
            prior += 1
    return out


def stats(keys, delta):
    G = [x for k in keys for x in gen_records(k, delta)]
    s = {}
    for ph in ("before", "after"):
        P = [x for x in G if x["phase"] == ph]
        ex = [x for x in P if x["exists"]]; gf = [x for x in P if x["good_finalist"]]
        rt = [x for x in P if x["retained"]]; nl = [x for x in P if x["null_like"]]
        f = lambda a, b: (a / b) if b else float("nan")  # noqa: E731
        s[ph] = {"n_gens": len(P), "f1": f(len(ex), len(P)), "f2": f(sum(x["reaches"] for x in ex), len(ex)),
                 "f3": f(sum(x["kept_good"] for x in gf), len(gf)), "TR": f(sum(x["kept_good"] for x in P), len(P)),
                 "retain_rate": f(len(rt), len(P)), "precision": f(sum(1 for x in rt if x["ret_truth_pos"]), len(rt)),
                 "null_like_retain_rate": f(sum(x["retained"] for x in nl), len(nl)), "n_null_like": len(nl), "n_retained": len(rt),
                 "libop": f(sum(x["libop"] for x in P), len(P)), "dup_inc": f(sum(x["dup_inc"] for x in P), len(P)),
                 "dup_prev": f(sum(x["dup_prev"] for x in P), len(P)), "clone": f(sum(x["clone"] for x in P), len(P))}
    b, a = s["before"], s["after"]
    for i in ("f1", "f2", "f3", "TR"):
        s[f"ratio_{i}"] = (a[i] / b[i]) if b[i] else float("nan")
    for i in ("f1", "f2", "f3"):
        s[f"share_{i}"] = (math.log(s[f"ratio_{i}"]) / math.log(s["ratio_TR"])) if (s["ratio_TR"] < 1 and s[f"ratio_{i}"] > 0 and s["ratio_TR"] > 0) else float("nan")
    for m in ("libop", "dup_inc", "dup_prev", "clone"):
        s[f"diff_{m}"] = a[m] - b[m]
    # E6: pooled within-generation correlation (centre by generation index within phase)
    for ph in ("before", "after"):
        P = [x for x in G if x["phase"] == ph]
        byg = defaultdict(list)
        for x in P:
            byg[x["g"]].append(x)
        xs, ys = [], []
        for g, L in byg.items():
            if len(L) < 3:
                continue
            mx = sum(x["clone"] for x in L) / len(L); my = sum(x["maxgain"] for x in L) / len(L)
            xs += [x["clone"] - mx for x in L]; ys += [x["maxgain"] - my for x in L]
        sxx = sum(x * x for x in xs); syy = sum(y * y for y in ys)
        s[f"corr_clone_maxgain_{ph}"] = (sum(x * y for x, y in zip(xs, ys)) / math.sqrt(sxx * syy)) if sxx and syy else float("nan")
    return s


def flat(s):
    out = {}
    for k, v in s.items():
        if isinstance(v, dict):
            out.update({f"{k}.{kk}": vv for kk, vv in v.items()})
        else:
            out[k] = v
    return out


point = stats(LIN, DELTA); pf = flat(point)
rng = random.Random(14014); boots = defaultdict(list)
for _ in range(NB):
    samp = [LIN[rng.randrange(len(LIN))] for _ in LIN]
    for k, v in flat(stats(samp, DELTA)).items():
        if isinstance(v, float) and not math.isnan(v):
            boots[k].append(v)


def ci(k):
    b = sorted(boots[k])
    return [round(b[int(0.025 * len(b))], 4), round(b[int(0.975 * len(b)) - 1], 4)] if len(b) > 100 else None


def thr(k, op, t):
    """Point-estimate test with UNRESOLVED if the CI straddles t."""
    c = ci(k); v = pf[k]
    if c is None or (isinstance(v, float) and math.isnan(v)):
        return "UNRESOLVED"
    lo, hi = c
    if op == "<":
        return True if hi < t else (False if lo >= t else "UNRESOLVED")
    if op == ">":
        return True if lo > t else (False if hi <= t else "UNRESOLVED")
    if op == ">=":
        return True if lo >= t else (False if hi < t else "UNRESOLVED")


def three(cond_main, cond_share):
    if cond_main == "UNRESOLVED":
        return "UNRESOLVED"
    if cond_main is False:
        return "REJECTED"
    if cond_share == "UNRESOLVED":
        return "UNRESOLVED (main condition met; share CI straddles 0.5)"
    return "SUPPORTED" if cond_share else "PARTIALLY SUPPORTED"


V = {}
V["E1"] = three(thr("ratio_f1", "<", 0.5), thr("share_f1", ">", 0.5))
V["E2"] = three(thr("after.f3", "<", 0.5), thr("share_f3", ">", 0.5))
V["E3"] = three(thr("after.f2", "<", 0.5), thr("share_f2", ">", 0.5))
p_lo = thr("before.precision", "<", 0.8); n_hi = thr("after.null_like_retain_rate", ">=", 0.05); n_hi_b = thr("before.null_like_retain_rate", ">=", 0.05)
V["E4"] = "SUPPORTED" if True in (p_lo, n_hi, n_hi_b) else ("UNRESOLVED" if "UNRESOLVED" in (p_lo, n_hi, n_hi_b) else "REJECTED")
shift = [m for m in ("libop", "dup_inc", "dup_prev", "clone") if ci(f"diff_{m}") and (ci(f"diff_{m}")[0] > 0 or ci(f"diff_{m}")[1] < 0)]
V["E5"] = "SUPPORTED (descriptive shift; not causal on its own)" if shift else "REJECTED"
neg = [ph for ph in ("before", "after") if ci(f"corr_clone_maxgain_{ph}") and ci(f"corr_clone_maxgain_{ph}")[1] < 0]
V["E6"] = "SUPPORTED" if len(neg) == 2 else ("PARTIALLY SUPPORTED" if len(neg) == 1 else "REJECTED")
sens = {}
for d in (0.0, 0.01, 0.03):
    s = flat(stats(LIN, d)); sens[str(d)] = {k: round(s[k], 4) for k in ("before.f1", "after.f1", "ratio_f1", "before.f3", "after.f3", "ratio_f2", "ratio_f3", "share_f1", "share_f2", "share_f3") if isinstance(s[k], float) and not math.isnan(s[k])}
res = {"exploratory": True, "delta": DELTA, "lineages": len(LIN), "generations": len(rows), "replicates": sorted({k[1] for k in LIN}),
       "point": {k: (round(v, 5) if isinstance(v, float) and not math.isnan(v) else v) for k, v in pf.items()},
       "ci95_lineage_bootstrap": {k: ci(k) for k in pf}, "verdicts": V, "e5_metrics_with_shift": shift,
       "e6_phases_negative": neg, "sensitivity_other_deltas_point_only": sens, "n_boot": NB}
OUT.write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
print(json.dumps({"verdicts": V, "lineages": len(LIN), "generations": len(rows)}, indent=1))
