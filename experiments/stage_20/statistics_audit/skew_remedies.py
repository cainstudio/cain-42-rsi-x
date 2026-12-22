"""Synthetic comparison of remedies for the left-skew failure. usage: skew_remedies.py SCENARIO-INDEX R NSIM"""
import json, math, random, sys; from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]; from stats19 import *; from calibrate2 import SH, VC
SC = [("left_skew_exp", "replicate_dominant"), ("left_skew_exp", "high_dependence"), ("left_skew_exp", "both"), ("normal", "replicate_dominant"), ("normal", "both"), ("right_skew_exp", "replicate_dominant")]
s, v = SC[int(sys.argv[1])]; R, N = int(sys.argv[2]), int(sys.argv[3]); F = 48; z = SH[s]; a, b, e = VC[v]; r = random.Random(f"remedy|{s}|{v}|{R}"); sd = math.sqrt(a * a / R + b * b / F + e * e / R / F)
def johnson(D, m, se):
    """third central moment of the grand mean, estimated from replicate means and family means; Johnson (1978) corrected t"""
    k = 0
    for v in ([sum(x) / len(x) for x in D], [sum(c) / len(c) for c in zip(*D)]): n = len(v); u = sum(v) / n; k += sum((x - u) ** 3 for x in v) * n / ((n - 1) * (n - 2)) / n ** 2
    g = k / se ** 3; t = m / se; return t + g / 6 + g / 3 * t * t
rules = ("t: CI95>0", "t: CI99>0", "johnson .025", "johnson .01", "max(t,johnson) .01"); null = dict.fromkeys(rules, 0); pw = dict.fromkeys(rules, 0)
for _ in range(N):
    x = [a * z(r) for _ in range(R)]; y = [b * z(r) for _ in range(F)]; D = [[x[i] + y[j] + e * z(r) for j in range(F)] for i in range(R)]
    for sh, C in ((0, null), (3.5 * sd, pw)):
        E = [[q + sh for q in w] for w in D]; m, se, df = se_df(E); p = t_sf(m / se, df); j = t_sf(johnson(E, m, se), df)
        for k, ok in zip(rules, (p < .025, p < .005, j < .025, j < .01, max(p, j) < .01)): C[k] += ok
print(f"{s}|{v}|R{R} " + "; ".join(f"{k}: {null[k]/N:.3f}/{pw[k]/N:.2f}" for k in rules))
