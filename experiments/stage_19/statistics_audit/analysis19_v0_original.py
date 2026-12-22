"""Preregistered analysis. usage: analysis19.py ROWS.jsonl OUT.json  (stdlib only, no engine import)"""
import json, random, sys, statistics as st
from collections import defaultdict
C = json.load(open(__file__.rsplit("/", 1)[0] + "/prereg.json" if "/" in __file__ else "prereg.json"))
def load(p):
    G = defaultdict(dict); fam = {}; raw = []
    for l in open(p):
        r = json.loads(l)
        if isinstance(r, dict): fam[r["family"]["name"]] = r["family"]
        else: raw.append(r)
    acc = defaultdict(list)
    for r in raw: acc[r[0], r[1], r[2]].append(r[4])
    return {k: sum(v) / len(v) for k, v in acc.items()}, fam, raw
def cell(M, arm, rep, f): return M[arm, rep, f] if (arm, rep, f) in M else M[arm, None, f] if (arm, None, f) in M else None
def diffs(M, a, b, fams, reps, scale=None):
    """matrix reps x families of (gain of a) - (gain of b). b may be a list of arms (mean)."""
    D = []
    for r in reps:
        row = []
        for f in fams:
            x, y = cell(M, a, r, f), cell(M, b, r, f)
            if x is None or y is None: row = None; break
            row.append((x - y) / (scale[f] if scale else 1))
        if row: D.append(row)
    return D
def boot(D, seed, B=10000):
    """two-way (replicate x family) cluster bootstrap: 95% percentile CI, one-sided p for mean > 0"""
    R, F = len(D), len(D[0]); r = random.Random(seed); obs = sum(map(sum, D)) / R / F; c = []
    for _ in range(B):
        w = [0] * F
        for _ in range(F): w[int(r.random() * F)] += 1
        nz = [(j, k) for j, k in enumerate(w) if k]; c.append(sum(sum(D[i][j] * k for j, k in nz) for i in (int(r.random() * R) for _ in range(R))) / R / F)
    c.sort(); return {"diff": obs, "ci95": [c[int(.025 * B)], c[int(.975 * B)]], "p_one_sided": (1 + sum(x <= 0 for x in c)) / (B + 1), "n_rep": R, "n_fam": F}
def holm(ps):
    o = sorted(range(len(ps)), key=lambda i: ps[i]); out = [0] * len(ps); m = 0
    for k, i in enumerate(o): m = max(m, min(1, ps[i] * (len(ps) - k))); out[i] = m
    return out
def wtl(D): f = [st.mean(c) for c in zip(*D)]; return [sum(x > 1e-12 for x in f), sum(abs(x) <= 1e-12 for x in f), sum(x < -1e-12 for x in f)]
def main(rows, out):
    M, fam, raw = load(rows); fams = list(fam); S = {s: [f for f in fams if f.startswith(s)] for s in C["strata"]}; band = [f for s in C["strata"][:4] for f in S[s]]; far = S[C["strata"][4]]; reps = list(range(C["replicates"])); res = {}
    cls = {c: [f for f in far if fam[f]["cls"] == c] for c in (1, 2)}; scale = {f: max(1e-9, st.mean(M["A", None, g] for g in cls[fam[f]["cls"]])) for f in far}       # far stratum: units of G0's mean gain in that problem class
    def con(nm, a, b, fs, sc=None):
        D = diffs(M, a, b, fs, reps, sc); e = boot(D, nm); ma = st.mean(cell(M, a, r, f) for r in reps for f in fs if cell(M, a, r, f) is not None); mb = st.mean(cell(M, b, r, f) for r in reps for f in fs if cell(M, b, r, f) is not None)
        res[nm] = {"a": a, "b": b, "mean_a": ma, "mean_b": mb, "relative": (ma / mb - 1) if mb > 0 else None, "wins_ties_losses_families": wtl(D), **e}; return res[nm]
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
        for n, p in zip(names, holm([res[n]["p_one_sided"] for n in names])):
            r = res[n]; r["p_holm"] = p; pos = p < C["alpha"] and r["ci95"][0] > 0; se = C["sesoi_far"] if "far" in n else C["sesoi"]
            r["verdict"] = ("SUPPORTED" if r["diff"] >= se else "SUPPORTED, BELOW SMALLEST EFFECT OF INTEREST") if pos else "CONTRADICTED" if r["ci95"][1] < 0 else "NOT SUPPORTED"; dec[n] = r["verdict"]
    use = defaultdict(lambda: [0, 0.0, 0.0, 0, 0])
    for r in raw: u = use[r[0]]; u[0] += 1; u[1] += r[5]; u[2] += r[6]; u[3] += r[7]; u[4] += r[4] < 0
    comp = {a: {"lineages": u[0], "runs_per_lineage": u[1] / u[0], "ops_per_run": u[2] / u[1], "retains": u[3] / u[0], "regression_rate": u[4] / u[0]} for a, u in use.items()}
    strat = {a: {s: round(st.mean(v for (x, r, f), v in M.items() if x == a and f in set(fs)), 5) for s, fs in S.items()} for a in use}
    json.dump({"contrasts": res, "decisions": dec, "compute": comp, "mean_gain_by_stratum": strat}, open(out, "w"), indent=1); return res, dec, comp, strat
if __name__ == "__main__":
    res, dec, comp, strat = main(sys.argv[1], sys.argv[2])
    for k, r in res.items(): print(f"{k:18s} {r['a']:>14s} {r['mean_a']:.4f} vs {r['b']:<14s} {r['mean_b']:.4f}  d={r['diff']:+.4f} CI [{r['ci95'][0]:+.4f},{r['ci95'][1]:+.4f}] p={r['p_one_sided']:.4f} WTL {r['wins_ties_losses_families']} {r.get('verdict','')}")
    for a, u in comp.items(): print(f"{a:16s} runs {u['runs_per_lineage']:.0f} ops/run {u['ops_per_run']:.0f} retains {u['retains']:.2f} regress {u['regression_rate']:.3f} {strat[a]}")
