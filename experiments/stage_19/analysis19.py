"""Preregistered analysis. usage: analysis19.py ROWS.jsonl OUT.json  (stdlib only, no engine import)
Unit of analysis: the replicate x family cell (mean over lineages). Primary test: stats19.crossed_t (true null p-value, calibrated in
statistics_audit/). The original percentile-bootstrap p/CI are still computed and reported as `original_*`; they decide nothing."""
import json, random, sys, statistics as st; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from stats19 import crossed_t, holm, wtl, boot_original, Missing
from collections import defaultdict
C = json.load(open(__file__.rsplit("/", 1)[0] + "/prereg.json" if "/" in __file__ else "prereg.json"))
SHARED = frozenset(C["shared_arms"])          # arms that do not depend on the meta-replicate (run once per family by design)
BOOT = 10000          # resamples for the historical percentile method only
def load(p):
    """strict: every arm must have the same m lineages in every (replicate, family) cell it claims, no duplicates"""
    fam = {}; raw = []; seen = set()
    for l in open(p):
        r = json.loads(l)
        if isinstance(r, dict): assert r["family"]["name"] not in fam, "duplicate family"; fam[r["family"]["name"]] = {**r["family"], "stratum": r["stratum"]}
        else:
            k = tuple(r[:4]); assert k not in seen, f"duplicate row {k}"; seen.add(k); assert r[2] in fam, f"row for undeclared family {r[2]}"; raw.append(r)
    acc = defaultdict(list)
    for r in raw: acc[r[0], r[1], r[2]].append(r[4])
    wrong = {k[:2] for k in acc if (k[1] is None) != (k[0] in SHARED)}; assert not wrong, f"replicate label contradicts the declared design {wrong}"
    bad = {k: len(v) for k, v in acc.items() if len(v) != C["lineages_per_cell"]}; assert not bad, f"incomplete cells {bad}"
    return {k: sum(v) / len(v) for k, v in acc.items()}, fam, raw
def cell(M, arm, rep, f):
    """a declared shared arm reads only its single record; any other arm reads only its own replicate. No fallback in either direction."""
    return M.get((arm, None if arm in SHARED else rep, f))
def matrix(M, a, b, fams, reps, scale=None):
    """R x F matrix of (a - b); a missing cell raises, it never silently drops a replicate"""
    D = []
    for r in reps:
        row = []
        for f in fams:
            x, y = cell(M, a, r, f), cell(M, b, r, f)
            if x is None or y is None: raise Missing(f"{a if x is None else b} rep {r} family {f}")
            row.append((x - y) / (scale[f] if scale else 1))
        D.append(row)
    return D
def main(rows, out):
    M, fam, raw = load(rows); reps = list(range(C["replicates"])); res = {}; fams = list(fam)
    for s in C["strata"]: k = sum(fam[f]["stratum"] == s for f in fams); assert k == C["families_per_stratum"], f"stratum {s} has {k} families"
    assert all(fam[f]["stratum"] in C["strata"] for f in fams), "unregistered stratum"; S = {s: [f for f in fams if fam[f]["stratum"] == s] for s in C["strata"]}
    for q in C["contrasts"]:
        nm, a, b = q["name"], q["a"], q["b"]; fs = [f for f in fams if fam[f]["stratum"] in q["strata"] and q["problem_class"] in (None, fam[f]["cls"])]; sc = None
        if q["unit"] == "G0_sd":          # SD over G0's own lineage gains, same problem class, same families as the contrast
            sc = {}
            for f in fs: sc[f] = st.pstdev(r[4] for r in raw if r[0] == "A" and r[2] in fs and fam[r[2]]["cls"] == fam[f]["cls"])
        try:
            if sc and min(sc.values()) <= 0: raise Missing("zero G0 spread: standardised unit undefined")
            D = matrix(M, a, b, fs, reps, sc); e = crossed_t(D)
        except Missing as x: res[nm] = {"a": a, "b": b, "verdict": "NOT EVALUABLE", "missing": str(x)}; continue
        ma = st.mean(cell(M, a, r, f) for r in reps for f in fs); mb = st.mean(cell(M, b, r, f) for r in reps for f in fs); op, oc = boot_original(D, nm, BOOT)
        res[nm] = {"a": a, "b": b, "unit": q["unit"], "strata": q["strata"], "problem_class": q["problem_class"], "mean_a": ma, "mean_b": mb, "relative": (ma / mb - 1) if mb > 0 else None, "wins_ties_losses_families": wtl(D), "n_rep": len(D), "n_fam": len(fs), "n_lineages_per_cell": C["lineages_per_cell"], "missing_cells": 0, **e, "original_percentile_p": op, "original_percentile_ci95": oc, "methods_disagree_at_05": (op < C["alpha"]) != (e["p_null"] < C["alpha"])}
    fl = C["families_of_tests"]; dec = {}
    for grp, names in fl.items():
        for n, p in zip(names, holm([res[n].get("p_null", 1.0) for n in names])):          # a non-evaluable test stays in the family with p = 1
            r = res[n]; r["p_holm"] = p; r["family_of_tests"] = grp
            if "missing" in r: dec[n] = r["verdict"]; continue
            pos = p < C["alpha"] and r["ci95"][0] > 0; se = C["sesoi_far"] if r["unit"] == "G0_sd" else C["sesoi"]
            r["verdict"] = ("SUPPORTED" if r["diff"] >= se else "SUPPORTED, BELOW SMALLEST EFFECT OF INTEREST") if pos else "CONTRADICTED" if r["ci95"][1] < 0 else "NOT SUPPORTED"; dec[n] = r["verdict"]
    use = defaultdict(lambda: [0, 0.0, 0.0, 0, 0])
    for r in raw: u = use[r[0]]; u[0] += 1; u[1] += r[5]; u[2] += r[6]; u[3] += r[7]; u[4] += r[4] < 0
    comp = {a: {"lineages": u[0], "runs_per_lineage": u[1] / u[0], "ops_per_run": u[2] / u[1], "retains": u[3] / u[0], "regression_rate": u[4] / u[0]} for a, u in use.items()}
    strat = {a: {s: round(st.mean(v for (x, r, f), v in M.items() if x == a and f in set(fs)), 5) for s, fs in S.items()} for a in use}
    json.dump({"contrasts": res, "decisions": dec, "compute": comp, "mean_gain_by_stratum": strat}, open(out, "w"), indent=1); return res, dec, comp, strat
if __name__ == "__main__":
    res, dec, comp, strat = main(sys.argv[1], sys.argv[2])
    for k, r in res.items(): print(f"{k:18s} NOT EVALUABLE {r['missing']}") if "missing" in r else print(f"{k:18s} {r['a']:>14s} {r['mean_a']:.4f} vs {r['b']:<14s} {r['mean_b']:.4f}  d={r['diff']:+.4f} CI [{r['ci95'][0]:+.4f},{r['ci95'][1]:+.4f}] p={r['p_null']:.4f} holm {r.get('p_holm', float('nan')):.4f} (orig p {r['original_percentile_p']:.4f}) WTL {r['wins_ties_losses_families']} {r.get('verdict','')}")
    for a, u in comp.items(): print(f"{a:16s} runs {u['runs_per_lineage']:.0f} ops/run {u['ops_per_run']:.0f} retains {u['retains']:.2f} regress {u['regression_rate']:.3f} {strat[a]}")
