"""Replicate-count justification. usage: power.py PILOT_ROWS OUT.json [NSIM]
Estimates the variance components of C-A and C-E from pilot rows (development pseudo-held-out families), then simulates the full decision rule
(Holm over P1-P3 with all three at the same true effect, CI99 > 0) at the smallest effect of interest and at multiples of it."""
import json, math, random, statistics as st, sys; from collections import defaultdict; from pathlib import Path
S = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(S)); from stats19 import *
C = json.loads((S / "prereg.json").read_text()); N = int(sys.argv[3]) if len(sys.argv) > 3 else 1500; fam, cell = {}, defaultdict(list)
for l in open(sys.argv[1]):
    r = json.loads(l)
    if isinstance(r, dict): fam[r["family"]["name"]] = r["stratum"]
    else: cell[r[0], r[1], r[2]].append(r[4])
M = {k: st.mean(v) for k, v in cell.items()}; F = [f for f in fam if fam[f] in C["strata"][:3]]; reps = sorted({k[1] for k in M if k[1] is not None}); m = len(next(iter(cell.values()))); mt = C["lineages_per_cell"]
V = {}
for nm, b in (("P1", "A"), ("P3", "E")):
    D = [[M["C", r, f] - (M[b, None, f] if b in C["shared_arms"] else M[b, r, f]) for f in F] for r in reps]; mu, a, c, e = ms(D)
    V[nm] = {"pilot_diff": mu, "sd_replicate": math.sqrt(max(0, a - e) / len(F)), "sd_family": math.sqrt(max(0, c - e) / len(reps)), "sd_cell": math.sqrt(e), "per_replicate": [st.mean(x) for x in D]}
    # cell noise shrinks with lineages per cell only in part; keeping it unscaled is conservative when the campaign uses at least as many as the pilot
# with few pilot replicates the replicate component is poorly known: also use the upper 80% chi-square style limit
# rule in development/REPLICATE_RULE.md
def chi2_q(q, k):         # lower quantile by bisection on the regularised gamma series
    lo, hi = 0.0, 50.0
    def P(x):
        h = x / 2; t = h ** (k / 2) * math.exp(-h) / math.gamma(k / 2 + 1); z = t; n = 1
        while t > 1e-16 * z: t *= h / (k / 2 + n); z += t; n += 1
        return z
    for _ in range(80): m_ = (lo + hi) / 2; lo, hi = (m_, hi) if P(m_) < q else (lo, m_)
    return lo
D3 = [[M["C", r, f] - M["E", r, f] for f in F] for r in reps]; _, a3, _, e3 = ms(D3); k3 = len(reps) - 1; sU = math.sqrt(max(1e-6, (a3 * k3 / chi2_q(.2, k3) - e3) / len(F))); N = int(sys.argv[3]) if len(sys.argv) > 3 else 1000; r = random.Random("power19"); v = V["P3"]
out = {"rule": "development/REPLICATE_RULE.md", "pilot_replicates": len(reps), "families": len(F), "lineages_per_cell_pilot": m, "lineages_per_cell_campaign": mt, "components": V, "P3_replicate_sd_point": v["sd_replicate"], "P3_replicate_sd_upper80": sU, "power": []}
G0 = st.mean(M["A", None, f] for f in F); BAR = max(C["sesoi"], C["sesoi_relative_P3"] * G0); out["G0_mean_gain"] = G0; out["bar"] = BAR
for R in (10, 12, 16, 20, 24):
    for label, s_ in (("upper80", sU), ("point", max(.001, v["sd_replicate"]))):
        for mult in (1, 1.5, 2):
            h = full = 0; n = 20 * N if (label, mult) == ("upper80", 1) else N          # the condition that decides R: simulation error below 0.003
            for _ in range(n):
                a = [r.gauss(0, s_) for _ in range(R)]; b = [r.gauss(0, v["sd_family"]) for _ in range(48)]; t = crossed_t([[mult * BAR + x + y + r.gauss(0, v["sd_cell"]) for y in b] for x in a]); d = t["p_null"] < .05 / len(C["families_of_tests"]["primary"]) and t["ci99"][0] > 0; h += d; full += d and t["diff"] >= BAR
            out["power"].append({"R": R, "sd": label, "effect_in_bars": mult, "power_P3": h / n, "chance_of_SUPPORTED": full / n, "sims": n})
ok = [x["R"] for x in out["power"] if x["sd"] == "upper80" and x["effect_in_bars"] == 1 and x["power_P3"] >= .8]; out["chosen_R"] = min(ok) if ok else 24; out["P3_null_is_inconclusive"] = not ok
Path(sys.argv[2]).write_text(json.dumps(out, indent=1)); print("P3 replicate SD point, upper80:", v["sd_replicate"], sU); [print(x) for x in out["power"]]; print("chosen R", out["chosen_R"], "null P3 inconclusive:", out["P3_null_is_inconclusive"])
