"""Development check: does a library edit help because of the motif's content, or because it switches the library operators on? usage: library_check.py OUT N"""
import json, math, sys; from pathlib import Path; S = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(S), str(S / "src")]
import lib19 as X; from lib19 import h64; from families19 import dev_families; from meta19 import LB, paired
F = dev_families(); N = int(sys.argv[2]); on = {"op_libleaf": 1.0, "op_compose": 1.0, "p_lib": .15}; P1 = ["add", "p", 1.0]
def rnd(i): e = X.Expr(); X.L.random_expr(X.ct.byref(X.genome()), h64("libcheck", i), [5, 7, 9][i % 3], X.ct.byref(e)); return X.from_expr(e)
A = {"G0": X.genome(), "seed copy (ucb bonus)": X.genome(on, "m", [[1.0, ["sqrt", ["div", ["log", "t"], P1]]]]), "near copy": X.genome(on, "m", [[1.0, ["sqrt", ["div", "m", P1]]]]), "p-only motif": X.genome(on, "m", [[1.0, ["mul", ["add", "p", "B"], ["min", 2.0, .5]]]]),
     "novel: m+sd+c": X.genome(on, "m", [[1.0, ["add", ["add", "sd", .0574], "m"]]]), **{f"random {i}": X.genome(on, "m", [[1.0, rnd(i)]]) for i in range(6)}}
G = list(A.values()); J = [(F[i % len(F)], h64("libcheck", i), LB, 800, i // len(F) % 2, 0, k) for k in range(len(G)) for i in range(N)]; R = X.run(G, J); g = [[R[k * N + i].final_truth - R[k * N + i].start_truth for i in range(N)] for k in range(len(G))]
out = {}
for k, nm in enumerate(A): m, se, _ = paired(g[k], g[0]); out[nm] = {"mean_gain": sum(g[k]) / N, "diff_vs_G0": m, "se": se, "lib": [X.show(x[1]) for x in X.genome_json(G[k])["lib"]]}; print(f"{nm:24s} {sum(g[k])/N:.4f} {m:+.4f} ± {se:.4f}", out[nm]["lib"])
rr = [sum(g[k][i] for k in range(5, 11)) / 6 - g[0][i] for i in range(N)]; m = sum(rr) / N; se = math.sqrt(sum((x - m) ** 2 for x in rr) / N / (N - 1)); print(f"mean of 6 random motifs vs G0 {m:+.4f} ± {se:.4f}"); out["random mean"] = [m, se]; json.dump(out, open(sys.argv[1], "w"), indent=1)
