"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: independent statistical adversarial audit (Phase 3). No oracle runs; synthetic normal data only.

Independence from rev3: nothing is imported from power15_rev3.py or audit15_rev3.py. Variance inputs are
re-derived from the raw Stage 14 rows (experiments/stage_14/data/cf14/cf14_rows.jsonl), t quantiles come from
numerics_rev4.py (incomplete-beta method), and power is computed two ways:
  (i)  exact simulation of the t statistic from its sufficient statistics (mean ~ N, variance ~ scaled chi-square),
       or of the full per-replicate cell structure where tests share a cell;
  (ii) a closed-form normal-shift approximation with the exact t critical value.
Run: python3 -I -B stat_audit15_rev4.py [repo_root]"""
import itertools, json, math, os, random, statistics as st, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from statistics import NormalDist
import numerics_rev4 as M

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../..")
N = NormalDist()
A_FAM = 0.05 / 3
OUT = {"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED", "method": __doc__.split("\n")[2].strip()}

# ---------------------------------------------------------------- 0. inputs re-derived from raw Stage 14 rows
rows = [json.loads(l) for l in open(os.path.join(ROOT, "experiments/stage_14/data/cf14/cf14_rows.jsonl"))]
V = {}
for r in rows:
    V.setdefault(r["variant"], {})[r["rep"]] = r
cum_gain = lambda r: sum(max(0.0, g.get("confirm_gain", 0.0)) for g in r["gens"] if g.get("retained"))
conf_gt0 = lambda r: sum(1 for g in r["gens"] if g.get("retained") and g.get("confirm_gain", 0.0) > 0)
conf_d02 = lambda r: sum(1 for g in r["gens"] if g.get("retained") and g.get("confirm_gain", 0.0) > 0.02)
def pair_sds(f):
    o = {}
    for a, b in itertools.combinations(sorted(V), 2):
        d = [f(V[a][i]) - f(V[b][i]) for i in sorted(V[a]) if i in V[b]]
        o[f"{a}-{b}"] = round(st.stdev(d), 4)
    return o
sd_gain, sd_conf, sd_conf02 = pair_sds(cum_gain), pair_sds(conf_gt0), pair_sds(conf_d02)
SD_I = max(sd_gain.values()); SD_II = sd_gain["C_REPRO-C_SCR"]; SD_R = max(sd_conf.values())
OUT["inputs_rederived"] = {
    "n_rows": len(rows), "paired_sd_cumulative_confirmed_gain": sd_gain, "paired_sd_confirmed_retains_gain_gt_0": sd_conf,
    "paired_sd_confirmed_retains_gain_gt_0.02": sd_conf02,
    "SD_I_used": SD_I, "SD_II_used": SD_II, "SD_R_used": SD_R,
    "matches_rev3_inputs": SD_I == 0.0254 and SD_II == 0.0238 and round(SD_R, 3) == 0.878,
    "observation": ("rev3's retain SD (0.878) counts a retain as confirmed when its confirm-suite gain is > 0. Stage 15 "
                    "counts it as truth-confirmed only when the gain is > 0.02, which on the same Stage 14 rows gives a "
                    "paired SD of at most %.3f. The 0.878 proxy is therefore conservative for the SD, but counts under "
                    "the 0.02 rule are sparser (more zeros), so the normal approximation is less accurate." % max(sd_conf02.values()))}

# ---------------------------------------------------------------- helpers
def tcrit(a2, df):
    return M.t_quantile(1 - a2 / 2, df)

def power_normal(n, sd, eff, a2):
    return N.cdf(eff / (sd / math.sqrt(n)) - tcrit(a2, n - 1))

def power_sim(n, sd, eff, a2, sims, rng):
    """Exact for normal data: simulate the mean and the sample variance from their sampling distributions."""
    c = tcrit(a2, n - 1); df = n - 1; hit = 0
    for _ in range(sims):
        m = rng.gauss(eff, sd / math.sqrt(n)); s2 = sd * sd * rng.gammavariate(df / 2, 2.0) / df
        hit += m / math.sqrt(s2 / n) > c
    return hit / sims

def n_required(sd, eff, a2, target):
    n = 4
    while power_normal(n, sd, eff, a2) < target:
        n += 1
    return n

def tost_sim(n, sd, margin, a1, sims, rng, eff=0.0):
    c = M.t_quantile(1 - a1, n - 1); df = n - 1; hit = 0
    for _ in range(sims):
        m = rng.gauss(eff, sd / math.sqrt(n)); se = math.sqrt(sd * sd * rng.gammavariate(df / 2, 2.0) / df / n)
        hit += (m - c * se > -margin) and (m + c * se < margin)
    return hit / sims

def tstat(v):
    n = len(v); m = sum(v) / n; s = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)); return m / (s / math.sqrt(n)) if s > 0 else 0.0

def joint_shared(n, cell_sd, eff, k, a2, sims, rng):
    """k comparisons, one treatment cell shared, independent control cells; all k must be significant (IUT)."""
    c = tcrit(a2, n - 1); hit = 0; single = 0
    for _ in range(sims):
        trt = [rng.gauss(eff, cell_sd) for _ in range(n)]
        ok = True; first = None
        for j in range(k):
            sig = tstat([trt[i] - rng.gauss(0.0, cell_sd) for i in range(n)]) > c
            if j == 0: first = sig
            if not sig: ok = False; break
        hit += ok; single += first
    return hit / sims, single / sims

rng = random.Random(20261222)
SIMS = 40000
# ---------------------------------------------------------------- 1. tests at the SESOI, SD x 1.0 / 1.25 / 1.5
alphas = (0.0, 0.25, 0.5, 1.0); am = sum(alphas) / 4; Sxx = sum((a - am) ** 2 for a in alphas)
TESTS = {  # name: (n, paired SD, SESOI, two-sided alpha, note)
    "H2a_gain_g4_to_g12": (82, SD_I, 0.01, A_FAM / 2, "Part I simple contrast A1B1C1 vs A0B0C0"),
    "H2b_second_or_later_retains": (82, SD_R, 0.3, A_FAM / 2, "retain-count SD proxy 0.878 (Part III proxy; no Part I retain SD exists)"),
    "H3_main_effect_worst_Holm_step": (82, SD_I / 2, 0.01, A_FAM / 3, "main-effect contrast: cell SD SD_I/sqrt2, contrast of 4 vs 4 cells -> SD_I/2"),
    "H4_single_component": (88, SD_II, 0.01, A_FAM, "one of H4a-c"),
    "H5_single_component": (88, SD_R, 0.3, A_FAM, "retains on sealed set A; SD proxy 0.878"),
    "H6_single_component": (131, SD_R, 0.3, A_FAM, "one of H6a-c"),
    "H7_dose_slope": (131, (SD_R / math.sqrt(2)) / math.sqrt(Sxx), 0.3, A_FAM, "per-donor OLS slope over alpha in {0,.25,.5,1}"),
    "H8_two_hop": (131, SD_R, 0.15, A_FAM, "estimation only in rev3; hop-2 SD assumed equal to hop-1"),
    "H9_single_component": (103, SD_R, 0.3, 0.05, "reproduction"),
}
single = {}
for name, (n, sd, eff, a2, note) in TESTS.items():
    row = {"n": n, "paired_sd": round(sd, 4), "sesoi": eff, "alpha_two_sided": round(a2, 6), "note": note}
    for f in (1.0, 1.25, 1.5):
        row[f"sd_x{f}"] = {"power_normal": round(power_normal(n, sd * f, eff, a2), 3),
                           "power_exact_sim": round(power_sim(n, sd * f, eff, a2, SIMS, rng), 3)}
    row["n_for_power_0.8"] = {f"sd_x{f}": n_required(sd * f, eff, a2, 0.8) for f in (1.0, 1.25)}
    single[name] = row
OUT["single_test_power"] = single
OUT["single_test_power_note"] = "power_exact_sim uses %d simulations (Monte Carlo SE <= 0.0025)." % SIMS
# ---------------------------------------------------------------- 2. joint (intersection-union) power with shared cells
JS = 12000
joint = {}
for f in (1.0, 1.25):
    j4, s4 = joint_shared(88, SD_II * f / math.sqrt(2), 0.01, 3, A_FAM, JS, rng)
    j5, _ = joint_shared(88, SD_R * f / math.sqrt(2), 0.3, 3, A_FAM, JS, rng)
    j6, s6 = joint_shared(131, SD_R * f / math.sqrt(2), 0.3, 3, A_FAM, JS, rng)
    j9, _ = joint_shared(103, SD_R * f / math.sqrt(2), 0.3, 3, 0.05, JS, rng)
    # R4 = H2a and H2b (separate endpoints of the same lineages; correlation unknown -> report independence and
    # perfect-positive-dependence bounds)
    pa, pb = power_normal(82, SD_I * f, 0.01, A_FAM / 2), power_normal(82, SD_R * f, 0.3, A_FAM / 2)
    joint[f"sd_x{f}"] = {"R2_H4abc_n88": round(j4, 3), "H5_three_controls_n88": round(j5, 3),
                         "R5_H6abc_n131": round(j6, 3), "H9_H6abc_reproduction_n103": round(j9, 3),
                         "R4_H2a_and_H2b_n82_bounds": [round(pa * pb, 3), round(min(pa, pb), 3)],
                         "R5_reproduced_R5_and_H9": round(j6 * j9, 3)}
OUT["joint_power"] = joint
OUT["joint_power_note"] = ("%d simulations per cell. H4d (knockout) and the H6d precondition are not included: H4d has no "
                           "variance estimate, and H6d is a testability gate, not a significance test." % JS)
# ---------------------------------------------------------------- 3. equivalence (TOST) power at a true zero
eq = {}
for name, (n, sd, margin, a2) in {"H2a": (82, SD_I, 0.01, A_FAM / 2), "H2b": (82, SD_R, 0.3, A_FAM / 2),
                                   "H3_main_effect": (82, SD_I / 2, 0.01, A_FAM / 3), "H4_component": (88, SD_II, 0.01, A_FAM),
                                   "H6_component": (131, SD_R, 0.3, A_FAM)}.items():
    eq[name] = {f"sd_x{f}": round(tost_sim(n, sd * f, margin, a2, SIMS, rng), 3) for f in (1.0, 1.25)}
OUT["equivalence_power_true_zero"] = eq
OUT["equivalence_note"] = "TOST with each one-sided test at the test's two-sided alpha (the rev3 convention: alpha_fam/2 for H2)."
# ---------------------------------------------------------------- 4. multiplicity: what is actually controlled
claims = [("H1", A_FAM), ("H2a+H2b (Bonferroni pair)", A_FAM), ("H3a-c (Holm)", A_FAM), ("R2 = H4a-c IUT", A_FAM),
          ("H4d", A_FAM), ("H5 (IUT)", A_FAM), ("R5 = H6a-c IUT", A_FAM), ("H7", A_FAM)]
ub = sum(a for _, a in claims)
# Monte Carlo of the directional false-claim probability under the global null with independent statistics
mc_hits = 0; MS = 200000; z1 = N.inv_cdf(1 - A_FAM / 2); z2 = N.inv_cdf(1 - A_FAM / 4); zh = [N.inv_cdf(1 - A_FAM / k / 2) for k in (3, 2, 1)]
for _ in range(MS):
    any_claim = rng.gauss(0, 1) > z1                                         # H1
    any_claim |= rng.gauss(0, 1) > z2 or rng.gauss(0, 1) > z2                 # H2a or H2b (each a claim)
    zs = sorted((rng.gauss(0, 1) for _ in range(3)), reverse=True)            # Holm step-down, directional
    any_claim |= zs[0] > zh[0]
    any_claim |= all(rng.gauss(0, 1) > z1 for _ in range(3))                  # R2 IUT
    any_claim |= rng.gauss(0, 1) > z1                                         # H4d
    any_claim |= all(rng.gauss(0, 1) > z1 for _ in range(3))                  # H5
    any_claim |= all(rng.gauss(0, 1) > z1 for _ in range(3))                  # R5
    any_claim |= rng.gauss(0, 1) > z1                                         # H7
    mc_hits += any_claim
OUT["multiplicity"] = {
    "claim_families": [{"family": c, "alpha": round(a, 5)} for c, a in claims],
    "union_bound_two_sided": round(ub, 4),
    "least_favourable_directional_bound": round(ub / 2, 4),
    "mc_directional_any_false_claim_global_null_independent": round(mc_hits / MS, 4),
    "finding": ("Each claim family is tested at alpha_fam = 0.0167, but Part I alone contains three such families "
                "(H1, the H2 pair, H3a-c) and Parts II-III contain five more (R2, H4d, H5, R5, H7). The SAP sentence "
                "'Across families: Bonferroni with alpha_fam = 0.05/3 for I, II and III. Any public claim must survive "
                "it' therefore controls the error rate per claim family, not across the programme. Under the global "
                "null the probability of at least one false directional claim is about %.3f with independent statistics, "
                "below 0.05 only because the intersection-union claims almost never pass when all their components are "
                "null. Under a least-favourable configuration (every IUT with all but one component truly positive) the "
                "directional bound is %.4f, above 0.05. This is not an error in any single test; it is a mismatch "
                "between the stated scope of control and the actual allocation. New blocker X14." % (mc_hits / MS, ub / 2)),
    "options": ["Declare per-family control explicitly and report the programme-wide bound next to every claim.",
                "Or allocate alpha within each part (e.g. Part I: H1 0.005, H2 pair 0.005, H3 Holm 0.0067).",
                "Or a fixed-sequence gatekeeping order within each part (e.g. H1 -> R4 -> H3), which keeps alpha_fam per part."]}
# ---------------------------------------------------------------- 5. missing data: worst-case imputation plus complete-case
def missing_power(n, cell_sd, eff, a2, frac, sims, rng):
    c = tcrit(a2, n - 1); k = int(round(frac * n)); both = cc = wc = 0
    for _ in range(sims):
        T = [rng.gauss(eff, cell_sd) for _ in range(n)]; Cc = [rng.gauss(0.0, cell_sd) for _ in range(n)]
        miss_t = set(rng.sample(range(n), k)); miss_c = set(rng.sample(range(n), k))
        obsT = [T[i] for i in range(n) if i not in miss_t]; obsC = [Cc[i] for i in range(n) if i not in miss_c]
        tmin, cmax = min(obsT), max(obsC)
        d_wc = [(tmin if i in miss_t else T[i]) - (cmax if i in miss_c else Cc[i]) for i in range(n)]
        d_cc = [T[i] - Cc[i] for i in range(n) if i not in miss_t and i not in miss_c]
        s_wc = tstat(d_wc) > c; s_cc = tstat(d_cc) > tcrit(a2, len(d_cc) - 1)
        wc += s_wc; cc += s_cc; both += s_wc and s_cc
    return {"worst_case": round(wc / sims, 3), "complete_case": round(cc / sims, 3), "both_required": round(both / sims, 3)}
MSIMS = 6000
miss = {}
for frac in (0.0, 0.0125, 0.025, 0.05):
    miss[f"missing_{frac}"] = {"H2a_n82": missing_power(82, SD_I / math.sqrt(2), 0.01, A_FAM / 2, frac, MSIMS, rng),
                               "H6_component_n131": missing_power(131, SD_R / math.sqrt(2), 0.3, A_FAM, frac, MSIMS, rng)}
OUT["missing_data"] = miss
OUT["missing_data_finding"] = (
    "Missingness is applied MCAR, independently to the treatment and control cell. Worst-case-for-hypothesis imputation "
    "(missing treatment = observed treatment minimum, missing control = observed control maximum) plus the requirement "
    "that complete-case analysis also passes. See the table for how fast power falls as missingness rises toward the "
    "5%% INCONCLUSIVE limit. If power at 2.5%% missing is far below 0.8, the rule turns ordinary attrition into a "
    "near-certain non-SUPPORTED verdict, and a pre-specified tipping-point (delta-adjusted) analysis is a better "
    "conservative alternative. New blocker X15 (a human decision, not a correction made here).")
# ---------------------------------------------------------------- 6. sample-size escalation via an external pilot
def chi2_lower_q(p, df):
    return M.chi2_quantile(p, df)
def escalation(m_pilot, n_plan, sd_true, eff, a2, sims, rng, budget_cap):
    """External pilot of m_pilot replicates on disjoint seeds; SD upper one-sided 80% bound; n only increases.
    The confirmatory data are fresh, so the final test's type I error is unaffected by construction (checked)."""
    df = m_pilot - 1; q20 = chi2_lower_q(0.20, df)
    ns = []; pw_true = []; t1 = 0; over = 0
    for _ in range(sims):
        s = sd_true * math.sqrt(rng.gammavariate(df / 2, 2.0) / df)
        s_up = s * math.sqrt(df / q20)
        n_new = max(n_plan, n_required(s_up, eff, a2, 0.8))
        if n_new > budget_cap: over += 1
        ns.append(n_new)
        pw_true.append(power_normal(n_new, sd_true, eff, a2))
        # type I at the final analysis, fresh data of size n_new under a true zero
        mm = rng.gauss(0.0, sd_true / math.sqrt(n_new)); dfx = n_new - 1
        se = math.sqrt(sd_true ** 2 * rng.gammavariate(dfx / 2, 2.0) / dfx / n_new)
        t1 += abs(mm / se) > tcrit(a2, dfx)
    ns.sort()
    return {"m_pilot": m_pilot, "median_n": ns[len(ns) // 2], "p90_n": ns[int(0.9 * len(ns))],
            "mean_power_at_true_sd": round(sum(pw_true) / sims, 3), "type1_two_sided_final": round(t1 / sims, 4),
            "nominal_alpha": round(a2, 5), "p_n_exceeds_cap": round(over / sims, 3), "budget_cap_n": budget_cap}
esc = {}
for f in (1.0, 1.25):
    esc[f"true_sd_x{f}"] = [escalation(m, 82, SD_I * f, 0.01, A_FAM / 2, 4000, rng, 128) for m in (10, 20, 40)]
# prohibited contrast: unblinded internal 'promising zone' increase that reuses the interim data
def promising_zone(n1, n2_plan, sd, a2, sims, rng):
    c = tcrit(a2, n1 + n2_plan - 1); t1 = 0
    for _ in range(sims):
        x1 = [rng.gauss(0, sd) for _ in range(n1)]
        t_int = tstat(x1)
        n2 = n2_plan * 2 if 0.5 < t_int < c else n2_plan      # increase only when the interim looks 'promising'
        x = x1 + [rng.gauss(0, sd) for _ in range(n2)]
        t1 += abs(tstat(x)) > tcrit(a2, len(x) - 1)
    return round(t1 / sims, 4)
esc["prohibited_unblinded_reuse_type1"] = {"alpha_nominal_two_sided": 0.05,
                                           "type1": promising_zone(41, 41, SD_I, 0.05, 20000, rng),
                                           "note": "interim at n=41 of 82; n doubled when 0.5 < t < critical; naive pooled test"}
def optional_stopping(n1, n2, sd, a2, sims, rng):
    c1 = tcrit(a2, n1 - 1); c2 = tcrit(a2, n1 + n2 - 1); t1 = 0
    for _ in range(sims):
        x = [rng.gauss(0, sd) for _ in range(n1)]
        if abs(tstat(x)) > c1: t1 += 1; continue
        x += [rng.gauss(0, sd) for _ in range(n2)]
        t1 += abs(tstat(x)) > c2
    return round(t1 / sims, 4)
esc["prohibited_optional_stopping_type1"] = {"alpha_nominal_two_sided": 0.05, "type1": optional_stopping(41, 41, SD_I, 0.05, 20000, rng),
                                             "note": "unadjusted look at n=41 and at n=82, claim if either is significant"}
OUT["sample_size_escalation"] = esc
OUT["sample_size_escalation_finding"] = (
    "With an external pilot on disjoint seeds, whose outcome data never enter the confirmatory analysis, and an n that "
    "depends only on the pilot SD and only increases, the final test's type I error stays at the nominal level (the "
    "simulated type1_two_sided_final column), and the estimand (same endpoints, cells, G and SESOI) is unchanged. "
    "Conditions that must be written into the prereg: (1) the pilot releases only a variance estimate computed from "
    "A/A twin differences and within-cell spread, never a treatment contrast; (2) n may only increase; (3) the "
    "budget-cap decision (drop a part if n exceeds the authorised budget) depends only on that variance estimate. "
    "Outcome-dependent stopping is what breaks error control: an unadjusted second look inflates the type I error "
    "(prohibited_optional_stopping_type1). The specific unblinded 'promising zone' increase simulated here inflates it "
    "only slightly (prohibited_unblinded_reuse_type1), but such rules are prohibited because their inflation depends on "
    "the rule's details. Separately, the upper-80%% bound rule with a small pilot raises n far above the plan even when "
    "the true SD equals the proxy, and often past the 1.25x-SD budget cap (p_n_exceeds_cap). A pilot of at least 40 "
    "replicates is needed for the rule to be usable.")
# ---------------------------------------------------------------- 7. donor eligibility (H6d) and attrition
def kmin(n):
    k = 0
    while M.cp_lower(k, n) < 0.5:
        k += 1
    return k
elig = {"k_min_for_cp_lower_ge_0.5": {str(n): kmin(n) for n in (131, 125, 118, 105)}}
pp = {}
for pi in (0.6, 0.65, 0.7, 0.75, 0.8, 0.9):
    km = kmin(131)
    pp[str(pi)] = round(1 - M.binom_cdf(km - 1, 131, pi), 3)
elig["p_rule_passes_n131_by_true_share"] = pp
# intention-to-treat dilution: donors with D < tau assumed to transmit no effect
dil = {}
for pi in (1.0, 0.8, 0.65, 0.5):
    j6, _ = joint_shared(131, SD_R / math.sqrt(2), 0.3 * pi, 3, A_FAM, 6000, rng)
    dil[str(pi)] = {"H6_single": round(power_normal(131, SD_R, 0.3 * pi, A_FAM), 3), "R5_joint": round(j6, 3)}
elig["itt_power_if_only_share_pi_of_donors_transmit"] = dil
att = {}
for nn in (131, 125, 118):
    att[str(nn)] = {"H6_single": round(power_normal(nn, SD_R, 0.3, A_FAM), 3), "H7": round(power_normal(nn, single["H7_dose_slope"]["paired_sd"], 0.3, A_FAM), 3)}
elig["attrition_power"] = att
elig["finding"] = ("The CP rule needs a large true share of changed donors: with 131 donors it passes with probability "
                   "%.2f if 65%% changed and %.2f if 70%% changed. Under intention to treat, unchanged donors dilute the "
                   "effect; if only 65%% of donors transmit, R5 joint power falls to %.2f. A NOT TESTABLE outcome is "
                   "therefore a realistic result, not an edge case." % (pp["0.65"], pp["0.7"], dil["0.65"]["R5_joint"]))
OUT["donor_eligibility_and_attrition"] = elig
# ---------------------------------------------------------------- 8. H8 and the boundaries of the H7 result
OUT["H8"] = {"power_n131_exact_sim": single["H8_two_hop"]["sd_x1.0"]["power_exact_sim"],
             "n_for_0.8": single["H8_two_hop"]["n_for_power_0.8"]["sd_x1.0"],
             "classification": "INSUFFICIENTLY TESTABLE UNDER CURRENT BUDGET (unchanged)",
             "H7_scope": ("H7 being well powered says only that a dose-response in one hop is detectable. It says nothing "
                          "about a second hop, so it cannot support second-order RSI.")}
# ---------------------------------------------------------------- 9. agreement with rev3 (comparison only; rev3 values typed here as literals)
rev3 = {"H2a_n82_power": 0.805, "H6abc_joint": 0.83, "H7": 0.951, "H8": 0.323, "H8_n": 362, "R2_joint_n88": 0.84}
mine = {"H2a_n82_power": single["H2a_gain_g4_to_g12"]["sd_x1.0"]["power_exact_sim"], "H6abc_joint": joint["sd_x1.0"]["R5_H6abc_n131"],
        "H7": single["H7_dose_slope"]["sd_x1.0"]["power_exact_sim"], "H8": single["H8_two_hop"]["sd_x1.0"]["power_exact_sim"],
        "H8_n": single["H8_two_hop"]["n_for_power_0.8"]["sd_x1.0"], "R2_joint_n88": joint["sd_x1.0"]["R2_H4abc_n88"]}
OUT["comparison_with_rev3"] = {k: {"rev3": rev3[k], "rev4": mine[k], "agree": abs(rev3[k] - mine[k]) <= (2 if k == "H8_n" else 0.02)} for k in rev3}
print(json.dumps(OUT, indent=1, ensure_ascii=False))
