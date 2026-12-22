"""Family-wise error of the primary family the four primary contrasts under the complete null. usage: fwer.py OUT.json [NSIM]
Null process: R (prereg) replicates x 48 families; each arm = a_r + b_f + e_rf, independent normals with sd .004/.008/.006; the four contrasts share arm C. seed 77."""
import json, random, sys; from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]; from stats19 import crossed_t, holm; from calibrate2 import cp
N = int(sys.argv[2]) if len(sys.argv) > 2 else 2000; R0 = json.loads((Path(__file__).resolve().parents[1] / 'prereg.json').read_text())['replicates']; r = random.Random(77); fw = dec = 0
def arm(): a = [r.gauss(0, .004) for _ in range(R0)]; b = [r.gauss(0, .008) for _ in range(48)]; return a, b, [[r.gauss(0, .006) for _ in b] for _ in a]
for _ in range(N):
    c = arm(); T = []
    for _ in range(4): o = arm(); T.append(crossed_t([[c[0][i] + c[1][j] + c[2][i][j] - o[0][i] - o[1][j] - o[2][i][j] for j in range(48)] for i in range(R0)]))
    h = holm([t["p_null"] for t in T]); fw += min(h) < .05; dec += any(x < .05 and t["ci99"][0] > 0 for x, t in zip(h, T))
d = {"sims": N, "seed": 77, "replicates": R0, "null_process": __doc__.split("Null process: ")[1], "fwer_events": fw, "fwer": fw / N, "fwer_ci95": cp(fw, N), "decision_events": dec, "decision_fwer": dec / N, "decision_fwer_ci95": cp(dec, N)}
Path(sys.argv[1]).write_text(json.dumps(d, indent=1)); print({k: v for k, v in d.items() if k != "null_process"})
