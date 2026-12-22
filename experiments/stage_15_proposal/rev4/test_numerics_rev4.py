"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: validation of numerics_rev4.py against closed forms and Monte Carlo (no memorised table values).
Run: python3 -I -B test_numerics_rev4.py   (writes JSON to stdout; exit code 1 if any test fails)"""
import json, math, os, random, sys
from statistics import NormalDist
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import numerics_rev4 as M

tests = []


def check(name, got, ref, tol):
    ok = abs(got - ref) <= tol
    tests.append({"test": name, "got": round(got, 10), "ref": round(ref, 10), "tol": tol, "pass": ok})


# Student t, df = 1 (Cauchy) and df = 2 have closed-form CDFs
for x in (-5.0, -1.3, -0.2, 0.0, 0.4, 1.0, 2.5, 12.0):
    check(f"t_cdf df1 x={x}", M.t_cdf(x, 1), 0.5 + math.atan(x) / math.pi, 1e-10)
    check(f"t_cdf df2 x={x}", M.t_cdf(x, 2), 0.5 + x / (2 * math.sqrt(2 + x * x)), 1e-10)
# t quantile: closed-form inverses for df 1 and 2
for p in (0.6, 0.9, 0.975, 0.99583333, 0.999):
    check(f"t_quantile df1 p={p}", M.t_quantile(p, 1), math.tan(math.pi * (p - 0.5)), 1e-8)
    a = 4 * p * (1 - p)
    check(f"t_quantile df2 p={p}", M.t_quantile(p, 2), (2 * p - 1) * math.sqrt(2 / a), 1e-8)
# Normal limit
N = NormalDist()
for p in (0.9, 0.975, 0.995):
    check(f"t_quantile df1e6 -> normal p={p}", M.t_quantile(p, 10 ** 6), N.inv_cdf(p), 1e-5)
# t quantile round-trip at the df used in Stage 15
for df in (81, 87, 102, 130):
    for p in (0.975, 1 - 0.05 / 3 / 2, 1 - 0.05 / 3 / 4, 1 - 0.05 / 3 / 6):
        q = M.t_quantile(p, df)
        check(f"t round-trip df{df} p={p:.6f}", M.t_cdf(q, df), p, 1e-11)
# chi-square: df 2 closed form; df 1 via erf
for x in (0.1, 1.0, 3.0, 9.0, 25.0):
    check(f"chi2_cdf df2 x={x}", M.chi2_cdf(x, 2), 1 - math.exp(-x / 2), 1e-12)
    check(f"chi2_cdf df1 x={x}", M.chi2_cdf(x, 1), math.erf(math.sqrt(x / 2)), 1e-12)
for df in (5, 11, 40):
    q = M.chi2_quantile(0.95, df)
    check(f"chi2 round-trip df{df}", M.chi2_cdf(q, df), 0.95, 1e-11)
# noncentral chi-square: lam -> 0 limit and Monte Carlo
check("ncx2_sf lam=0", M.ncx2_sf(19.0, 11, 0.0), 1 - M.chi2_cdf(19.0, 11), 1e-12)
rng = random.Random(4041)
for df, lam, x in ((11, 16.0, 19.675), (4, 6.0, 9.49), (11, 4.0, 19.675)):
    sims = 200000
    mu = math.sqrt(lam)
    hit = 0
    for _ in range(sims):
        v = (rng.gauss(0, 1) + mu) ** 2 + 2 * rng.gammavariate((df - 1) / 2, 1.0)
        hit += v > x
    se = math.sqrt(0.25 / sims)
    check(f"ncx2_sf vs MC df{df} lam{lam}", M.ncx2_sf(x, df, lam), hit / sims, 5 * se)
# Clopper-Pearson: defining property P(X >= k | lower) = alpha/2
for k, n in ((78, 131), (65, 131), (5, 400), (40, 120)):
    lo = M.cp_lower(k, n)
    check(f"cp_lower defining property k{k} n{n}", 1 - M.binom_cdf(k - 1, n, lo), 0.025, 1e-9)
for k, n in ((0, 400), (12, 400), (8, 600)):
    hi = M.cp_upper_one_sided(k, n)
    check(f"cp_upper defining property k{k} n{n}", M.binom_cdf(k, n, hi), 0.05, 1e-9)
check("cp_upper k0 n400 closed form", M.cp_upper_one_sided(0, 400), 1 - 0.05 ** (1 / 400), 1e-9)

out = {"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED",
       "n_tests": len(tests), "n_pass": sum(t["pass"] for t in tests), "tests": tests}
print(json.dumps(out, indent=1))
sys.exit(0 if out["n_pass"] == out["n_tests"] else 1)
