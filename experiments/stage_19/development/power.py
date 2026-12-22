"""Replicate-count justification. usage: power.py PILOT_ROWS OUT.json [NSIM]
Estimates the variance components of C-A, C-B and C-E from pilot rows (development pseudo-held-out families), then simulates the full decision rule
(Holm over P1-P3 with all three at the same true effect, CI99 > 0) at the smallest effect of interest and at multiples of it."""
import json, math, random, statistics as st, sys; from collections import defaultdict; from pathlib import Path
S = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(S)); from stats19 import *
C = json.loads((S / "prereg.json").read_text()); N = int(sys.argv[3]) if len(sys.argv) > 3 else 1500; fam, cell = {}, defaultdict(list)
for l in open(sys.argv[1]):
    r = json.loads(l)
    if isinstance(r, dict): fam[r["family"]["name"]] = r["stratum"]
    else: cell[r[0], r[1], r[2]].append(r[4])
M = {k: st.mean(v) for k, v in cell.items()}; F = [f for f in fam if fam[f] != C["strata"][4]]; reps = sorted({k[1] for k in M if k[1] is not None}); m = len(next(iter(cell.values()))); mt = C["lineages_per_cell"]
V = {}
for nm, b in (("P1", "A"), ("P2", "B"), ("P3", "E")):
    D = [[M["C", r, f] - (M[b, None, f] if b in C["shared_arms"] else M[b, r, f]) for f in F] for r in reps]; mu, a, c, e = ms(D)
    V[nm] = {"pilot_diff": mu, "sd_replicate": math.sqrt(max(0, a - e) / len(F)), "sd_family": math.sqrt(max(0, c - e) / len(reps)), "sd_cell": math.sqrt(e), "per_replicate": [st.mean(x) for x in D]}
    # cell noise shrinks with lineages per cell only in part; keeping it unscaled is conservative when the campaign uses at least as many as the pilot
# with few pilot replicates the replicate component is poorly known: also use the upper 80% chi-square style limit
out = {"pilot_replicates": len(reps), "families": len(F), "lineages_per_cell_pilot": m, "lineages_per_cell_campaign": mt, "components": V, "power": []}; r = random.Random("power19")
for R in (10, 16, 20, 24, 30):
    for infl in (1.0, 1.5):
        for mult in (0, 1, 1.5, 2):
            h = [0, 0, 0]
            for _ in range(N):
                T = []
                for nm in ("P1", "P2", "P3"):
                    v = V[nm]; a = [r.gauss(0, max(.001, v["sd_replicate"]) * infl) for _ in range(R)]; b = [r.gauss(0, v["sd_family"]) for _ in range(48)]; s = v["sd_cell"]
                    T.append(crossed_t([[mult * C["sesoi"] + x + y + r.gauss(0, s) for y in b] for x in a]))
                for i, (p, t) in enumerate(zip(holm([t["p_null"] for t in T]), T)): h[i] += p < .05 and t["ci99"][0] > 0
            out["power"].append({"R": R, "replicate_sd_inflation": infl, "effect_in_sesoi": mult, "P1": h[0] / N, "P2": h[1] / N, "P3": h[2] / N, "sims": N})
Path(sys.argv[2]).write_text(json.dumps(out, indent=1)); print(json.dumps(V, indent=1)); [print(x) for x in out["power"]]
