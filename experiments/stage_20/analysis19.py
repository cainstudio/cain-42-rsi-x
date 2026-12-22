"""Preregistered analysis. usage: analysis19.py ROWS.jsonl OUT.json  (stdlib only, no engine import)
Unit of analysis: the replicate x family cell (mean over lineages). Primary test: stats19.crossed_t (true null p-value, calibrated in
statistics_audit/). The original percentile-bootstrap p/CI are still computed and reported as `original_*`; they decide nothing."""
import math, json, random, sys, statistics as st; from pathlib import Path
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
            rq = reps[:q["replicates"]]; D = matrix(M, a, b, fs, rq, sc); e = crossed_t(D)          # mechanism arms exist only for the first `replicates` replicates, as registered
        except Missing as x: res[nm] = {"a": a, "b": b, "verdict": "NOT EVALUABLE", "missing": str(x)}; continue
        ma = st.mean(cell(M, a, r, f) for r in rq for f in fs); mb = st.mean(cell(M, b, r, f) for r in rq for f in fs); op, oc = boot_original(D, nm, BOOT)
        res[nm] = {"a": a, "b": b, "unit": q["unit"], "strata": q["strata"], "problem_class": q["problem_class"], "mean_a": ma, "mean_b": mb, "relative": (ma / mb - 1) if mb > 0 else None, "wins_ties_losses_families": wtl(D), "n_rep": len(D), "n_fam": len(fs), "n_lineages_per_cell": C["lineages_per_cell"], "missing_cells": 0, **e, "original_percentile_p": op, "original_percentile_ci95": oc, "methods_disagree_at_05": (op < C["alpha"]) != (e["p_null"] < C["alpha"])}
    for nm in ("P1", "P2", "P3"):          # descriptive tail report; decides nothing
        q = next(x for x in C["contrasts"] if x["name"] == nm); fs = [f for f in fams if fam[f]["stratum"] in q["strata"]]; r = res[nm]
        if "diff" not in r: continue
        D = matrix(M, q["a"], q["b"], fs, reps, None); pr = [st.mean(x) for x in D]; pf = [st.mean(x) for x in zip(*D)]; k = sum(x < 0 for x in pr); n = len(pr)
        from stats19 import betainc
        lo, hi = k / n, 1.0
        for _ in range(60): mid = (lo + hi) / 2; lo, hi = (mid, hi) if k < n and 1 - betainc(k + 1, n - k, mid) > .05 else (lo, mid)
        loo = [crossed_t(D[:i] + D[i + 1:]) for i in range(n)]; r["sensitivity_leave_one_replicate_out"] = {"min_diff": min(x["diff"] for x in loo), "max_diff": max(x["diff"] for x in loo), "max_p_null": max(x["p_null"] for x in loo)}          # descriptive
        r["tail"] = {"per_replicate": pr, "per_family": dict(zip(fs, pf)), "worst_replicate": min(pr), "worst_family": min(pf), "worst_cell": min(map(min, D)), "replicates_below_zero": k, "families_below_zero": sum(x < 0 for x in pf), "harmful_replicate_share_upper95": 1.0 if k == n else hi}
    fl = C["families_of_tests"]; dec = {}
    for grp, names in fl.items():
        for n, p in zip(names, holm([res[n].get("p_null", 1.0) for n in names])):          # a non-evaluable test stays in the family with p = 1
            r = res[n]; r["p_holm"] = p; r["family_of_tests"] = grp
            if "missing" in r: dec[n] = r["verdict"]; continue
            pos = p < C["alpha"] and r["ci99"][0] > 0; se = C["sesoi_far"] if r["unit"] == "G0_sd" else C["sesoi"]
            r["verdict"] = ("SUPPORTED" if r["diff"] >= se else "SUPPORTED, BELOW SMALLEST EFFECT OF INTEREST") if pos else "CONTRADICTED" if r["ci99"][1] < 0 else "NOT SUPPORTED"; dec[n] = r["verdict"]
    use = defaultdict(lambda: [0, 0.0, 0.0, 0, 0]); gen = defaultdict(list); [gen[r[0]].append(r[8]) for r in raw]
    for r in raw: u = use[r[0]]; u[0] += 1; u[1] += r[5]; u[2] += r[6]; u[3] += r[7]; u[4] += r[4] < 0
    comp = {a: {"lineages": u[0], "runs_per_lineage": u[1] / u[0], "ops_per_run": u[2] / u[1], "retains": u[3] / u[0], "regression_rate": u[4] / u[0], "generations_per_lineage": st.mean(gen[a]), "lineages_with_zero_generations": sum(g < 1 for g in gen[a])} for a, u in use.items()}
    AB = ["ABL " + g for g in ("proposal", "vocab", "alloc", "gate", "rule", "library")]
    if all("diff" in res[x] for x in AB + ["P1"]): res["P1"]["interaction"] = {"total_C_minus_A": res["P1"]["diff"], "sum_of_single_removals": sum(res[x]["diff"] for x in AB), "non_additive_part": res["P1"]["diff"] - sum(res[x]["diff"] for x in AB)}          # descriptive: far from 0 means the edits depend on each other
    MS = ["MECH " + k for k in ("noCross", "noDouble", "noLearn", "noInherit")]
    if all("diff" in res.get(x, {}) for x in MS + ["MECH noneOfFour"]): res["MECH noneOfFour"]["interaction"] = {"loss_when_all_four_are_off": res["MECH noneOfFour"]["diff"], "sum_of_single_losses": sum(res[x]["diff"] for x in MS), "non_additive_part": res["MECH noneOfFour"]["diff"] - sum(res[x]["diff"] for x in MS)}          # descriptive
    for x in AB + ["ABL scrambled"]:          # descriptive: how much of the whole advantage goes when one inherited part is removed
        if "diff" in res[x] and "diff" in res["P1"] and res["P1"]["diff"] > 0: res[x]["share_of_total_advantage"] = {"share": res[x]["diff"] / res["P1"]["diff"], "ci99_scaled": [z / res["P1"]["diff"] for z in res[x]["ci99"]]}
    for u in comp.values(): u["ops_per_lineage_relative_to_G0"] = u["runs_per_lineage"] * u["ops_per_run"] / (comp["A"]["runs_per_lineage"] * comp["A"]["ops_per_run"])          # "matched" means solver runs; node operations are disclosed
    strat = {a: {s: round(st.mean(v for (x, r, f), v in M.items() if x == a and f in set(fs)), 5) for s, fs in S.items()} for a in use}
    if "diff" in res["D2-A"] and comp["D2"]["ops_per_lineage_relative_to_G0"] > 0 and abs(math.log2(comp["D2"]["ops_per_lineage_relative_to_G0"])) > .1:          # descriptive: what remains if the arm with more node operations is charged for them at the measured price of compute
        sl = res["D2-A"]["diff"] / math.log2(comp["D2"]["ops_per_lineage_relative_to_G0"])
        for nm, b in (("P1", "A"), ("P2", "B"), ("P3", "E")):
            if "diff" in res[nm]: q = comp["C"]["ops_per_lineage_relative_to_G0"] / comp[b]["ops_per_lineage_relative_to_G0"]; res[nm]["operations_adjusted"] = {"operations_ratio": q, "gain_per_doubling_of_operations": sl, "adjusted_diff": res[nm]["diff"] - sl * math.log2(q)}
    for nm in ("P1", "P2", "P3"): res[nm].setdefault("operations_adjusted", "not computable")
    json.dump({"contrasts": res, "decisions": dec, "compute": comp, "mean_gain_by_stratum": strat}, open(out, "w"), indent=1); return res, dec, comp, strat
if __name__ == "__main__":
    res, dec, comp, strat = main(sys.argv[1], sys.argv[2])
    for k, r in res.items(): print(f"{k:18s} NOT EVALUABLE {r['missing']}") if "missing" in r else print(f"{k:18s} {r['a']:>14s} {r['mean_a']:.4f} vs {r['b']:<14s} {r['mean_b']:.4f}  d={r['diff']:+.4f} CI [{r['ci95'][0]:+.4f},{r['ci95'][1]:+.4f}] p={r['p_null']:.4f} holm {r.get('p_holm', float('nan')):.4f} (orig p {r['original_percentile_p']:.4f}) WTL {r['wins_ties_losses_families']} {r.get('verdict','')}")
    for a, u in comp.items(): print(f"{a:16s} runs {u['runs_per_lineage']:.0f} ops/run {u['ops_per_run']:.0f} retains {u['retains']:.2f} regress {u['regression_rate']:.3f} {strat[a]}")
