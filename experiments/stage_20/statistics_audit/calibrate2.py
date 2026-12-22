"""Calibration of the ACTUAL decision rule. usage: calibrate2.py OUT.json [NSIM] [SHARD/SHARDS]
Acceptance rule fixed before the first run of this script (2026-12-22): at campaign size (R = prereg replicates; F=48 or 12), for every null shape listed here, the
decision must have ... [v1 rule: p_null < 0.05 AND ci95 lower > 0: FAILED for strong left skew, see results/calibration_v1.json;
v2 rule, adopted 2026-12-22 before any held-out outcome existed: p_null < 0.05 AND ci99 lower > 0]; the decision must have a false-positive rate whose exact 95% upper confidence limit is <= 0.05.
Small designs (R=3..5) and nominal p<0.05 alone are reported, not gated. Seeds: random.Random('cal2v2|'+scenario) (fresh seeds for v2; v1 used 'cal2|')."""
import json, math, random, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); from stats19 import *
SH = {"normal": lambda r: r.gauss(0, 1), "left_skew_exp": lambda r: 1 - r.expovariate(1), "right_skew_exp": lambda r: r.expovariate(1) - 1, "heavy_t3": lambda r: r.gauss(0, 1) / math.sqrt(r.gammavariate(1.5, 2) / 3) / math.sqrt(3),
 "bounded_uniform": lambda r: (r.random() - .5) * math.sqrt(12), "bounded_beta_asym": lambda r: (r.betavariate(.5, 2) - .2) / math.sqrt(1 / (2.5 ** 2 * 3.5)), "zero_inflated": lambda r: r.gauss(0, 1) * math.sqrt(5) if r.random() < .2 else 0.0,
 "zero_inflated_right": lambda r: (r.expovariate(1) * (r.random() < .3) - .3) / math.sqrt(.51), "asym_lognormal": lambda r: (math.exp(.5 * r.gauss(0, 1)) - math.exp(.125)) / math.sqrt((math.exp(.25) - 1) * math.exp(.25))}
VC = {"both": (.3, .6, 1), "replicate_dominant": (.6, .1, 1), "family_dominant": (.05, .8, 1), "high_dependence": (1, 1, .1), "noise_only": (0, 0, 1)}
C19 = json.loads((Path(__file__).resolve().parents[1] / "prereg.json").read_text()); R0 = C19["replicates"]; RM = C19["mechanism_replicates"]; VC["replicate_only"] = (1, 0, .05)          # added after the second validation flagged it
S = [(f"{s}|{v}|R{R0}F48", R0, 48, s, v) for s in SH for v in VC] + [(f"{s}|both|R{R0}F12", R0, 12, s, "both") for s in SH] + ([(f"{s}|{v}|R{RM}F48", RM, 48, s, v) for s in SH for v in VC] if RM != R0 else []) + [(f"normal|both|R{R}F{F}", R, F, "normal", "both") for R, F in ((3, 4), (3, 48), (5, 12), (2, 2))] + [(f"unequal_family_var|both|R{R0}F48", R0, 48, "normal", "het")]
def cp(k, n):
    def root(f):
        lo, hi = 0.0, 1.0
        for _ in range(60): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) else (lo, m)
        return lo
    return [0.0 if k == 0 else root(lambda p: betainc(k, n - k + 1, p) < .025), 1.0 if k == n else root(lambda p: 1 - betainc(k + 1, n - k, p) > .025)]
if __name__ == "__main__":
    N = int(sys.argv[2]) if len(sys.argv) > 2 else 4000; sh, ns = map(int, (sys.argv[3] if len(sys.argv) > 3 else "0/1").split("/")); out = []
    for nm, R, F, s, v in S[sh::ns]:
        r = random.Random("cal2v2|" + nm); z = SH[s]; a, b, e = VC["both"] if v == "het" else VC[v]; sd = math.sqrt(a * a / R + b * b / F + e * e / R / F); c = [0] * 5
        for _ in range(N):
            x = [a * z(r) for _ in range(R)]; y = [b * z(r) for _ in range(F)]; w = [e * (math.exp(r.gauss(-.32, .8)) if v == "het" else 1) for _ in range(F)]
            t = crossed_t([[x[i] + y[j] + w[j] * z(r) for j in range(F)] for i in range(R)]); c[0] += t["p_null"] < .05; c[1] += t["p_null"] < .05 and t["ci99"][0] > 0; c[2] += t["ci95"][0] <= 0 <= t["ci95"][1]
            if t["se"] > 0:          # power at a true effect of 3 standard errors: shift the same null draw
                m = t["diff"] + 3 * sd; c[3] += t_sf(m / t["se"], t["df"]) < .05 and t["ci99"][0] + 3 * sd > 0
        gate = R in (R0, RM); dr = cp(c[1], N); out.append({"scenario": nm, "R": R, "F": F, "shape": s, "variance": v, "sims": N, "rejections_p05": c[0], "type1_p05": c[0] / N, "type1_p05_ci": cp(c[0], N), "decision_rejections": c[1], "decision_type1": c[1] / N, "decision_type1_ci": dr, "power_at_3se": c[3] / N, "coverage": c[2] / N, "coverage_ci": cp(c[2], N), "gated": gate, "pass": dr[1] <= .05 if gate else None})
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
