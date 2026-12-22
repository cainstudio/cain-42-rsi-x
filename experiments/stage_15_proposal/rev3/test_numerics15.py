"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Numerical validation of the primitives used by audit15_rev3.py. The function definitions are extracted from
audit15_rev3.py with ast and executed in isolation, so exactly the audited code is tested (the audit script's
module-level calculations are not run). References: closed-form identities, published table values, and
large Monte Carlo runs with stated tolerances. Run: python3 -I test_numerics15.py   (exit 1 on any failure)"""
import ast, math, os, random, json, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "audit15_rev3.py"), encoding="utf-8").read()
WANT = ["gammainc_lower_reg", "chi2_cdf", "ncx2_cdf", "bisect", "_chi_grid", "grid", "t_cdf", "t_crit", "power_t", "tost_t"]
tree = ast.parse(src); ns = {"math": math, "random": random}
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name in WANT:
        exec(compile(ast.Module([node], []), "audit15_rev3.py", "exec"), ns)
    if isinstance(node, ast.Assign) and any(getattr(t, "id", "") in ("GRID", "_cache", "Phi", "_tc_cache") for t in node.targets):
        exec(compile(ast.Module([node], []), "audit15_rev3.py", "exec"), ns)
missing = [w for w in WANT if w not in ns]
assert not missing, missing
P, chi2, ncx2, bis, tcdf, tcrit, pwt, tost = (ns[k] for k in ("gammainc_lower_reg", "chi2_cdf", "ncx2_cdf", "bisect", "t_cdf", "t_crit", "power_t", "tost_t"))
Phi = ns["Phi"]
results = []
def check(name, got, ref, atol, rtol=0.0):
    ok = abs(got - ref) <= max(atol, rtol * abs(ref))
    results.append({"test": name, "got": got, "ref": ref, "abs_err": abs(got - ref), "atol": atol, "rtol": rtol, "pass": ok})
t0 = time.time()
# 1. regularized incomplete gamma: identities P(1,x) = 1-exp(-x); P(1/2,x) = erf(sqrt x); both branches (x < s+1 series, x >= s+1 CF)
for x in (1e-8, 1e-3, 0.3, 1.0, 1.9, 2.0, 2.1, 5.0, 30.0, 300.0, 700.0):
    check(f"P(1,{x})", P(1.0, x), -math.expm1(-x), 1e-13, 1e-12)
    check(f"P(0.5,{x})", P(0.5, x), math.erf(math.sqrt(x)), 1e-13, 1e-12)
    check(f"Q(0.5,{x}) = erfc", 1 - P(0.5, x), math.erfc(math.sqrt(x)), 1e-13, 1e-9 if x < 30 else 1.0)
# integer s: P(n, x) = 1 - exp(-x) sum_{k<n} x^k/k!
for n in (2, 5, 11, 28, 100):
    for x in (0.5 * n, n - 0.5, float(n), n + 1.5, 2.0 * n):
        ref = 1 - math.exp(-x) * sum(x ** k / math.factorial(k) for k in range(n))
        check(f"P({n},{x})", P(float(n), x), ref, 1e-11, 1e-9)
check("P(s,0)=0", P(3.0, 0.0), 0.0, 0.0)
# 2. central chi-square: df=2 closed form, df=1 erf, published 95% quantiles (Abramowitz & Stegun / standard tables)
for x in (0.01, 1.0, 5.991464547, 20.0):
    check(f"chi2_cdf({x},2)", chi2(x, 2), -math.expm1(-x / 2), 1e-13)
    check(f"chi2_cdf({x},1)", chi2(x, 1), math.erf(math.sqrt(x / 2)), 1e-13)
for df, q in ((1, 3.841458821), (2, 5.991464547), (11, 19.67513757), (55, 73.31149302), (100, 124.3421134)):
    check(f"chi2 95% quantile df{df} (bisection)", bis(lambda v: chi2(v, df) >= 0.95, 0, 400), q, 1e-6, 1e-8)
# 3. noncentral chi-square: lambda=0 equals central; df=1 closed form Phi(sqrt x - sqrt l) - Phi(-sqrt x - sqrt l)
for df in (1, 11, 55):
    for x in (5.0, 19.675, 60.0):
        check(f"ncx2(lam=0) df{df} x{x}", ncx2(x, df, 0.0), chi2(x, df), 1e-14)
for lam in (0.5, 4.0, 16.6, 50.0, 200.0):
    for x in (1.0, 10.0, 60.0, 250.0):
        ref = Phi(math.sqrt(x) - math.sqrt(lam)) - Phi(-math.sqrt(x) - math.sqrt(lam))
        check(f"ncx2 df1 lam{lam} x{x}", ncx2(x, 1, lam), ref, 1e-10)
# Monte Carlo reference for df=11 at the tau operating point (lam = 4*192*0.147^2 = 16.60)
rng = random.Random(9)
lam = 4 * 192 * 0.147 ** 2; mu = math.sqrt(lam); S = 400000; hit = 0
for _ in range(S):
    v = (rng.gauss(0, 1) + mu) ** 2 + sum(rng.gauss(0, 1) ** 2 for _ in range(10))
    hit += v <= 19.67513757
pmc = hit / S
check("ncx2 df11 lam16.60 vs MC(4e5)", ncx2(19.67513757, 11, lam), pmc, 4 * math.sqrt(pmc * (1 - pmc) / S))
# 4. Poisson-mixture convergence: total Poisson weight used and truncation residual
def mix_diag(lam):
    j, w, tot = 0, math.exp(-lam / 2), 0.0
    while True:
        tot += w; j += 1; w *= (lam / 2) / j
        if j > lam / 2 + 10 and w < 1e-14: break
    return j, 1 - tot
for lam in (0.0, 16.6, 200.0, 1000.0):
    j, resid = mix_diag(lam)
    check(f"Poisson mixture residual lam{lam} (terms={j})", resid, 0.0, 1e-12)
# 5. t distribution from the chi-grid integration: known quantiles (tables) for the df range used (47..130)
# Reference quantiles from an independent method: Simpson integration of the closed-form Student-t density
# (run 1 used table values typed from memory; the df=130 value was wrong -- see rev3_audit_history/).
def t_pdf(x, df):
    return math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2) - 0.5 * math.log(df * math.pi)
                    - (df + 1) / 2 * math.log1p(x * x / df))
def t_cdf_ref(t, df, m=20000):
    h = t / m; s = t_pdf(0, df) + t_pdf(t, df)
    s += sum((4 if i % 2 else 2) * t_pdf(i * h, df) for i in range(1, m))
    return 0.5 + s * h / 3
for df in (47, 81, 86, 102, 130):
    q975 = bis(lambda v: t_cdf_ref(v, df) >= 0.975, 1.9, 2.1, 45)
    check(f"t 0.975 quantile df{df} (ref: Simpson on t pdf)", tcrit(0.975, df), q975, 2e-5)
    check(f"t_cdf(2.0,{df}) vs Simpson", tcdf(2.0, df), t_cdf_ref(2.0, df), 1e-6)
for df in (47, 81, 130):  # symmetry and P(T<=0)=0.5
    check(f"t_cdf(0,{df})", tcdf(0.0, df), 0.5, 1e-12)
    check(f"t symmetry df{df}", tcdf(-2.0, df) + tcdf(2.0, df), 1.0, 1e-12)
# validity boundary: small df (grid not designed for df < 20) -- documented, compared with closed forms
check("t_cdf(1.0, df=2) closed form [boundary, informative]", tcdf(1.0, 2), 0.5 + 1 / (2 * math.sqrt(3)), 5e-3)
# 6. noncentral t power vs large Monte Carlo (paired t with exact sampling)
def mc_t_power(eff, sd, n, a2, sims, seed):
    r = random.Random(seed); tc = tcrit(1 - a2 / 2, n - 1); hit = 0
    for _ in range(sims):
        d = [r.gauss(eff, sd) for _ in range(n)]; m = sum(d) / n
        s = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1)); t = m / (s / math.sqrt(n))
        hit += abs(t) > tc
    return hit / sims
a_fam = 0.05 / 3
for name, eff, sd, n, a2, sims in (("H2 n82", 0.01, 0.0254, 82, a_fam / 2, 60000),
                                   ("H8 n131", 0.15, 0.878, 131, a_fam, 40000),
                                   ("null n82 (type I)", 0.0, 0.0254, 82, a_fam / 2, 60000)):
    ref = mc_t_power(eff, sd, n, a2, sims, 11)
    check(f"noncentral-t power {name} vs MC({sims})", pwt(eff, sd, n, a2), ref, 4 * math.sqrt(max(ref * (1 - ref), 1e-4) / sims))
check("type I error exact = alpha (H2)", pwt(0.0, 0.0254, 82, a_fam / 2), a_fam / 2, 2e-5)
# TOST vs MC
r = random.Random(12); n = 82; t1 = tcrit(1 - a_fam / 2, n - 1); S = 60000; hit = 0
for _ in range(S):
    d = [r.gauss(0, 0.0254) for _ in range(n)]; m = sum(d) / n; se = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1)) / math.sqrt(n)
    hit += (m - t1 * se > -0.01) and (m + t1 * se < 0.01)
check("TOST power H2 n82 vs MC(6e4)", tost(0.0254, 82, 0.01, a_fam / 2), hit / S, 4 * math.sqrt(0.25 / S))
sys.stderr.write(f"test_numerics15: {round(time.time() - t0, 1)} s\n")  # timing kept out of stdout so the output is reproducible
summary = {"tests": len(results), "passed": sum(r["pass"] for r in results),
           "failures": [r for r in results if not r["pass"]], "all": results}
print(json.dumps(summary, indent=1))
sys.exit(0 if summary["passed"] == summary["tests"] else 1)
