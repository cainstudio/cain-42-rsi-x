"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: operating characteristics of candidate SUPPORTED decision rules (blocker X4). No oracle runs.

No rule is chosen here. The comparison is computed before any Stage 15 data exist and is presented to the
independent operator for a documented decision before preregistration.

Rules (one comparison, true effect theta, estimate m, standard error se, two-sided level alpha):
  A   SUPPORTED if t > t(1-alpha/2) in the preregistered direction. NO EFFECT if TOST at +/-SESOI passes.
      Otherwise INCONCLUSIVE. Magnitude is reported, but SUPPORTED makes no claim that it reaches the SESOI.
  B   (rev3 rule) SUPPORTED if significant AND m >= SESOI. TRIVIAL if significant AND m < SESOI. NO EFFECT by TOST.
      Otherwise INCONCLUSIVE.
  C   Confidence-interval zones. L, U = two-sided (1-alpha) CI; Le, Ue = (1-2alpha) CI used for equivalence.
        MEANINGFUL         L >= SESOI (minimum-effect test: the effect is shown to be at least the SESOI)
        POSITIVE-UNSIZED   L > 0, L < SESOI, U > SESOI (positive; meaningful size neither shown nor excluded)
        NEGLIGIBLE         Le > -SESOI and Ue < SESOI (shown smaller than the SESOI in both directions)
        TRIVIAL-POSITIVE   L > 0 and U <= SESOI (positive but shown below the SESOI)
        INCONCLUSIVE       otherwise
      C-strict: SUPPORTED = MEANINGFUL.  C-lenient: SUPPORTED = MEANINGFUL or POSITIVE-UNSIZED.
Conjunctive claims (R2, R5): SUPPORTED iff every component is SUPPORTED under the same rule.
Exact for single comparisons (sufficient-statistic simulation). For 3-way conjunctions with a shared treatment
cell, the means are simulated exactly with their correlation; the three variance estimates are drawn
independently (approximation; df >= 87, so the effect is small).
Run: python3 -I -B decision_rules15_rev4.py"""
import json, math, os, random, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numerics_rev4 as M

A_FAM = 0.05 / 3
SCEN = {  # name: (n, paired SD, SESOI, alpha two-sided, k components sharing the treatment cell)
    "H2a_n82": (82, 0.0254, 0.01, A_FAM / 2, 1),
    "H3_main_effect_n82": (82, 0.0127, 0.01, A_FAM / 3, 1),
    "R2_H4abc_n88": (88, 0.0238, 0.01, A_FAM, 3),
    "R5_H6abc_n131": (131, 0.878, 0.3, A_FAM, 3),
}
MULTS = (0.0, 0.5, 1.0, 1.25, 1.5)
SIMS = 20000


def classify(m, se, df, sesoi, a2):
    tc = M.t_quantile(1 - a2 / 2, df); t1 = M.t_quantile(1 - a2, df)
    sig = m / se > tc
    L, U = m - tc * se, m + tc * se
    Le, Ue = m - t1 * se, m + t1 * se
    equiv = Le > -sesoi and Ue < sesoi
    A = "SUPPORTED" if sig else ("NO EFFECT" if equiv else "INCONCLUSIVE")
    B = ("SUPPORTED" if m >= sesoi else "TRIVIAL") if sig else ("NO EFFECT" if equiv else "INCONCLUSIVE")
    if L >= sesoi:
        C = "MEANINGFUL"
    elif L > 0 and U > sesoi:
        C = "POSITIVE-UNSIZED"
    elif L > 0:
        C = "TRIVIAL-POSITIVE"
    elif equiv:
        C = "NEGLIGIBLE"
    else:
        C = "INCONCLUSIVE"
    return {"A": A, "B": B, "C": C,
            "A_sup": A == "SUPPORTED", "B_sup": B == "SUPPORTED",
            "Cs_sup": C == "MEANINGFUL", "Cl_sup": C in ("MEANINGFUL", "POSITIVE-UNSIZED")}


rng = random.Random(4242)
out = {"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED", "rules": __doc__.split("Rules")[1].split("Exact for")[0].strip(),
       "sims_per_cell": SIMS, "scenarios": {}}
for name, (n, sd, sesoi, a2, k) in SCEN.items():
    df = n - 1
    cell_sd = sd / math.sqrt(2)
    res = {"n": n, "paired_sd": sd, "sesoi": sesoi, "alpha_two_sided": round(a2, 6), "components": k}
    for mult in MULTS:
        theta = mult * sesoi
        cnt = {}
        sup = {"A": 0, "B": 0, "C-strict": 0, "C-lenient": 0}
        for _ in range(SIMS):
            if k == 1:
                m = rng.gauss(theta, sd / math.sqrt(n))
                se = math.sqrt(sd * sd * rng.gammavariate(df / 2, 2.0) / df / n)
                c = classify(m, se, df, sesoi, a2)
                for r in ("A", "B", "C"):
                    cnt[f"{r}:{c[r]}"] = cnt.get(f"{r}:{c[r]}", 0) + 1
                sup["A"] += c["A_sup"]; sup["B"] += c["B_sup"]; sup["C-strict"] += c["Cs_sup"]; sup["C-lenient"] += c["Cl_sup"]
            else:
                mt = rng.gauss(theta, cell_sd / math.sqrt(n))
                allA = allB = allCs = allCl = True
                for _j in range(k):
                    m = mt - rng.gauss(0.0, cell_sd / math.sqrt(n))
                    se = math.sqrt(sd * sd * rng.gammavariate(df / 2, 2.0) / df / n)
                    c = classify(m, se, df, sesoi, a2)
                    allA &= c["A_sup"]; allB &= c["B_sup"]; allCs &= c["Cs_sup"]; allCl &= c["Cl_sup"]
                sup["A"] += allA; sup["B"] += allB; sup["C-strict"] += allCs; sup["C-lenient"] += allCl
        row = {"P_SUPPORTED": {r: round(v / SIMS, 4) for r, v in sup.items()}}
        if k == 1:
            row["verdict_distribution"] = {key: round(v / SIMS, 4) for key, v in sorted(cnt.items())}
        res[f"theta_{mult}x_SESOI"] = row
    res["false_positive_P_SUPPORTED_at_zero"] = res["theta_0.0x_SESOI"]["P_SUPPORTED"]
    res["P_SUPPORTED_at_half_SESOI_trivial_effect"] = res["theta_0.5x_SESOI"]["P_SUPPORTED"]
    res["false_negative_1_minus_P_SUPPORTED_at_SESOI"] = {r: round(1 - v, 4) for r, v in res["theta_1.0x_SESOI"]["P_SUPPORTED"].items()}
    out["scenarios"][name] = res
out["reading_guide"] = {
    "A": "Highest power; at a true effect of half the SESOI it still says SUPPORTED often, so SUPPORTED means 'a positive effect exists', not 'a meaningful effect exists'.",
    "B": "rev3 rule. Caps P(SUPPORTED) near 0.5 per comparison at a true effect equal to the SESOI, for any n; protects against declaring trivial effects meaningful.",
    "C-strict": "SUPPORTED only when the CI excludes everything below the SESOI. Near alpha at a true effect equal to the SESOI; needs a true effect well above the SESOI or a much larger n.",
    "C-lenient": "Equals A minus the cases where the CI shows the effect is below the SESOI. Close to A in power, with an explicit 'trivial' outcome.",
}
print(json.dumps(out, indent=1, ensure_ascii=False))
