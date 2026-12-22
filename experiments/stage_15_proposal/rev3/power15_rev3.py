"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev3 power analysis and budget. Pure arithmetic + Monte Carlo on synthetic normal data; no oracle runs.
Run: python3 -I power15_rev3.py
Inputs (raw, from Stage 14 D14L_CF_ANALYSIS.json paired SDs): gain 0.0254 (Part I), 0.0238 (Part II), retains 0.878.
SESOIs unchanged since v1 (ee7ca8a): 0.01 truth gain, 0.3 truth-confirmed retains per lineage."""
import math, random, json
from statistics import NormalDist
N = NormalDist(); z = N.inv_cdf
def tq(p, df):
    x = z(p)
    return x + (x**3 + x) / (4 * df) + (5 * x**5 + 16 * x**3 + 3 * x) / (96 * df**2)
def pw(eff, se, a2, df):  # two-sided test, power in the effect's direction (t critical, normal shift)
    return N.cdf(eff / se - tq(1 - a2 / 2, df))
def n_for(eff, sd, a2, power):
    n = 3
    while pw(eff, sd / math.sqrt(n), a2, n - 1) < power: n += 1
    return n
def tost_power(sd, n, margin, a1):  # true effect 0, both one-sided tests at a1
    se = sd / math.sqrt(n); t = tq(1 - a1, n - 1)
    return max(0.0, 2 * N.cdf(margin / se - t) - 1)
A, FAM = 0.05, 3
a_fam = A / FAM
SD_I, SD_II, SD_R = 0.0254, 0.0238, 0.878
out = {"inputs": {"sd_paired_gain_I": SD_I, "sd_paired_gain_II": SD_II, "sd_paired_retains": SD_R,
                  "sesoi_gain": 0.01, "sesoi_retains": 0.3, "alpha_family": a_fam,
                  "source": "experiments/stage_14/diagnostics/D14L_CF_ANALYSIS.json (n=32 per variant, G=8, library-on condition C)"}}
# ---------------- 1. H2 (Part I simple contrast A1B1C1 vs A0B0C0), alpha_fam/2 two-sided
a_h2 = a_fam / 2
h2 = {"alpha_two_sided": a_h2, "test": "paired t on replicate differences (bootstrap in the SAP; t used for planning)"}
for n in (48, 82, 88):
    row = {}
    for f in (1.0, 1.25, 1.5):
        sd = SD_I * f
        row[f"sd_x{f}"] = {f"eff_{e}": round(pw(e, sd / math.sqrt(n), a_h2, n - 1), 3)
                           for e in (0.005, 0.0075, 0.01, 0.0128, 0.015, 0.02)}
        row[f"sd_x{f}"]["equivalence_power_true0_margin0.01"] = round(tost_power(sd, n, 0.01, a_h2), 3)
        row[f"sd_x{f}"]["mde_power0.8"] = round((tq(1 - a_h2 / 2, n - 1) + z(0.8)) * sd / math.sqrt(n), 4)
    h2[f"n{n}"] = row
h2["n_needed_eff0.01_power0.8"] = n_for(0.01, SD_I, a_h2, 0.8)
rng = random.Random(15)
def mc_paired(n, sd, eff, a2, sims=4000):
    crit = tq(1 - a2 / 2, n - 1); hit = 0
    for _ in range(sims):
        d = [rng.gauss(eff, sd) for _ in range(n)]; m = sum(d) / n
        s = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1)); hit += m / (s / math.sqrt(n)) > crit
    return hit / sims
h2["mc_check_eff0.01"] = {"n48": mc_paired(48, SD_I, 0.01, a_h2), "n82": mc_paired(82, SD_I, 0.01, a_h2)}
# Under a true null, probability of each verdict at n=48 vs 82 (MC)
def verdict_probs(n, sd, eff, a2, margin=0.01, sims=4000):
    crit = tq(1 - a2 / 2, n - 1); t1 = tq(1 - a2, n - 1); c = {"SUPPORTED": 0, "TRIVIAL": 0, "NO EFFECT": 0, "INCONCLUSIVE": 0}
    for _ in range(sims):
        d = [rng.gauss(eff, sd) for _ in range(n)]; m = sum(d) / n
        se = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1)) / math.sqrt(n)
        if abs(m / se) > crit and m > 0:
            c["SUPPORTED" if m >= margin else "TRIVIAL"] += 1
        elif m - t1 * se > -margin and m + t1 * se < margin:
            c["NO EFFECT"] += 1
        else:
            c["INCONCLUSIVE"] += 1
    return {k: round(v / sims, 3) for k, v in c.items()}
h2["verdict_probabilities"] = {f"n{n}_true{e}": verdict_probs(n, SD_I, e, a_h2) for n in (48, 82) for e in (0.0, 0.005, 0.01, 0.015)}
out["H2"] = h2
# ---------------- 2. Transplantation: H6 (3 conjunctive), H7 dose slope, H8 two-hop
nIII = 131
s_cell = SD_R / math.sqrt(2)
alphas = (0.0, 0.25, 0.5, 1.0); am = sum(alphas) / 4; Sxx = sum((x - am) ** 2 for x in alphas)
sd_slope = s_cell / math.sqrt(Sxx)
tr = {"n_donors": nIII, "per_cell_sd": round(s_cell, 4), "dose_levels": alphas, "Sxx": round(Sxx, 4),
      "sd_of_per_donor_slope": round(sd_slope, 4),
      "mme": {"H6_effect_retains": 0.3, "H7_slope_retains_per_unit_alpha": 0.3,
              "H8_hop2_effect_retains": 0.15,
              "H8_mme_reason": "rev2 rule: hop-2 effect >= 50% of the hop-1 effect, whose minimum meaningful value is 0.3"},
      "assumption": "hop-2 and dose-arm per-lineage SD equal to hop-1 (no hop-2 data exist); linear dose-response for H7"}
def block(r):
    p6 = pw(0.3 * r, SD_R / math.sqrt(nIII), a_fam, nIII - 1)
    p7 = pw(0.3 * r, sd_slope / math.sqrt(nIII), a_fam, nIII - 1)
    p8 = pw(0.15 * r, SD_R / math.sqrt(nIII), a_fam, nIII - 1)
    return p6, p7, p8
# Monte Carlo joint for H6a-c (shared T-learned cell) and H7 at r=1
def mc_transplant(n, r, sims=3000):
    c6 = c7 = c67 = 0
    crit = tq(1 - a_fam / 2, n - 1)
    def t(v):
        m = sum(v) / len(v); s = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1)); return m / (s / math.sqrt(len(v)))
    for _ in range(sims):
        learned = [rng.gauss(0.3 * r, s_cell) for _ in range(n)]
        ctr = [[rng.gauss(0, s_cell) for _ in range(n)] for _ in range(3)]
        ok6 = all(t([learned[i] - c[i] for i in range(n)]) > crit for c in ctr)
        slopes = []
        for i in range(n):
            ys = [ctr[0][i], rng.gauss(0.075 * r, s_cell), rng.gauss(0.15 * r, s_cell), learned[i]]  # alpha 0 = naive, 1 = learned
            ym = sum(ys) / 4; slopes.append(sum((a - am) * (y - ym) for a, y in zip(alphas, ys)) / Sxx)
        ok7 = t(slopes) > crit
        c6 += ok6; c7 += ok7; c67 += ok6 and ok7
    return {"H6abc_joint": round(c6 / sims, 3), "H7": round(c7 / sims, 3), "H6abc_and_H7": round(c67 / sims, 3)}
sens = {}
for r in (0.33, 0.5, 0.67, 1.0, 1.5):
    p6, p7, p8 = block(r)
    sens[f"effect_scale_{r}"] = {"H6_per_test": round(p6, 3), "H6abc_joint_indep_approx": round(p6 ** 3, 3),
                                 "H7": round(p7, 3), "H8": round(p8, 3)}
tr["power_at_n131_by_effect_scale"] = sens
tr["mc_joint_n131_scale1"] = mc_transplant(nIII, 1.0)
tr["mc_joint_n131_scale0.67"] = mc_transplant(nIII, 0.67)
tr["n_needed"] = {"H7_power0.8": n_for(0.3, sd_slope, a_fam, 0.8),
                  "H8_power0.8": n_for(0.15, SD_R, a_fam, 0.8),
                  "H8_power0.9": n_for(0.15, SD_R, a_fam, 0.9)}
# R6 joint probability with current design (reproduction of R5 at n=103, alpha 0.05)
p6, p7, p8 = block(1.0)
p_rep = pw(0.3, SD_R / math.sqrt(103), 0.05, 102) ** 3
tr["R6_joint_probability_current_design"] = round(tr["mc_joint_n131_scale1"]["H6abc_and_H7"] * p8 * p_rep, 3)
# R6-testable design: four blocks (H6abc, H7, H8, H9 incl. its own two-hop) each at 0.8^(1/4)
blk = 0.8 ** 0.25; per3 = blk ** (1 / 3)
n6 = n_for(0.3, SD_R, a_fam, per3); n7 = n_for(0.3, sd_slope, a_fam, blk); n8 = n_for(0.15, SD_R, a_fam, blk)
nR = max(n_for(0.3, SD_R, 0.05, blk ** (1 / 4)), n_for(0.15, SD_R, 0.05, blk ** (1 / 4)))  # H9 reproduces H6abc + H8
tr["R6_testable_design"] = {"block_power": round(blk, 4), "n_H6": n6, "n_H7": n7, "n_H8": n8, "n_main": max(n6, n7, n8),
                            "n_reproduction": nR}
out["transplantation"] = tr

# ---------------- 4. Probability of a SUPPORTED verdict (significance AND point estimate >= SESOI)
def p_supported(n, sd_cell, eff, sesoi, a2, k_ctrl, sims=3000):
    """k_ctrl conjunctive comparisons sharing one treatment cell; all must be significant with point >= SESOI."""
    crit = tq(1 - a2 / 2, n - 1); hit = 0
    for _ in range(sims):
        trt = [rng.gauss(eff, sd_cell) for _ in range(n)]
        ok = True
        for _c in range(k_ctrl):
            d = [trt[i] - rng.gauss(0, sd_cell) for i in range(n)]
            m = sum(d) / n; se = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1)) / math.sqrt(n)
            if not (m / se > crit and m >= sesoi): ok = False; break
        hit += ok
    return round(hit / sims, 3)
ps = {}
for scale in (1.0, 1.25, 1.5):
    ps[f"true_effect_{scale}x_SESOI"] = {
        "H2_n82": p_supported(82, SD_I / math.sqrt(2), 0.01 * scale, 0.01, a_fam / 2, 1),
        "H3_main_effect_n82": p_supported(82, 0.0127 / math.sqrt(2), 0.01 * scale, 0.01, a_fam / 3, 1),
        "R2_H4abc_n88": p_supported(88, SD_II / math.sqrt(2), 0.01 * scale, 0.01, a_fam, 3),
        "R5_H6abc_n131": p_supported(131, s_cell, 0.3 * scale, 0.3, a_fam, 3)}
out["p_supported_verdict"] = ps
out["p_supported_note"] = ("Because SUPPORTED also requires the point estimate >= SESOI, P(SUPPORTED) at a true effect exactly "
                           "equal to SESOI is capped near 0.5 per comparison at any n; the 'power 0.8' figures above are "
                           "significance power only.")
# ---------------- 3. Budget
G = 1648
nI, nII, nR3 = 82, 88, 103  # nII 87 -> 88 after the rev3 audit (exact noncentral t; 14_AUDIT_rev3.md)
nMain = tr["R6_testable_design"]["n_main"]; nRep6 = tr["R6_testable_design"]["n_reproduction"]
items = [
 ("0", "Variance pilot (160 lineages x 12)", 160 * 12),
 ("0", "Gate null calibration (400 null generations x {C off, C on})", 2 * 400),
 ("0", "Ledger kill/resume smoke (20 x 2 x 12)", 20 * 2 * 12),
 ("0", "Synthetic-domain practice runs for integration (32 lineages x 12; no sealed data)", 32 * 12),
 ("I", "Part I factorial 8 x 82 x 12", 8 * nI * 12),
 ("I", "Part I A/A seed twins (16 reps x 2 cells x 12)", 32 * 12),
 ("III", "Part III donor top-up to 131 (131 - 82) x 12", (nIII - nI) * 12),
 ("III", "Part III recipients learned/naive/scrambled/yoked 4 x 131 x 8", 4 * nIII * 8),
 ("III", "Part III dose arms 0.25, 0.5: 2 x 131 x 8", 2 * nIII * 8),
 ("II", "Part II library pool 88 x 12", nII * 12),
 ("II", "Part II recipients V/U/S/E 4 x 88 x 12", 4 * nII * 12),
 ("II", "Part II-T transfer V/U/S/E 4 x 88 x 8", 4 * nII * 8),
 ("R", "Reproduction donors 103 x 12", nR3 * 12),
 ("R", "Reproduction of R5 core 4 x 103 x 8", 4 * nR3 * 8),
 ("opt", "Two-hop estimation only (H8 underpowered): 2 x 131 x 8", 2 * nIII * 8),
 ("opt", "D1 oracle-gate diagnostic 82 x 12 x (1648 + 2400)/1648", round(nI * 12 * (G + 2400) / G)),
 ("opt", "E24 compute-amortisation 48 x 24", 48 * 24),
]
bud = {"lines": [], "tiers_M": {}}
for t, lab, g in items:
    bud["lines"].append({"tier": t, "item": lab, "runs_M": round(g * G / 1e6, 2)})
    bud["tiers_M"][t] = round(bud["tiers_M"].get(t, 0) + g * G / 1e6, 2)
T = bud["tiers_M"]
s13 = 2998272
def tot(keys): return sum(T[k] for k in keys)
bud["initial_experiment_Part_I_only"] = {"tiers": "0 + I", "search_M": round(tot(["0", "I"]), 2),
    "with_scoring_M": round(tot(["0", "I"]) * 1.1, 2), "x_stage13": round(tot(["0", "I"]) * 1.1e6 / s13, 1)}
bud["full_programme_required"] = {"tiers": "0 + I + III + II + R", "search_M": round(tot(["0", "I", "III", "II", "R"]), 2),
    "with_scoring_M": round(tot(["0", "I", "III", "II", "R"]) * 1.1, 2),
    "x_stage13": round(tot(["0", "I", "III", "II", "R"]) * 1.1e6 / s13, 1)}
bud["part_I_change_48_to_82_M"] = round(8 * (82 - 48) * 12 * G / 1e6, 2)
r6_extra = ((nMain - nIII) * (12 + 6 * 8) + nIII * 2 * 8 + (nRep6 - nR3) * (12 + 4 * 8) + nRep6 * 2 * 8) * G
bud["R6_testable_extra_M"] = round(r6_extra / 1e6, 2)
rate_h = 3.40e6
bud["runtime_hours_no_margin"] = {"part_I_only": round(bud["initial_experiment_Part_I_only"]["with_scoring_M"] * 1e6 / rate_h, 1),
                                  "full_programme": round(bud["full_programme_required"]["with_scoring_M"] * 1e6 / rate_h, 1)}
out["budget"] = bud
print(json.dumps(out, indent=1))
