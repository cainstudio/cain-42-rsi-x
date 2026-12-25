"""Sample sizes from the calibration. usage: python3 sample_size.py calibration.json"""
import json, math, statistics, sys
data = list(json.load(open(sys.argv[1])).values()); n = len(data)
z = statistics.NormalDist().inv_cdf
def chi2(p, df):  # Wilson-Hilferty approximation
    return df * (1 - 2 / (9 * df) + z(p) * math.sqrt(2 / (9 * df))) ** 3
print(f"EXPLORATORY, {n} pairs. Lineages for 80% power, one-sided, alpha 0.05/3 (three comparisons)")
for i, where in enumerate(("search families", "unseen families")):
    print(where, {a: round(statistics.fmean(d[a][i] for d in data), 4) for a in data[0]})
    for a, b in (("process", "empty"), ("process", "shuffled"), ("full", "copy")):
        x = [d[a][i] - d[b][i] for d in data]; sd = statistics.stdev(x)
        low, high = sd * math.sqrt((n - 1) / chi2(.975, n - 1)), sd * math.sqrt((n - 1) / chi2(.025, n - 1))
        need = lambda s, e: math.ceil(((z(1 - .05 / 3) + z(.8)) * s / e) ** 2)
        print(f"  {a} minus {b}: mean {statistics.fmean(x):+.4f}, SD {sd:.4f} [{low:.4f}, {high:.4f}];",
              "; ".join(f"for {e}: {need(sd, e)} [{need(low, e)}, {need(high, e)}]" for e in (.01, .02, .03)))
