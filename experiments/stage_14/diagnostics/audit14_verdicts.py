#!/usr/bin/env python3
"""Independent audit of verdicts14.py (EXPLORATORY). Re-implements the generation classification from raw replay rows
(does not import verdicts14.py), checks the decomposition identity, compares with verdicts14.py output, and runs
sensitivity analyses that NEVER replace the primary verdicts.
Usage: python3 -I audit14_verdicts.py VERDICTS_JSON OUT_JSON REPLAY.jsonl [...]"""
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

VJ = json.loads(Path(sys.argv[1]).read_text()); OUT = Path(sys.argv[2])
rows = [json.loads(l) for p in sys.argv[3:] for l in open(p)]
lin = defaultdict(dict)
for r in rows:
    lin[(r["arm"], r["rep"])][r["g"]] = r
LIN = sorted(lin)
A = {"exploratory": True, "checks": []}


def chk(name, ok, detail=""):
    """ok may be True, False or "N/A" (not applicable; never counted as a pass)."""
    A["checks"].append({"check": name, "ok": ok if ok == "N/A" else bool(ok), "detail": detail})


def same(x, y):
    nx = x is None or (isinstance(x, float) and math.isnan(x)); ny = y is None or (isinstance(y, float) and math.isnan(y))
    return (nx and ny) or (not nx and not ny and abs(x - y) < 1e-5)


def classify(key, delta):
    """Independent re-implementation. Returns per-generation dicts."""
    out, retained_before = [], False
    for g in range(8):
        r = lin[key][g]
        good = {c["id"] for c in r["candidates"] if c["truth_gain"] > delta}
        fin_good = {c["id"] for c in r["candidates"] if c["finalist"] and c["truth_gain"] > delta}
        kept = [c for c in r["candidates"] if c["gate"] and c["gate"]["retained"]]
        assert len(kept) <= 1 and (not kept or kept[0]["finalist"]), "a retained candidate must be a single finalist"
        out.append({"phase": "after" if retained_before else "before", "g": g, "arm": key[0], "rep": key[1],
                    "E": len(good) > 0, "R": len(fin_good) > 0, "K": bool(kept) and kept[0]["id"] in good,
                    "ret": r["retained"], "false_ret": bool(kept) and kept[0]["truth_gain"] <= delta})
        retained_before = retained_before or r["retained"]
    return out


def factors(keys, delta, gmin=0, arm=None):
    G = [x for k in keys for x in classify(k, delta) if x["g"] >= gmin and (arm is None or x["arm"] == arm)]
    o = {}
    for ph in ("before", "after"):
        P = [x for x in G if x["phase"] == ph]; E = [x for x in P if x["E"]]; Rr = [x for x in P if x["R"]]
        fr = lambda a, b: a / b if b else float("nan")  # noqa: E731
        o[ph] = {"n": len(P), "f1": fr(len(E), len(P)), "f2": fr(len(Rr), len(E)), "f3": fr(sum(x["K"] for x in Rr), len(Rr)),
                 "TR": fr(sum(x["K"] for x in P), len(P)), "retain": fr(sum(x["ret"] for x in P), len(P)),
                 "false_retain": fr(sum(x["false_ret"] for x in P), len(P))}
    b, a = o["before"], o["after"]
    for f in ("f1", "f2", "f3", "TR", "retain", "false_retain"):
        o[f"ratio_{f}"] = a[f] / b[f] if b[f] else float("nan")
    lt = math.log(o["ratio_TR"]) if o["ratio_TR"] > 0 else float("nan")
    for f in ("f1", "f2", "f3"):
        o[f"share_{f}"] = math.log(o[f"ratio_{f}"]) / lt if (o[f"ratio_{f}"] > 0 and lt and not math.isnan(lt) and o["ratio_TR"] < 1) else float("nan")
    return o


# 1. Identity and share additivity on the actual data
o = factors(LIN, 0.02)
ident = all(abs(o[ph]["TR"] - o[ph]["f1"] * o[ph]["f2"] * o[ph]["f3"]) < 1e-12 for ph in ("before", "after"))
chk("identity TR = f1*f2*f3 holds exactly in both phases (delta=0.02)", ident, {ph: [o[ph]["TR"], o[ph]["f1"] * o[ph]["f2"] * o[ph]["f3"]] for ph in ("before", "after")})
ssum = o["share_f1"] + o["share_f2"] + o["share_f3"]
chk("log-shares sum to 1 (decomposition accounts for the whole decline in genuine retention)",
    "N/A" if math.isnan(ssum) else abs(ssum - 1) < 1e-9,
    "shares undefined (genuine retention after the first retain is 0 or did not fall); rule A4 -> UNRESOLVED" if math.isnan(ssum) else round(ssum, 12))
chk("ratio_TR = ratio_f1 * ratio_f2 * ratio_f3", abs(o["ratio_TR"] - o["ratio_f1"] * o["ratio_f2"] * o["ratio_f3"]) < 1e-12)
# total retain decline = genuine part + false part (exact)
tot = all(abs(o[ph]["retain"] - (o[ph]["TR"] + o[ph]["false_retain"])) < 1e-12 for ph in ("before", "after"))
chk("total retain rate = genuine (TR) + false-retain rate, exactly, in both phases", tot)
# 2. Agreement with verdicts14.py
vp = VJ["point"]; agree = True; det = {}
for k_ours, k_v in (("before.f1", "before.f1"), ("after.f1", "after.f1"), ("before.f2", "before.f2"), ("after.f2", "after.f2"),
                    ("before.f3", "before.f3"), ("after.f3", "after.f3"), ("before.TR", "before.TR"), ("after.TR", "after.TR"),
                    ("share_f1", "share_f1"), ("share_f2", "share_f2"), ("share_f3", "share_f3")):
    ph, _, f = k_ours.partition(".")
    ours = o[ph][f] if f else o[ph]
    theirs = vp.get(k_v)
    ok = same(round(ours, 5) if not math.isnan(ours) else ours, theirs)
    agree &= ok; det[k_v] = [round(ours, 5), theirs]
chk("independent re-implementation agrees with verdicts14.py point estimates", agree, det)
chk("verdicts14.py and the audit use the same data (lineages, generations)", VJ["lineages"] == len(LIN) and VJ["generations"] == len(rows), [VJ["lineages"], len(LIN), VJ["generations"], len(rows)])


# 3. Dependency structure: lineage bootstrap (primary) vs replicate-clustered bootstrap (sensitivity)
def boot(cluster, delta, nb=4000, seed=7, gmin=0, arm=None):
    rng = random.Random(seed)
    if cluster == "lineage":
        units = [[k] for k in LIN]
    else:
        reps = sorted({k[1] for k in LIN}); units = [[k for k in LIN if k[1] == r] for r in reps]
    bs = defaultdict(list)
    for _ in range(nb):
        samp = [k for _ in units for k in units[rng.randrange(len(units))]]
        f = factors(samp, delta, gmin, arm)
        for key in ("ratio_f1", "ratio_f2", "ratio_f3", "share_f1", "share_f2", "share_f3"):
            if not math.isnan(f[key]):
                bs[key].append(f[key])
        for ph in ("before", "after"):
            for q in ("f2", "f3"):
                if not math.isnan(f[ph][q]):
                    bs[f"{ph}.{q}"].append(f[ph][q])
    ci = {}
    for key, v in bs.items():
        v.sort(); ci[key] = [round(v[int(0.025 * len(v))], 4), round(v[int(0.975 * len(v)) - 1], 4), len(v)] if len(v) > 100 else None
    return ci


A["dependency_structure"] = {
    "within_lineage": "generations of a lineage are dependent (phase depends on its own history); both bootstraps resample whole lineages, so all 8 generations stay together",
    "within_replicate": "the six conditions of a replicate share dev/val suites and the truth suite; the primary (lineage) bootstrap treats them as independent, the replicate-clustered bootstrap does not",
    "n_clusters": {"lineages": len(LIN), "replicates": len({k[1] for k in LIN})},
    "caveat": "with 8 replicate clusters the replicate bootstrap is itself imprecise; it is a sensitivity check, not a replacement"}
prim = boot("lineage", 0.02); repc = boot("replicate", 0.02)
A["ci_lineage_bootstrap_primary"] = prim; A["ci_replicate_bootstrap_sensitivity"] = repc

# 4. Threshold table (primary rule, primary CI from verdicts14.py, and replicate-cluster CI)
vc = VJ["ci95_lineage_bootstrap"]
A["threshold_table"] = [
    {"explanation": "E1", "statistic": "ratio_f1 (after/before P(real-gain candidate exists))", "rule": "< 0.5, then share_f1 > 0.5", "point": vp.get("ratio_f1"), "ci_primary": vc.get("ratio_f1"), "ci_replicate_cluster": repc.get("ratio_f1"), "share": vp.get("share_f1"), "share_ci_primary": vc.get("share_f1"), "share_ci_replicate_cluster": repc.get("share_f1")},
    {"explanation": "E2", "statistic": "after.f3 (gate keeps a real-gain finalist)", "rule": "< 0.5, then share_f3 > 0.5", "point": vp.get("after.f3"), "ci_primary": vc.get("after.f3"), "ci_replicate_cluster": repc.get("after.f3"), "share": vp.get("share_f3"), "share_ci_primary": vc.get("share_f3"), "share_ci_replicate_cluster": repc.get("share_f3")},
    {"explanation": "E3", "statistic": "after.f2 (real-gain candidate reaches the gate)", "rule": "< 0.5, then share_f2 > 0.5", "point": vp.get("after.f2"), "ci_primary": vc.get("after.f2"), "ci_replicate_cluster": repc.get("after.f2"), "share": vp.get("share_f2"), "share_ci_primary": vc.get("share_f2"), "share_ci_replicate_cluster": repc.get("share_f2")},
    {"explanation": "E4", "statistic": "before.precision; null-like retain rate (before, after)", "rule": "precision < 0.8 OR null-like rate >= 0.05", "point": [vp.get("before.precision"), vp.get("before.null_like_retain_rate"), vp.get("after.null_like_retain_rate")], "ci_primary": [vc.get("before.precision"), vc.get("before.null_like_retain_rate"), vc.get("after.null_like_retain_rate")], "n_null_like": [vp.get("before.n_null_like"), vp.get("after.n_null_like")]},
    {"explanation": "E5", "statistic": "after-before differences: libop, dup_inc, dup_prev, clone", "rule": "any CI excludes 0 (descriptive)", "point": [vp.get(f"diff_{m}") for m in ("libop", "dup_inc", "dup_prev", "clone")], "ci_primary": [vc.get(f"diff_{m}") for m in ("libop", "dup_inc", "dup_prev", "clone")]},
    {"explanation": "E6", "statistic": "pooled within-generation corr(clone rate, max truth gain)", "rule": "negative with CI excluding 0 in both phases", "point": [vp.get("corr_clone_maxgain_before"), vp.get("corr_clone_maxgain_after")], "ci_primary": [vc.get("corr_clone_maxgain_before"), vc.get("corr_clone_maxgain_after")]},
]


# 5. Sensitivity analyses (never replace primary verdicts)
def rule_e123(r1, s1):
    if r1 is None or s1 is None:
        return "UNRESOLVED"
    if r1[1] < 0.5:
        return "SUPPORTED" if s1[0] > 0.5 else ("PARTIALLY SUPPORTED" if s1[1] <= 0.5 else "UNRESOLVED (share CI straddles 0.5)")
    return "REJECTED" if r1[0] >= 0.5 else "UNRESOLVED"


sens = {}
for label, kw in (("delta=0", {"delta": 0.0}), ("delta=0.01", {"delta": 0.01}), ("delta=0.03", {"delta": 0.03}),
                  ("exclude_generation_0", {"delta": 0.02, "gmin": 1})):
    c = boot("lineage", kw["delta"], nb=2000, seed=11, gmin=kw.get("gmin", 0)); f = factors(LIN, kw["delta"], kw.get("gmin", 0))
    sens[label] = {"point": {k: round(f[k], 4) for k in ("ratio_f1", "ratio_f2", "ratio_f3", "share_f1", "share_f2", "share_f3") if not math.isnan(f[k])},
                   "after_f2": round(f["after"]["f2"], 4) if not math.isnan(f["after"]["f2"]) else None,
                   "after_f3": round(f["after"]["f3"], 4) if not math.isnan(f["after"]["f3"]) else None,
                   "ci": {k: c.get(k) for k in ("ratio_f1", "share_f1", "after.f2", "share_f2", "after.f3", "share_f3")},
                   "verdicts_under_same_rules": {"E1": rule_e123(c.get("ratio_f1"), c.get("share_f1"))}}
sens["replicate_cluster_bootstrap"] = {"verdicts_under_same_rules": {"E1": rule_e123(repc.get("ratio_f1"), repc.get("share_f1"))}}
per_arm = {}
for arm in sorted({k[0] for k in LIN}):
    f = factors(LIN, 0.02, 0, arm)
    per_arm[arm] = {k: (round(f[k], 4) if not math.isnan(f[k]) else None) for k in ("ratio_f1", "ratio_f2", "ratio_f3", "ratio_TR", "ratio_retain")}
    per_arm[arm]["n_before"] = f["before"]["n"]; per_arm[arm]["n_after"] = f["after"]["n"]
sens["per_arm_point_estimates"] = per_arm
A["sensitivity"] = sens
A["primary_verdicts_from_verdicts14"] = VJ["verdicts"]
A["assumptions"] = [
    "A1 'Real gain' = truth-suite gain > delta. The truth suite (400 paired runs/program, independent salt) is itself a noisy estimate; misclassification near delta affects both phases equally.",
    "A2 The identity TR = f1*f2*f3 requires that a retained candidate is a finalist and at most one candidate is retained per generation (asserted for every generation).",
    "A3 The decomposition explains the decline of GENUINE retention (TR). The total retain rate also contains false retains; that component is reported separately (ratio_false_retain).",
    "A4 Log-shares are defined only when TR falls (ratio_TR < 1) and every factor is > 0 in both phases; otherwise the share is undefined (NaN) and the rule evaluates to UNRESOLVED.",
    "A5 A share can be negative (factor improved) or > 1 (others improved); shares always sum to 1.",
    "A6 The 'before' phase is dominated by generation 0 (from the incumbent start program); 'exclude_generation_0' tests whether the phase contrast is a generation-0 artefact.",
    "A7 Phases are defined by the published Stage 13 gate's own retains, so phase membership inherits that gate's false retains (E4 quantifies them)."]
A["preregistered_vs_operationalised"] = {
    "preregistered_in_DIAGNOSTIC_ANALYSIS_PLAN.md": ["the decomposition P(retain)=f1*f2*f3 + P(false retain)", "delta=0.02 primary, {0,0.01,0.03} sensitivity", "the six explanations, their statistics and their thresholds (0.5 ratio; 0.5 recall; 0.8 precision; 0.05 null-like rate; negative correlation in both phases)"],
    "operationalised_later_in_verdicts14.py (committed before the full data, after a replicate-0 smoke run)": ["'accounts for most of the drop' = log-share > 0.5", "lineage-clustered percentile bootstrap, 10,000 resamples, seed 14014", "UNRESOLVED when the CI straddles a threshold", "E5 'shift present' = CI of the difference excludes 0", "E6 pooled within-generation correlation"],
    "added_in_this_audit (sensitivity only)": ["replicate-clustered bootstrap", "CIs at the other deltas", "exclude generation 0", "per-condition point estimates"],
    "smoke_test_disclosure": "verdicts14.py was run on replicate 0 only (6 lineages) before the full data; it printed truncated, mostly UNRESOLVED verdict labels. The rules were not changed afterwards (commit e6d56d9)."}
n_fail = sum(1 for c in A["checks"] if c["ok"] is False); n_na = sum(1 for c in A["checks"] if c["ok"] == "N/A")
A["audit_verdict"] = ("FAIL" if n_fail else ("PASS_WITH_NA" if n_na else "PASS")); A["n_checks"] = len(A["checks"]); A["n_fail"] = n_fail; A["n_na"] = n_na
OUT.write_text(json.dumps(A, indent=1, sort_keys=True, default=str) + "\n")
print(json.dumps({"audit_verdict": A["audit_verdict"], "checks": [(c["check"], c["ok"]) for c in A["checks"]]}, indent=1))
