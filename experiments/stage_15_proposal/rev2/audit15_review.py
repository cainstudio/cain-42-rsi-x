"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev2 audit: independent recomputation of sample sizes, power (Monte Carlo, t-tests),
compute budget and runtime. Pure Python, no oracle runs. Run: python3 -I audit15_review.py
Written separately from power15.py (different method: simulation + t quantiles, not the normal formula)."""
import math, random, json
from statistics import NormalDist
N = NormalDist()
def tq(p, df):  # Cornish-Fisher t quantile (accurate to ~1e-4 for df >= 20)
    z = N.inv_cdf(p)
    return (z + (z**3 + z) / (4 * df) + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * df**2)
            + (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / (384 * df**3))
def n_t(sd, m, a2, pw):  # smallest n for a paired t-test (noncentral approx: shift by t quantiles)
    n = 3
    while True:
        if (m / (sd / math.sqrt(n))) >= tq(1 - a2 / 2, n - 1) + tq(pw, n - 1): return n
        n += 1
def tstat(d):
    n = len(d); mu = sum(d) / n; v = sum((x - mu) ** 2 for x in d) / (n - 1)
    return mu / math.sqrt(v / n)
rng = random.Random(20261222)
def sim_conj(n, k_ctrl, sd_pair, eff, a2, sims):
    """V vs k controls, all controls equal; per-cell noise sd_pair/sqrt2 plus replicate effect.
    Returns (per-test power of first comparison, joint power of all k)."""
    s = sd_pair / math.sqrt(2); one = allk = 0
    for _ in range(sims):
        cells = [[rng.gauss(0, s) for _ in range(n)] for _ in range(k_ctrl + 1)]
        v = [x + eff for x in cells[0]]
        crit = tq(1 - a2 / 2, n - 1)
        ok = [tstat([v[i] - c[i] for i in range(n)]) > crit for c in cells[1:]]
        one += ok[0]; allk += all(ok)
    return one / sims, allk / sims
def sim_main_effect(n, sd_pair, eff, a2, sims):
    s = sd_pair / math.sqrt(2); hit = 0
    crit = tq(1 - a2 / 2, n - 1)
    for _ in range(sims):
        d = []
        for _ in range(n):
            y = [rng.gauss(0, s) + (eff if (c & 1) else 0) for c in range(8)]  # bit0 = factor A
            d.append(sum(y[c] for c in range(8) if c & 1) / 4 - sum(y[c] for c in range(8) if not c & 1) / 4)
        hit += tstat(d) > crit
    return hit / sims
SIMS = 4000
a_fam = 0.05 / 3
out = {"method": "Monte Carlo paired t-tests, normal outcomes, SDs from Stage 14; Cornish-Fisher t quantiles",
       "sims_per_scenario": SIMS, "seed": 20261222}
out["I_main_effect"] = {"claimed_n": 48, "n_t_formula_sd1": n_t(0.0127, 0.01, a_fam / 3, 0.8),
    "n_t_formula_sd1.5": n_t(0.0127 * 1.5, 0.01, a_fam / 3, 0.8),
    "mc_power_n48_sd1": sim_main_effect(48, 0.0254, 0.01, a_fam / 3, SIMS),
    "mc_power_n48_sd1.5": sim_main_effect(48, 0.0254 * 1.5, 0.01, a_fam / 3, SIMS)}
mde_h2 = (N.inv_cdf(1 - a_fam / 4) + N.inv_cdf(0.8)) * 0.0254 / math.sqrt(48)
out["I_H2_simple_contrast"] = {"claimed_mde_in_SAP": 0.015, "recomputed_mde_normal": round(mde_h2, 4),
    "mc_power_at_0.01_n48": sim_conj(48, 1, 0.0254, 0.01, a_fam / 2, SIMS)[0],
    "n_needed_for_0.01": n_t(0.0254, 0.01, a_fam / 2, 0.8)}
p, j = sim_conj(86, 3, 0.0238, 0.01, a_fam, SIMS)
out["II_conj3"] = {"claimed_n": 86, "n_t_formula": n_t(0.0238, 0.01, a_fam, 0.8 ** (1 / 3)),
                   "mc_per_test_power": p, "mc_joint_power": j}
p, j = sim_conj(130, 3, 0.878, 0.3, a_fam, SIMS)
out["III_conj3"] = {"claimed_n": 130, "n_t_formula": n_t(0.878, 0.3, a_fam, 0.8 ** (1 / 3)),
                    "mc_per_test_power": p, "mc_joint_power": j}
p, j = sim_conj(102, 3, 0.878, 0.3, 0.05, SIMS)
out["R_conj3"] = {"claimed_n": 102, "n_t_formula": n_t(0.878, 0.3, 0.05, 0.8 ** (1 / 3)),
                  "mc_per_test_power": p, "mc_joint_power": j,
                  "mc_joint_power_n40": sim_conj(40, 3, 0.878, 0.3, 0.05, SIMS)[1]}
# H8 two-hop: test of hop2 effect > 0 at a_fam when true hop2 effect = 0.5*SESOI (the minimum acceptable ratio)
out["III_H8_two_hop_power_if_hop2_eff_0.15"] = sim_conj(130, 1, 0.878, 0.15, a_fam, SIMS)[0]
# Budget, recomputed from first principles
G = 1648
assert 25 * 24 + 7 * 64 + 3 * 200 == G and 25 * 19 + 125 + 448 + 600 == G
lines = {"pilot": 160 * 12, "gate_null": 2 * 400, "smoke": 20 * 2 * 12,
         "I": 8 * 48 * 12, "I_twins": 32 * 12, "III_topup": 82 * 12, "III_core": 4 * 130 * 8,
         "III_dose": 2 * 130 * 8, "III_hop2": 2 * 130 * 8,
         "II_pool": 86 * 12, "II_recip": 4 * 86 * 12, "II_T": 4 * 86 * 8,
         "R_donors": 102 * 12, "R_runs": 6 * 102 * 8}
req = sum(lines.values()) * G
stage13_runs = 2998272  # Stage 13 RESULTS / REPORT: total oracle runs
stage13_minutes = (22 + 41 / 60) + (30 + 13 / 60)  # 18:04:27-18:27:08 and 18:46:31-19:16:44
rate_h = stage13_runs / (stage13_minutes / 60)
out["budget"] = {"required_runs_M": round(req / 1e6, 2), "with_10pct_scoring_M": round(req * 1.1 / 1e6, 2),
    "x_stage13_search_only": round(req / stage13_runs, 1), "x_stage13_with_scoring": round(req * 1.1 / stage13_runs, 1),
    "stage13_active_minutes": round(stage13_minutes, 1), "stage13_rate_M_per_h": round(rate_h / 1e6, 2),
    "est_hours_no_margin": round(req * 1.1 / rate_h, 1), "est_days_2x_margin": round(2 * req * 1.1 / rate_h / 24, 2),
    "caveat": "Stage 13 rate includes its own truth/test scoring and ledger overhead; G=12, the sealed domains and the "
              "1,648-run gate differ from Stage 13, so the rate is an order-of-magnitude estimate"}
print(json.dumps(out, indent=1))
