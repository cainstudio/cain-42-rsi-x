"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev3 independent-method audit. Does NOT import donor_threshold15.py or power15_rev3.py.
Methods differ from the originals on purpose:
  * tau: exact asymptotic noncentral chi-square (Poisson-mixture series), an independent multinomial
    Monte Carlo (random.choices, different seed), and alternative test conventions;
  * D(theta): Monte Carlo Thompson draws instead of quadrature, on the published Stage 13 states;
  * power: exact noncentral-t by numerical integration over the chi-square variate (no Cornish-Fisher,
    no normal shift); joint power by simulating correlated test statistics.
No oracle runs. Run from the clone root: python3 -I experiments/stage_15_proposal/rev3/audit15_rev3.py ."""
import json, math, os, random, statistics, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
out = {}
# ---------------------------------------------------------------- distributions (own implementations)
def gammainc_lower_reg(s, x):  # P(s, x) by series / continued fraction
    if x <= 0: return 0.0
    if x < s + 1:
        term = 1.0 / s; tot = term; k = 0
        while abs(term) > 1e-15 * abs(tot):
            k += 1; term *= x / (s + k); tot += term
        return tot * math.exp(-x + s * math.log(x) - math.lgamma(s))
    b = x + 1 - s; c = 1e300; d = 1 / b; h = d  # Lentz for Q
    for i in range(1, 500):
        an = -i * (i - s); b += 2; d = an * d + b; d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c; c = 1e-300 if abs(c) < 1e-300 else c; d = 1 / d; delta = d * c; h *= delta
        if abs(delta - 1) < 1e-15: break
    return 1 - math.exp(-x + s * math.log(x) - math.lgamma(s)) * h
def chi2_cdf(x, k): return gammainc_lower_reg(k / 2, x / 2)
def ncx2_cdf(x, k, lam):
    tot = 0.0; j = 0; w = math.exp(-lam / 2)
    while True:
        tot += w * chi2_cdf(x, k + 2 * j); j += 1; w *= (lam / 2) / j
        if j > lam / 2 + 10 and w < 1e-14: break
    return tot
def bisect(f, lo, hi, it=80):
    for _ in range(it):
        mid = (lo + hi) / 2
        if f(mid): hi = mid
        else: lo = mid
    return hi
# ---------------------------------------------------------------- A. tau
crit11 = bisect(lambda x: chi2_cdf(x, 11) >= 0.95, 0, 100)
pw_asym = lambda d, N=192, k=11, crit=None: 1 - ncx2_cdf(crit if crit else crit11, k, 4 * N * d * d)
tau_asym = bisect(lambda d: pw_asym(d) >= 0.8, 0, 1)
rng = random.Random(424242)
def mc_power(d, N=192, sims=10000):
    k = 12; q = 1 / k; p = [q + (2 * d / k if i < 6 else -2 * d / k) for i in range(k)]
    hit = 0
    for _ in range(sims):
        draws = rng.choices(range(k), weights=p, k=N); cnt = [0] * k
        for i in draws: cnt[i] += 1
        hit += sum((c - N * q) ** 2 / (N * q) for c in cnt) > crit11
    return hit / sims
tau_mc = bisect(lambda d: mc_power(d) >= 0.8, 0.10, 0.20, it=10)
crit55 = bisect(lambda x: chi2_cdf(x, 55) >= 0.95, 0, 200)
tau_strat = bisect(lambda d: 1 - ncx2_cdf(crit55, 55, 4 * 192 * d * d) >= 0.8, 0, 1)
tau_p50 = bisect(lambda d: pw_asym(d) >= 0.5, 0, 1)
out["tau"] = {
  "chi2_crit_df11_exact": round(crit11, 3),
  "tau_asymptotic_noncentral_chi2": round(tau_asym, 4),
  "tau_independent_multinomial_mc": round(tau_mc, 3),
  "power_at_0.10": {"asymptotic": round(pw_asym(0.10), 3), "multinomial_mc": mc_power(0.10, sims=20000)},
  "power_at_0.147": {"asymptotic": round(pw_asym(0.147), 3), "multinomial_mc": mc_power(0.147, sims=20000)},
  "alternative_conventions": {
     "mode_stratified_test_df55_power0.8": round(tau_strat, 4),
     "pooled_test_power0.5": round(tau_p50, 4),
     "note": "tau depends on the detection convention; pooling across modes can also cancel opposite shifts (pooled TV <= mean per-mode TV)"},
  "least_detectable_shape_check": "for fixed TV d with uniform q, sum (p-q)^2/q is minimised when all |p-q| are equal (Cauchy-Schwarz), giving lambda = 4 N d^2"}
# NOT TESTABLE rule: minimal k of 131 for which the two-sided 95% CP lower bound >= 0.5
def binom_sf(k, n, p):  # P(X >= k)
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))
def cp_lower(k, n):
    if k == 0: return 0.0
    return bisect(lambda p: binom_sf(k, n, p) >= 0.025, 0, 1, it=60)
kmin = next(k for k in range(132) if cp_lower(k, 131) >= 0.5)
out["not_testable_rule"] = {"n_donors": 131, "min_donors_with_D_ge_tau_for_testable": kmin,
                            "share": round(kmin / 131, 3), "cp_lower_at_kmin": round(cp_lower(kmin, 131), 4)}
# ---------------------------------------------------------------- D by Monte Carlo Thompson (independent)
OPS = ("point", "subtree", "grow", "hoist", "cross", "macro2"); TGT = ("S", "F")
MODES = ("coverage_starvation", "over_exploration", "ident_error", "horizon_gap", "noise_regret")
def ts_mc(pairs, K):
    cnt = [0] * len(pairs)
    for _ in range(K):
        v = [rng.betavariate(max(0.5, a), max(0.5, b)) for a, b in pairs]
        cnt[v.index(max(v))] += 1
    return [c / K for c in cnt]
def D_mc(meta, K=6000):
    tot = 0.0
    for m in MODES:
        pm = ts_mc([meta["mode_op"][m][o] for o in OPS], K); pg = ts_mc([meta["op"][o] for o in OPS], K)
        pt = ts_mc([meta["mode_target"][m][t] for t in TGT], K)
        p = [(0.7 * pm[i] + 0.3 * pg[i]) * pt[j] for i in range(6) for j in range(2)]
        tot += 0.5 * sum(abs(x - 1 / 12) for x in p)
    return tot / 5
def shrink(meta, s=0.65, cap=18.0):  # transcribed from search12.shrink_meta_for_inheritance
    f = lambda p: [round(max(1.0, min(cap, 1.0 + s * (float(p[0]) - 1.0))), 4), round(max(1.0, min(cap, 1.0 + s * (float(p[1]) - 1.0))), 4)]
    return {"op": {o: f(v) for o, v in meta["op"].items()},
            "mode_op": {m: {o: f(v) for o, v in t.items()} for m, t in meta["mode_op"].items()},
            "mode_target": {m: {o: f(v) for o, v in t.items()} for m, t in meta["mode_target"].items()}}
def derange(keys, r):
    while True:
        p = list(keys); r.shuffle(p)
        if all(a != b for a, b in zip(keys, p)): return dict(zip(keys, p))
def scramble(theta, seed):
    r = random.Random(seed); out_ = {"op": {}, "mode_op": {}, "mode_target": {}}
    pm = derange(list(OPS), r); out_["op"] = {o: theta["op"][pm[o]] for o in OPS}
    for m in MODES:
        pm = derange(list(OPS), r); out_["mode_op"][m] = {o: theta["mode_op"][m][pm[o]] for o in OPS}
        pt = derange(list(TGT), r); out_["mode_target"][m] = {t: theta["mode_target"][m][pt[t]] for t in TGT}
    return out_
B = os.path.join(ROOT, "experiments/stage_13/evidence/main_1fe732d/lineages/phase_b/B13_NONE_ADAPT")
Dl, Ds, capped = [], [], 0
for rep in sorted(os.listdir(B), key=lambda r: int(r[3:])):
    meta = json.load(open(os.path.join(B, rep, "FINAL.json")))["meta"]
    th = shrink(meta)
    capped += sum(1 for tb in ("op",) for v in th[tb].values() if 18.0 in v) + sum(
        1 for tb in ("mode_op", "mode_target") for t in th[tb].values() for v in t.values() if 18.0 in v)
    Dl.append(D_mc(th)); Ds.append(D_mc(scramble(th, f"audit|{rep}")))
rec = json.load(open(os.path.join(ROOT, "experiments/stage_15_proposal/rev3/stage13_D_feasibility_output.json")))["B13_NONE_ADAPT"]["transplanted_state_after_shrink"]
out["D_independent_mc"] = {
  "learned_median": round(statistics.median(Dl), 3), "learned_min": round(min(Dl), 3), "learned_max": round(max(Dl), 3),
  "recorded_quadrature_median_min_max": [rec["median"], rec["min"], rec["max"]],
  "agreement_within_0.01": all(abs(a - b) <= 0.01 for a, b in zip([statistics.median(Dl), min(Dl), max(Dl)], [rec["median"], rec["min"], rec["max"]])),
  "scrambled_derangement_median": round(statistics.median(Ds), 3),
  "scrambled_minus_learned_median_abs": round(statistics.median([abs(a - b) for a, b in zip(Ds, Dl)]), 3),
  "entries_hitting_cap_18_after_shrink": capped,
  "note": "MC with 6000 draws per table: SE about 0.004 per choice probability"}
# ---------------------------------------------------------------- B. power, exact noncentral t by integration
GRID = 3000
def _chi_grid(df):
    lo, hi = max(1e-9, df - 12 * math.sqrt(2 * df)), df + 14 * math.sqrt(2 * df)
    h = (hi - lo) / GRID; xs = [lo + (i + 0.5) * h for i in range(GRID)]
    lw = [(df / 2 - 1) * math.log(x) - x / 2 - (df / 2) * math.log(2) - math.lgamma(df / 2) for x in xs]
    w = [math.exp(l) * h for l in lw]; s = sum(w)
    return xs, [v / s for v in w]
_cache = {}
def grid(df):
    if df not in _cache: _cache[df] = _chi_grid(df)
    return _cache[df]
Phi = lambda x: 0.5 * math.erfc(-x / math.sqrt(2))
def t_cdf(t, df):
    xs, ws = grid(df); return sum(w * Phi(t * math.sqrt(x / df)) for x, w in zip(xs, ws))
_tc_cache = {}
def t_crit(p, df):  # memoised (pure function of p, df); added after profiling, results unchanged
    if (p, df) not in _tc_cache: _tc_cache[(p, df)] = bisect(lambda t: t_cdf(t, df) >= p, 0, 20, it=50)
    return _tc_cache[(p, df)]
def power_t(eff, sd, n, a2):
    df = n - 1; tc = t_crit(1 - a2 / 2, df); ncp = eff / (sd / math.sqrt(n)); xs, ws = grid(df)
    return sum(w * (Phi(ncp - tc * math.sqrt(x / df)) + Phi(-ncp - tc * math.sqrt(x / df))) for x, w in zip(xs, ws))
def tost_t(sd, n, margin, a1):
    df = n - 1; t1 = t_crit(1 - a1, df); xs, ws = grid(df); se0 = sd / math.sqrt(n)
    return sum(w * max(0.0, 2 * Phi((margin - t1 * se0 * math.sqrt(x / df)) / se0) - 1) for x, w in zip(xs, ws))
def n_req(eff, sd, a2, p, start=10):
    n = start
    while power_t(eff, sd, n, a2) < p: n += 1
    return n
a_fam = 0.05 / 3; pc3 = 0.8 ** (1 / 3)
sd_slope = (0.878 / math.sqrt(2)) / math.sqrt(sum((a - 0.4375) ** 2 for a in (0, 0.25, 0.5, 1)))
pwr = {
  "alpha_family": a_fam, "alpha_H2": a_fam / 2, "alpha_H3_worst_holm": a_fam / 3,
  "H2_power_n82_eff0.01": round(power_t(0.01, 0.0254, 82, a_fam / 2), 4),
  "H2_power_n48_eff0.01": round(power_t(0.01, 0.0254, 48, a_fam / 2), 4),
  "H2_tost_n82": round(tost_t(0.0254, 82, 0.01, a_fam / 2), 4),
  "H2_tost_n48": round(tost_t(0.0254, 48, 0.01, a_fam / 2), 4),
  "H2_n_required_power0.8": n_req(0.01, 0.0254, a_fam / 2, 0.8, 60),
  "II_n_required_per_test_0.928": n_req(0.01, 0.0238, a_fam, pc3, 70),
  "III_n_required_per_test_0.928": n_req(0.3, 0.878, a_fam, pc3, 110),
  "R_n_required_per_test_0.928_alpha0.05": n_req(0.3, 0.878, 0.05, pc3, 85),
  "H7_sd_per_donor_slope": round(sd_slope, 4),
  "H7_power_n131": round(power_t(0.3, sd_slope, 131, a_fam), 4),
  "H7_n_required_0.8": n_req(0.3, sd_slope, a_fam, 0.8, 50),
  "H8_power_n131_eff0.15": round(power_t(0.15, 0.878, 131, a_fam), 4),
  "H8_n_required_0.8": n_req(0.15, 0.878, a_fam, 0.8, 300),
}
# joint power of 3 conjunctive tests sharing the treatment cell (correlation 0.5 between the paired differences)
def joint3(eff, sd_pair, n, a2, sims=20000):
    df = n - 1; tc = t_crit(1 - a2 / 2, df); se = sd_pair / math.sqrt(n); hit = 0
    for _ in range(sims):
        zt = rng.gauss(0, 1)
        zs = [math.sqrt(0.5) * zt + math.sqrt(0.5) * rng.gauss(0, 1) for _ in range(3)]
        ok = True
        for zc in zs:
            s = math.sqrt(rng.gammavariate(df / 2, 2) / df)  # independent sd estimate per test (approximation)
            if (eff / se + zc) / s <= tc: ok = False; break
        hit += ok
    return round(hit / sims, 3)
pwr["II_joint_n87"] = joint3(0.01, 0.0238, 87, a_fam)
pwr["III_joint_n131"] = joint3(0.3, 0.878, 131, a_fam)
pwr["R_joint_n103"] = joint3(0.3, 0.878, 103, 0.05)
mis = {}
for f in (0.75, 1.25, 1.5):
    mis[f"sd_x{f}"] = {"H2_n82": round(power_t(0.01, 0.0254 * f, 82, a_fam / 2), 3),
                       "II_joint_n87": joint3(0.01, 0.0238 * f, 87, a_fam, 6000),
                       "III_joint_n131": joint3(0.3, 0.878 * f, 131, a_fam, 6000),
                       "H7_n131": round(power_t(0.3, sd_slope * f, 131, a_fam), 3),
                       "H8_n131": round(power_t(0.15, 0.878 * f, 131, a_fam), 3)}
pwr["variance_misspecification"] = mis
out["power"] = pwr
# ---------------------------------------------------------------- C. library overlap metric resolution
out["library_overlap_metric"] = {"probe_vec_length": 12, "smallest_nonzero_distance": round(1 / 12, 4),
  "finding": "with 12 discrete positions, normalised Hamming distance <= 0.05 admits only d = 0, which U construction already rejects, so the overlap limit as written is vacuous"}
# ---------------------------------------------------------------- D. budget from unit counts
G = 1648
units = {"0": 160 * 12 + 800 + 480 + 32 * 12, "I": 8 * 82 * 12 + 32 * 12, "III": 49 * 12 + 6 * 131 * 8,
         "II": 87 * 12 + 4 * 87 * 12 + 4 * 87 * 8, "R": 103 * 12 + 4 * 103 * 8}
M = {k: round(v * G / 1e6, 2) for k, v in units.items()}
req = sum(units.values()) * G
out["budget"] = {"tiers_M": M, "part_I_only_with_scoring_M": round((units["0"] + units["I"]) * G * 1.1 / 1e6, 2),
                 "full_required_search_M": round(req / 1e6, 2), "full_with_scoring_M": round(req * 1.1 / 1e6, 2),
                 "x_stage13": round(req * 1.1 / 2998272, 1)}
print(json.dumps(out, indent=1))
