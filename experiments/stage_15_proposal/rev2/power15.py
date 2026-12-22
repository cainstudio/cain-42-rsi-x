"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev2: sample sizes and compute budget. Pure arithmetic; no oracle runs.
Run: python3 -I power15.py
Variance inputs come from Stage 14 (D14L_CF_ANALYSIS.json): the largest paired SD per endpoint family.
SESOIs were committed in v1 (ee7ca8a), before those variances were inspected."""
from statistics import NormalDist
import math, json
z = NormalDist().inv_cdf
ALPHA, FAMILIES = 0.05, 3            # Bonferroni across claim families I, II, III, for public claims
SD_PAIRED_GAIN_I, SD_PAIRED_GAIN_II, SD_RETAINS_III = 0.0254, 0.0238, 0.878
SESOI_GAIN, SESOI_RETAINS = 0.01, 0.3
PER_TEST_POWER_CONJ3 = 0.8 ** (1 / 3)  # 3 conjunctive tests -> joint power >= 0.8 (independence approx.)

def n_sup(sd, m, a2, p):  # paired mean difference, two-sided a2
    return math.ceil(((z(1 - a2 / 2) + z(p)) * sd / m) ** 2)

def n_eqv(sd, m, a, p=0.8):  # TOST, true difference 0
    return math.ceil(((z(1 - a) + z(1 - (1 - p) / 2)) * sd / m) ** 2)

a_fam = ALPHA / FAMILIES
sd_main = SD_PAIRED_GAIN_I / 2       # 2x2x2 main-effect contrast: +/-1/4 weights over 8 cells
res = {
  "R_reproduction_III_conj3_alpha05": {"n": n_sup(SD_RETAINS_III, SESOI_RETAINS, ALPHA, PER_TEST_POWER_CONJ3)},
  "I_main_effect": {"sd": sd_main, "alpha_per_test": a_fam / 3, "power": 0.8,
                    "n": n_sup(sd_main, SESOI_GAIN, a_fam / 3, 0.8),
                    "n_if_sd_x1.5": n_sup(sd_main * 1.5, SESOI_GAIN, a_fam / 3, 0.8),
                    "n_equivalence": n_eqv(sd_main, SESOI_GAIN, a_fam / 3)},
  "II_conjunctive_3": {"sd": SD_PAIRED_GAIN_II, "alpha_per_test": a_fam, "power_per_test": PER_TEST_POWER_CONJ3,
                       "n": n_sup(SD_PAIRED_GAIN_II, SESOI_GAIN, a_fam, PER_TEST_POWER_CONJ3),
                       "n_equivalence": n_eqv(SD_PAIRED_GAIN_II, SESOI_GAIN, a_fam)},
  "III_conjunctive_3": {"sd": SD_RETAINS_III, "alpha_per_test": a_fam, "power_per_test": PER_TEST_POWER_CONJ3,
                        "n": n_sup(SD_RETAINS_III, SESOI_RETAINS, a_fam, PER_TEST_POWER_CONJ3),
                        "n_equivalence": n_eqv(SD_RETAINS_III, SESOI_RETAINS, a_fam)},
}
print(json.dumps(res, indent=1))

G = 1648                             # oracle runs per lineage-generation (equal compute)
nI, nII, nIII, nREP = 48, 86, 130, 102  # chosen n (>= computed n; see SAP section 3)
items = [  # (tier, label, runs)
 ("0", "Pre-freeze: variance pilot, 16 reps x 8 cells + A/A twins of 000 and ABC (160 lineages x 12 gen)", 160 * 12 * G),
 ("0", "Pre-freeze: gate null calibration, 400 null generations x {C off, C on}", 2 * 400 * G),
 ("0", "Pre-freeze: 20 kill/resume ledger smoke runs (small)", 20 * 2 * 12 * G),
 ("A", "Part I factorial 8 cells x 48 x 12 gen", 8 * nI * 12 * G),
 ("A", "Part I seed-crossed A/A twins: reps 0-15 x {000, ABC} x 12 gen", 32 * 12 * G),
 ("A", "Part III donor top-up: extra A+B+C lineages to 130 donors", (nIII - nI) * 12 * G),
 ("A", "Part III recipients: learned/naive/scrambled/yoked x 130 x 8 gen", 4 * nIII * 8 * G),
 ("A", "Part III dose arms alpha 0.25, 0.5 x 130 x 8 gen", 2 * nIII * 8 * G),
 ("A", "Part III two-hop: hop2-learned, hop2-naive x 130 x 8 gen", 2 * nIII * 8 * G),
 ("B", "Part II library pool: 86 independent library-learning lineages x 12 gen", nII * 12 * G),
 ("B", "Part II recipients V/U/S/E x 86 x 12 gen", 4 * nII * 12 * G),
 ("B", "Part II-T transfer recipients V/U/S/E x 86 x 8 gen (sealed set A)", 4 * nII * 8 * G),
 ("R", "Reproduction donors: 102 new A+B+C lineages x 12 gen", nREP * 12 * G),
 ("R", "Independent reproduction: Part III core 4 cells + two-hop 2 cells x 102 x 8 gen", 6 * nREP * 8 * G),
 ("opt", "Optional D1 oracle-gate diagnostic: 48 x 12 gen x (1648 + 2400 oracle-suite runs)", nI * 12 * (G + 2400)),
 ("opt", "Optional E24 compute-amortisation arm: 48 x 24 gen", nI * 24 * G),
]
tot = {}
for t, lab, r in items:
    tot[t] = tot.get(t, 0) + r
    print(f"[{t:>3}] {r/1e6:6.2f} M  {lab}")
for t in tot: print(f"tier {t}: {tot[t]/1e6:.2f} M")
core = sum(v for k, v in tot.items() if k != "opt")
print(f"all required tiers (0+A+B+R): {core/1e6:.2f} M search runs; +~10% truth/transfer scoring = {core*1.1/1e6:.1f} M")
