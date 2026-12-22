"""Second, separately written validation of the Stage 19 crossed-cluster test (numpy/scipy).
Not blind: the author (another session of the same AI model) had read stats19.py. The estimator here is written as explicit
quadratic forms with projection matrices, simulation is vectorised, and all seeds are new. stats19 is imported ONLY as the object under test.
usage: validate_stats.py STAGE19_DIR OUT.json [NSIM]"""
import sys, json, itertools, hashlib, platform, numpy as np, scipy
from scipy import stats as ss
S, OUT = sys.argv[1:3]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 40000
sys.dont_write_bytecode = True; sys.path.insert(0, S); import stats19 as T
def est(D):
    """D: (n,R,F). V = Y'(Pr/(R-1) + Pf/(F-1) - Pe/((R-1)(F-1)))Y/(RF), P* orthogonal projections"""
    n, R, F = D.shape; JR, JF = np.full((R, R), 1/R), np.full((F, F), 1/F); CR, CF = np.eye(R)-JR, np.eye(F)-JF
    q = lambda A, B: np.einsum('nij,ik,nkl,lj->n', D, A, D, B, optimize=True)
    a, b, e = q(CR, JF)/(R-1), q(JR, CF)/(F-1), q(CR, CF)/((R-1)*(F-1)); m = D.mean((1, 2)); V = a+b-e; h = np.maximum(np.maximum(a, b), 1e-28); fl = V <= h
    with np.errstate(all='ignore'): df = np.where(fl, np.where(a >= b, R-1, F-1), V*V/(a*a/(R-1)+b*b/(F-1)+e*e/((R-1)*(F-1))))
    return m, np.sqrt(np.where(fl, h, V)/(R*F)), np.maximum(df, 1.)
def cp(k, n): return [0. if k == 0 else float(ss.beta.ppf(.025, k, n-k+1)), 1. if k == n else float(ss.beta.ppf(.975, k+1, n-k))]
def two(p): return lambda r, s: np.where(r.random(s) < p, -np.sqrt((1-p)/p), np.sqrt(p/(1-p)))      # mean 0, sd 1; rare large LOSSES
SH = {"normal": lambda r, s: r.standard_normal(s), "left_exp": lambda r, s: 1-r.exponential(size=s), "right_exp": lambda r, s: r.exponential(size=s)-1, "t3": lambda r, s: r.standard_t(3, s)/np.sqrt(3),
      "uniform": lambda r, s: (r.random(s)-.5)*np.sqrt(12), "zero_inflated": lambda r, s: r.standard_normal(s)*np.sqrt(5)*(r.random(s) < .2), "rare_loss_20pct": two(.2), "rare_loss_10pct": two(.1), "rare_loss_5pct": two(.05)}
VC = {"both": (.3, .6, 1), "replicate_dominant": (.6, .1, 1), "family_dominant": (.05, .8, 1), "high_dependence": (1, 1, .1), "replicate_only": (1, 0, .05), "noise_only": (0, 0, 1)}
res = {"env": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__}, "sims": N, "stats19_sha256": hashlib.sha256(open(S+"/stats19.py", "rb").read()).hexdigest(), "checks": {}, "calibration": []}
r = np.random.default_rng(907001); w = [0, 0, 0]
for R, F in ((2, 2), (3, 4), (10, 12), (10, 48), (16, 48)):
    for sc in ((1, 1, 1), (0, 0, 1), (2, .01, .1), (.01, 2, .1)):
        for _ in range(10):
            D = sc[0]*r.standard_normal((R, 1))+sc[1]*r.standard_normal((1, F))+sc[2]*r.standard_normal((R, F))+r.normal(); m, se, df = (float(x[0]) for x in est(D[None])); t = T.crossed_t(D.tolist())
            w = [max(w[0], abs(se/t["se"]-1)), max(w[1], abs(df/t["df"]-1)), max(w[2], abs(ss.t.sf(m/se, df)-t["p_null"]), *(abs(x-y)/se for x, y in zip(t["ci99"], ss.t.interval(.99, df, m, se))))]
res["checks"]["estimator_200_random_designs_max_error[se,df,p_or_ci99]"] = w
res["checks"]["t_tail_max_abs_error"] = max(abs(T.t_sf(t, d)-ss.t.sf(t, d)) for d in (1, 1.5, 2, 3.7, 9, 11, 47, 423, 5000) for t in (-40, -5, -1, -1e-6, 0, 1e-6, .5, 1, 2, 3, 6, 20, 100))
def closed(p): return [max(min(1, len(c)*min(p[i] for i in c)) for k in range(1, len(p)+1) for c in itertools.combinations(range(len(p)), k) if j in c) for j in range(len(p))]
res["checks"]["holm_vs_closed_testing_max_error"] = max(max(abs(x-y) for x, y in zip(T.holm(p), closed(p))) for p in (list(r.random(k)**3) for k in (1, 2, 3, 4, 7, 9) for _ in range(20)))
bad = [[[1., None], [1., 2.]], [[1., float("nan")], [1., 2.]], [[1., 2.], [1.]], [[1., 2.]], []]; rej = 0
for b in bad:
    try: T.crossed_t(b)
    except (T.Missing, IndexError): rej += 1
res["checks"]["incomplete_designs_refused"] = f"{rej}/{len(bad)}"
for F in (48, 12):
    for sh, vc in itertools.product(SH, VC):
        a, b, e = VC[vc]; R = 10; key = f"{sh}|{vc}|R10F{F}"; g = np.random.default_rng(int(hashlib.sha256(("s19v|"+key).encode()).hexdigest()[:12], 16)); sd = np.sqrt(a*a/R+b*b/F+e*e/R/F); k5 = kd = cov = pw = 0; z = SH[sh]
        for c in range(0, N, 5000):
            n = min(5000, N-c); m, se, df = est(a*z(g, (n, R, 1))+b*z(g, (n, 1, F))+e*z(g, (n, R, F))); p = ss.t.sf(m/se, df); q = ss.t.ppf(.995, df)
            k5 += int((p < .05).sum()); kd += int(((p < .05) & (m-q*se > 0)).sum()); cov += int((np.abs(m) <= ss.t.ppf(.975, df)*se).sum()); pw += int((m+3*sd-q*se > 0).sum())
        res["calibration"].append({"scenario": key, "type1_nominal05": k5/N, "decision_type1": kd/N, "decision_type1_ci95": cp(kd, N), "coverage95": cov/N, "power_at_3se": pw/N, "within_0.05": cp(kd, N)[1] <= .05})
json.dump(res, open(OUT, "w"), indent=1); print(json.dumps(res["checks"], indent=1))
for x in sorted(res["calibration"], key=lambda x: -x["decision_type1"])[:16]: print(x["scenario"], x["type1_nominal05"], x["decision_type1"], x["within_0.05"], round(x["coverage95"], 3), round(x["power_at_3se"], 2))
print(sum(x["within_0.05"] for x in res["calibration"]), "of", len(res["calibration"]), "scenarios within 0.05")
