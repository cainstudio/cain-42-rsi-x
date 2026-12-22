"""Null calibration / power on synthetic crossed data. usage: calibrate.py SCENARIO NSIM B"""
import json, math, random, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); from stats19 import *
SC = {  # R, F, mu, sd_rep, sd_fam, sd_err, noise shape
 "null_noise_only": (10, 48, 0, 0, 0, 1, "n"), "null_rep_dominant": (10, 48, 0, .5, .1, 1, "n"), "null_fam_dominant": (10, 48, 0, .1, .6, 1, "n"), "null_both": (10, 48, 0, .3, .6, 1, "n"),
 "null_both_R8_F12": (8, 12, 0, .4, .5, 1, "n"), "null_skewed": (10, 48, 0, .3, .6, 1, "skew"), "null_heavy_tail": (10, 48, 0, .3, .6, 1, "t3"), "null_unequal_var": (10, 48, 0, .3, .6, 1, "het"),
 "null_skewed_left": (10, 48, 0, .3, .6, 1, "left"),
 "positive": (10, 48, .35, .3, .6, 1, "n"), "negative": (10, 48, -.35, .3, .6, 1, "n")}
nm, N, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); R, F, mu, sr, sf, se, sh = SC[nm]; r = random.Random("cal-" + nm)
def z():
    if sh == "skew": return r.expovariate(1) - 1
    if sh == "left": return 1 - r.expovariate(1)
    if sh == "t3": return r.gauss(0, 1) / math.sqrt(r.gammavariate(1.5, 2) / 3) / math.sqrt(3)
    return r.gauss(0, 1)
def draw():
    a = [sr * z() for _ in range(R)]; b = [sf * z() for _ in range(F)]; s = [se * (math.exp(r.gauss(0, .8)) if sh == "het" else 1) for _ in range(F)]
    return [[mu + a[i] + b[j] + s[j] * z() for j in range(F)] for i in range(R)]
rej = dict(crossed_t=0, original_percentile=0, null_centred_boot_t=0, signflip_max=0); cov = dict(crossed_t=0, original_percentile=0); n2 = min(N, 400); two = 0
for k in range(N):
    D = draw(); c = crossed_t(D); rej["crossed_t"] += c["p_null"] < .05; cov["crossed_t"] += c["ci95"][0] <= mu <= c["ci95"][1]
    if k < n2: p, ci = boot_original(D, k, B); rej["original_percentile"] += p < .05; cov["original_percentile"] += ci[0] <= mu <= ci[1]; rej["null_centred_boot_t"] += boot_null_t(D, k, B) < .05; rej["signflip_max"] += signflip(D, k, B) < .05
n = dict(crossed_t=N, original_percentile=n2, null_centred_boot_t=n2, signflip_max=n2)
print(json.dumps({"scenario": nm, "R": R, "F": F, "mu": mu, "sims": n, "boot": B, "reject_rate_one_sided_05": {k: round(v / n[k], 4) for k, v in rej.items()}, "ci95_coverage": {k: round(v / n[k], 4) for k, v in cov.items()}}))
