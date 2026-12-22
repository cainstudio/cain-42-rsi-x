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
        if isinstance(r, dict): assert r["family"]["name"] not in fam, "duplicate family"; fam[r["family"]["name"]] = r["family"]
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
    M, fam, raw = load(rows); fams = list(fam); S = {s: [f for f in fams if f.startswith(s)] for s in C["strata"]}; band = [f for s in C["strata"][:4] for f in S[s]]; far = S[C["strata"][4]]; reps = list(range(C["replicates"])); res = {}
    cls = {c: [f for f in far if fam[f]["cls"] == c] for c in (1, 2)}; sdc = {c: st.pstdev(r[4] for r in raw if r[0] == "A" and r[2] in set(cls[c])) for c in cls}; scale = {f: sdc[fam[f]["cls"]] for f in far}       # far stratum: units of the SD of G0 lineage gains in that problem class
    def con(nm, a, b, fs, sc=None):
        try: D = matrix(M, a, b, fs, reps, sc); e = crossed_t(D)
        except Missing as x: res[nm] = {"a": a, "b": b, "verdict": "NOT EVALUABLE", "missing": str(x)}; return
        ma = st.mean(cell(M, a, r, f) for r in reps for f in fs); mb = st.mean(cell(M, b, r, f) for r in reps for f in fs); op, oc = boot_original(D, nm, BOOT)
        res[nm] = {"a": a, "b": b, "mean_a": ma, "mean_b": mb, "relative": (ma / mb - 1) if mb > 0 else None, "wins_ties_losses_families": wtl(D), "n_rep": len(D), "n_fam": len(fs), **e, "original_percentile_p": op, "original_percentile_ci95": oc}
    con("P1", "C", "A", band); con("P2", "C", "B", band); con("P3", "C", "E", band)
    for s in C["strata"][1:4]: con("T:" + s, "C", "A", S[s])
    con("T:" + C["strata"][0], "C", "A", S[C["strata"][0]]); con("T:" + C["strata"][4], "C", "A", far, scale); con("T:far-packing", "C", "A", cls[1]); con("T:far-dispatch", "C", "A", cls[2]); con("P3-far", "C", "E", far, scale)
    prev = "A"
    for i in range(1, 9): a = "C" if i == 8 else f"S{i}"; con(f"G{i}-G{i-1}", a, prev, band); con(f"G{i}-G0", a, "A", band); prev = a
    con("LATE", "C", "S4", band)
    for m in (2, 4, 8): con(f"C-D{m}", "C", f"D{m}", band); con(f"D{m}-A", f"D{m}", "A", band)
    con("E-A", "E", "A", band); con("B-A", "B", "A", band); con("CB-B", "CB", "B", band); con("H-A", "H", "A", band); con("C-H", "C", "H", band); con("RANDOM-A", "RANDOM", "A", band); con("PLACEBO-A", "PLACEBO", "A", band); con("C-PLACEBO", "C", "PLACEBO", band); con("NULL AA-A", "AA", "A", band)
    for g in ("proposal", "vocab", "alloc", "gate", "rule", "library"): con("ABL " + g, "C", "C-" + g, band)
    con("ABL scrambled", "C", "C-scrambled", band); con("ABL only-library", "Conly-library", "A", band)
    for nm in ("B-A", "CB-B", "E-A"): con(nm + " far", res[nm]["a"], res[nm]["b"], far, scale)
    fl = C["families_of_tests"]; dec = {}
    for grp, names in fl.items():
        for n, p in zip(names, holm([res[n].get("p_null", 1.0) for n in names])):          # a non-evaluable test stays in the family with p = 1
            r = res[n]; r["p_holm"] = p; r["family_of_tests"] = grp
            if "missing" in r: dec[n] = r["verdict"]; continue
            pos = p < C["alpha"] and r["ci95"][0] > 0; se = C["sesoi_far"] if "far" in n else C["sesoi"]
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
