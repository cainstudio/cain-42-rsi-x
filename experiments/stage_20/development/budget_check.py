"""Development check: at which lineage budget is there room for a better improver? Compares G0 with fixed yardstick genomes. usage: budget_check.py N BUDGET"""
import sys; from pathlib import Path; S = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(S), str(S / "src")]
import lib19 as X; from lib19 import h64; from families19 import dev_families; from meta19 import paired; import eval19 as E
F = dev_families(); N = int(sys.argv[1]); LB = int(sys.argv[2]); on = {"op_libleaf": 1.0, "op_compose": 1.0, "p_lib": .15}; lib = [[1.0, ["add", "m", ["sqrt", "sd"]]]]
small = {"K": 12, "screen_n": 12, "refine_top": 3, "full_n": 24, "val_top": 1, "val_n": 60}
A = {"G0": X.genome(), "H (hand-tuned)": X.genome(E.HUMAN), "small gens": X.genome({**small, "gate_z": 1.0}), "novel motif": X.genome(on, "m", lib), "small + motif": X.genome({**on, **small, "gate_z": 1.0}, "m", lib)}
G = list(A.values()); J = [(F[i % len(F)], h64("budget", i), LB, 800, i // len(F) % 2, 0, k) for k in range(len(G)) for i in range(N)]; R = X.run(G, J); g = [[r.final_truth - r.start_truth for r in R[k * N:(k + 1) * N]] for k in range(len(G))]
print(f"budget {LB}: " + "; ".join(f"{nm} {sum(x)/N:.4f} ({paired(x, g[0])[0]:+.4f}±{paired(x, g[0])[1]:.4f})" for nm, x in zip(A, g)), flush=True)
