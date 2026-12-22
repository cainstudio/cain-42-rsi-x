"""Planted-effect and calibration tests of verdict3.py on synthetic rows; no campaign data."""
import json, os, tempfile, numpy as np, verdict3b as v
pre = json.load(open("text2/prereg.json")); R, L = 10, 8
arms = sorted({c[k] for c in pre["contrasts"] for k in "ab"}); ok = n = 0
def make(eff, seed, sr=.001, sf=.002, drop=None, edit=None):
    g = np.random.default_rng(seed); out = []; ra = {a: g.normal(0, sr, R) for a in arms}
    for st in pre["strata"]:
        for i in range(16):
            cls = 0 if st != "T5_far" else 1 + i % 2; f = f"{st}-{i}"; base = .09 + g.normal(0, .02); rows = []
            for a in arms:
                fa = g.normal(0, sf)
                for r in ([None] if a in pre["shared_arms"] else range(R)):
                    for l in range(L): rows.append([a, r, f, l, base + eff.get(a, 0) + fa + (0 if r is None else ra[a][r]) + g.normal(0, .003), 0, 0, 0, 0, "", "0"])
            if drop: rows = [x for x in rows if not drop(x)]
            if edit: rows = edit(rows)
            out += [{"family": {"name": f, "cls": cls}, "stratum": st}] + rows
    p = tempfile.mktemp(dir="."); open(p, "w").write("\n".join(map(json.dumps, out))); d = v.Data(p, pre); os.unlink(p)
    res = v.analyse(pre, d); return res, v.verdicts(pre, d, res, EXT)
EXT = dict(limitation=True, protocol=True, statistics=True, recalculation=True, reexecution=True, integrity=True, invention_motifs=10)
def t(name, c):
    global ok, n; n += 1; ok += bool(c); print("ok  " if c else "FAIL", name)
good = {f"S{i}": .01 * i for i in range(1, 8)}; good.update(C=.08, Cx4=.09, N4=.03, N8=.06, TM=.03, TS=.06, E=.02)
o, q = make(good, 1); t("all effects planted gives the top label", q["label"].startswith("INTERNAL"))
o, q = make({}, 2); t("no effect: nothing but first-order", [k for k, x in q["verdicts"].items() if x == "SUPPORTED"] == ["First-order improvement"])
o, q = make({**good, "S7": .06, "C": .06}, 3); t("plateau in last quarter blocks compounding and top label", q["verdicts"]["Sustained compounding"] != "SUPPORTED" and q["label"] != "INTERNAL CRITERIA MET, AWAITING EXTERNAL REPLICATION")
o, q = make({**good, "E": .08}, 4); t("no P3 blocks second order and partial", q["label"] == "NOT CLOSED")
o, q = make({**good, "TS": .03}, 5); t("equal level-2 makers block repeated cycle", q["verdicts"]["Repeated cycle"] != "SUPPORTED")
o, q = make({**good, "AA": .02}, 6); t("loud A/A blocks everything", "SUPPORTED" not in q["verdicts"].values())
o, q = make(good, 7, drop=lambda x: x[0] == "E" and x[1] == 3 and x[2] == "T1_near-0"); t("one missing cell: P3 not evaluable", o["P3"]["decision"] == "NOT EVALUABLE" and q["verdicts"]["Second-order improvement"] != "SUPPORTED")
o, q = make(good, 7, drop=lambda x: x[0] == "E" and x[1] == 3 and x[3] == 2 and x[2] == "T1_near-0"); t("one missing lineage stops the analysis", q["label"].startswith("NO VERDICT"))
o, q = make(good, 8, edit=lambda r: r + [r[0]]); t("duplicate row blocks positives", "SUPPORTED" not in q["verdicts"].values())
o, q = make({**good, "C": .062}, 9); t("small last quarter (.002) is not SUPPORTED", not o["QUARTER 4"]["supported"])
EXT = {}; o, q = make(good, 1); t("missing external evidence fails closed", q["label"] == "NOT CLOSED")
g = np.random.default_rng(5)
for nm, sr, sf in (("replicate", 1, 0), ("family", 0, 1), ("both", 1, 1)):
    k = [v.crossed(g.normal(0, sr, (10, 1)) + g.normal(0, sf, (1, 48)) + g.normal(0, 1, (10, 48))) for _ in range(4000)]
    e = np.mean([x[5] < .05 for x in k]); c = np.mean([x[4][0] <= 0 <= x[4][1] for x in k])
    print(f"     {nm}: type I {e:.3f} at 5%, coverage of 99% CI {c:.4f}"); t("calibration " + nm, .03 < e < .065 and c > .982)
print(ok, "/", n); raise SystemExit(ok != n)
