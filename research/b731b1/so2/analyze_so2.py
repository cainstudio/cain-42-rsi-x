#!/usr/bin/env python3
"""SO2 preregistered analysis. Unit = episode; all contrasts paired by episode.
  H1  G5 - G0 validated yield > 0            (primary family, Holm over H1 and H2, one-sided alpha 0.025)
  H2  G9 - G0 validated yield > 0
  H3  G5 - RANDOM_EDIT validated yield > 0   (secondary, one-sided alpha 0.025, reported unadjusted)
  D1  G0_2X - G0 (what doubling discovery compute buys; descriptive)
  D2  Pearson correlation of in-sample vs validated yield per arm (validity of the harness's own metric; descriptive)
  D3  in-sample contrasts G5-G0, G9-G0 (what the harness's own metric says; descriptive)
p-values: one-sided normal approximation on the paired mean (N is large); 95% CIs two-sided; also a paired bootstrap CI
(10,000 resamples, seed 'so2').
    python3 -I -B analyze_so2.py RAW.json OUT.json"""
import json, math, random, statistics, sys

raw = json.load(open(sys.argv[1])); E = raw["episodes"]


def contrast(a, b, key="validated"):
    d = [e[a][key] - e[b][key] for e in E]; n = len(d); m = statistics.fmean(d); se = statistics.stdev(d) / math.sqrt(n)
    p = 0.5 * math.erfc((m / se) / math.sqrt(2)) if se > 0 else (0.0 if m > 0 else 1.0)
    rng = random.Random(f"so2|{a}|{b}|{key}"); bs = sorted(statistics.fmean(rng.choices(d, k=n)) for _ in range(10000))
    return {"mean": round(m, 6), "se": round(se, 6), "ci95": [round(m - 1.96 * se, 6), round(m + 1.96 * se, 6)],
            "boot_ci95": [round(bs[250], 6), round(bs[9749], 6)], "p_one_sided": p, "n": n, "sd": round(statistics.stdev(d), 6)}


out = {"study": "SO2", "beacon": raw["beacon"], "N": raw["N"], "code_sha256": raw["code_sha256"]}
H = {"H1": contrast("G5", "G0"), "H2": contrast("G9", "G0")}
ps = sorted(H, key=lambda k: H[k]["p_one_sided"]); alpha = 0.025
for rank, k in enumerate(ps):                      # Holm step-down
    H[k]["holm_threshold"] = alpha / (len(ps) - rank)
holm_ok, stop = {}, False
for k in ps:
    ok = (not stop) and H[k]["p_one_sided"] < H[k]["holm_threshold"]; holm_ok[k] = ok; stop = stop or not ok
for k in H: H[k]["SUPPORTED"] = holm_ok[k]
out["primary"] = H
h3 = contrast("G5", "RANDOM_EDIT"); h3["SUPPORTED"] = h3["p_one_sided"] < 0.025; out["H3_G5_vs_RANDOM_EDIT"] = h3
out["D1_G0_2X_vs_G0"] = contrast("G0_2X", "G0")
out["D2_corr_in_sample_vs_validated"] = {a: round(statistics.correlation([e[a]["in_sample"] for e in E], [e[a]["validated"] for e in E]), 4) for a in E[0]}
out["D3_in_sample"] = {"G5-G0": contrast("G5", "G0", "in_sample"), "G9-G0": contrast("G9", "G0", "in_sample")}
out["arm_means"] = {a: {"validated": round(statistics.fmean(e[a]["validated"] for e in E), 6), "in_sample": round(statistics.fmean(e[a]["in_sample"] for e in E), 6),
                        "evals_mean": statistics.fmean(e[a]["evals"] for e in E)} for a in E[0]}
s1, s2 = H["H1"]["SUPPORTED"], H["H2"]["SUPPORTED"]
out["verdict"] = ("SECOND_ORDER_SUPPORTED_BOTH" if s1 and s2 else "SECOND_ORDER_SUPPORTED_G5_ONLY" if s1 else
                  "SECOND_ORDER_SUPPORTED_G9_ONLY" if s2 else "NOT_SUPPORTED")
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(json.dumps({k: out[k] for k in ("verdict", "primary", "H3_G5_vs_RANDOM_EDIT", "D1_G0_2X_vs_G0", "D2_corr_in_sample_vs_validated", "arm_means")}, indent=1))
