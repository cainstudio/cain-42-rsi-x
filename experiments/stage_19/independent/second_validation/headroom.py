"""How much can any improver still gain on these families? Development families only, own seed namespace. usage: headroom.py STAGE19_DIR OUT.json N LEDGER...
Yardsticks, all paired on the same lineages: more compute (x4, x8), the hand-tuned genome, and every evolved pilot genome at x1 and the best of them at x4."""
import os, sys, json, math; from pathlib import Path
sys.dont_write_bytecode = True; S = Path(sys.argv[1]); os.environ.setdefault("STAGE19_BUILD", str(Path(__file__).resolve().parent/"build")); sys.path[:0] = [str(S), str(S/"src")]
import lib19 as X; from lib19 import h64; from families19 import dev_families; from eval19 import HUMAN
F = dev_families(); N = int(sys.argv[3]); LB = 13184; A = {"G0 x1": (X.genome(), 1), "G0 x4": (X.genome(), 4), "G0 x8": (X.genome(), 8), "hand-tuned x1": (X.genome(HUMAN), 1), "hand-tuned x4": (X.genome(HUMAN), 4)}
for p in sys.argv[4:]:
    for l in open(p):
        b = json.loads(l)["body"]
        if b["type"] == "final" and b["arm"] in ("SELF", "FROZEN"): g = X.genome_from(b["path"][8][1]); A[f"{b['arm']} rep{b['rep']} x1"] = (g, 1); A[f"{b['arm']} rep{b['rep']} x4"] = (g, 4)
R = {}; out = {}
for k, (g, m) in A.items():
    r = X.run([g], [(F[i % len(F)], h64("headroom", i), LB*m, 800, i//len(F) % 2, 0, 0) for i in range(N)]); R[k] = [(x.start_truth, x.final_truth) for x in r]
    d = [a[1]-b[1] for a, b in zip(R[k], R["G0 x1"])]; mu = sum(d)/N; se = math.sqrt(sum((x-mu)**2 for x in d)/N/(N-1)); out[k] = {"mean_final_quality": sum(x[1] for x in R[k])/N, "mean_gain": sum(x[1]-x[0] for x in R[k])/N, "vs_G0": mu, "se": se}; print(f"{k:18s} quality {out[k]['mean_final_quality']:.4f} gain {out[k]['mean_gain']:.4f} vs G0 {mu:+.4f} ± {se:.4f}", flush=True)
best = [max(R[k][i][1] for k in A) for i in range(N)]; out["best of all arms per lineage (selection-biased upper bound)"] = sum(best)/N-out["G0 x1"]["mean_final_quality"]; out["distance from G0 quality to perfect 1.0"] = 1-out["G0 x1"]["mean_final_quality"]; print({k: round(v, 4) for k, v in out.items() if isinstance(v, float)}); Path(sys.argv[2]).write_text(json.dumps(out, indent=1))
