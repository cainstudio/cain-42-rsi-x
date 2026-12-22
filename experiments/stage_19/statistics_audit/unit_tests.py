"""Known-answer tests of the statistical core."""
import sys, math; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); from stats19 import *
bad = n = 0
def ck(nm, ok):
    global bad, n; n += 1; bad += not ok; print("ok  " if ok else "FAIL", nm)
near = lambda a, b, e=1e-6: abs(a - b) < e
ck("Holm textbook (.01,.04,.03,.005)", all(near(a, b) for a, b in zip(holm([.01, .04, .03, .005]), [.03, .06, .06, .02])))
ck("Holm ties/cap", holm([.6, .6, .6]) == [1.0, 1.0, 1.0] and near(holm([.02, .02])[0], .04)); ck("Holm single", holm([.03]) == [.03])
def closed(ps):      # Holm = closed testing with Bonferroni on every intersection
    from itertools import combinations; m = len(ps); return [min(1, max(min(ps[j] for j in S) * len(S) for k in range(1, m + 1) for S in combinations(range(m), k) if i in S)) for i in range(m)]
import random; r = random.Random(1); ck("Holm equals closed testing on 200 random vectors", all(all(near(a, b, 1e-12) for a, b in zip(holm(p), closed(p))) for p in ([r.random() ** 3 for _ in range(6)] for _ in range(200))))
for q, df, v in ((.975, 9, 2.262157), (.95, 1, 6.313752), (.975, 47, 2.011741), (.99, 5, 3.364930)): ck(f"t quantile {q},{df}", near(t_ppf(q, df), v, 1e-5)); ck("t tail inverse", near(t_sf(v, df), 1 - q, 1e-6))
D = [[1, 2, 3], [2, 3, 7]]; m, a, b, e = ms(D); ck("two-way ANOVA by hand", near(m, 3) and near(a, 6) and near(b, 6.5) and near(e, 1.5))   # SSR=6/1, SSF=13/2, SSE=3/2
ck("repeating lineages inside a cell cannot change n", crossed_t(D)["df"] == crossed_t([list(x) for x in D])["df"]); ck("win/tie/loss counts families", wtl([[1, 0, -1, 2], [1, 0, -1, -1]]) == [2, 1, 1])
c = crossed_t([[.1] * 5 for _ in range(4)]); ck("zero variance positive", c["p_null"] == 0 and c["ci95"] == [.1, .1]); ck("zero variance zero effect", crossed_t([[0.] * 5] * 4)["p_null"] == .5)
for nm, X in (("None cell", [[1, None], [1, 2]]), ("ragged", [[1, 2], [1]]), ("nan", [[1, math.nan], [1, 2]]), ("one replicate", [[1, 2, 3]])):
    try: crossed_t(X); ck("refuses " + nm, False)
    except Missing: ck("refuses " + nm, True)
A = [[r.gauss(.2, 1) for _ in range(7)] for _ in range(5)]; x, y = crossed_t(A), crossed_t([[-v for v in w] for w in A]); ck("antisymmetric", near(x["p_null"], 1 - y["p_null"]) and near(x["ci95"][0], -y["ci95"][1])); ck("p<.025 iff CI excludes 0", all((lambda c: (c["ci95"][0] > 0) == (c["p_null"] < .025))(crossed_t([[r.gauss(m, 1) for _ in range(6)] for _ in range(5)])) for m in [0, .3, .6, .9] * 25))
print(f"{n} tests, {bad} failed"); sys.exit(bad > 0)
