"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: gate-calibration planning and validation of the calibration analysis (blocker X6). No oracle runs.

rev3 accepts factor C when the one-sided 95% Clopper-Pearson upper bound on the per-generation null-retain
rate, computed over >= 400 null generations, is <= 0.05. That bound treats the 400 generations as independent.
In the protocol (STAGE15_GATE_CALIBRATION_PROTOCOL.md) null generations are nested in lineages, so outcomes
within a lineage may be correlated. This script:
  1. simulates clustered null-retain data (beta-binomial: L lineages x m generations, mean rate p,
     intra-lineage correlation rho) and measures, for the naive CP rule and for a design-effect-adjusted CP rule
     (effective n = N / (1 + (m - 1) rho_hat), rho_hat by the ANOVA estimator, floored at 0):
       - P(accept | p = 0.05)  -> must be <= 0.05 for the rule to be valid (false acceptance of a bad gate)
       - P(accept | p = 0.02 or 0.03) -> the chance a good gate passes
  2. sizes the false-reject arm (planted-improvement candidates) for a given CI half-width.
Run: python3 -I -B gate_calibration15_rev4.py"""
import json, math, os, random, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numerics_rev4 as M

rng = random.Random(606)
_cp_cache = {}


def cp_up(k, n):
    key = (k, n)
    if key not in _cp_cache:
        _cp_cache[key] = M.cp_upper_one_sided(k, n, 0.95)
    return _cp_cache[key]


def simulate(L, m, p, rho):
    """Beta-binomial clusters: lineage rate ~ Beta with mean p and ICC rho; m generations per lineage."""
    if rho <= 0:
        return [sum(rng.random() < p for _ in range(m)) for _ in range(L)]
    s = (1 - rho) / rho
    a, b = p * s, (1 - p) * s
    out = []
    for _ in range(L):
        q = rng.betavariate(a, b)
        out.append(sum(rng.random() < q for _ in range(m)))
    return out


def rho_hat(counts, m):
    L = len(counts); N = L * m; k = sum(counts)
    if k == 0 or k == N or m == 1:
        return 0.0
    pbar = k / N
    msb = sum((c - m * pbar) ** 2 / m for c in counts) / (L - 1)
    msw = sum(c - c * c / m for c in counts) / (L * (m - 1))
    r = (msb - msw) / (msb + (m - 1) * msw)
    return max(0.0, r)


def accept_naive(counts, m):
    return cp_up(sum(counts), len(counts) * m) <= 0.05


def accept_deff(counts, m):
    N = len(counts) * m; k = sum(counts)
    deff = 1 + (m - 1) * rho_hat(counts, m)
    n_eff = max(1, int(round(N / deff)))
    k_eff = int(round(k / N * n_eff))
    return cp_up(k_eff, n_eff) <= 0.05


SIMS = 3000
designs = [(40, 10), (80, 5), (100, 8), (400, 1)]
res = {}
for L, m in designs:
    for rho in (0.0, 0.05, 0.15):
        row = {}
        for p in (0.02, 0.03, 0.05):
            na = de = 0
            for _ in range(SIMS):
                c = simulate(L, m, p, rho)
                na += accept_naive(c, m); de += accept_deff(c, m)
            row[f"p={p}"] = {"P_accept_naive_CP": round(na / SIMS, 3), "P_accept_deff_CP": round(de / SIMS, 3)}
        res[f"L{L}_m{m}_N{L * m}|rho={rho}"] = row
# validity summary: worst P(accept | p=0.05) per rule across designs with rho > 0
worst = {"naive": max(v["p=0.05"]["P_accept_naive_CP"] for k, v in res.items() if not k.endswith("rho=0.0")),
         "deff": max(v["p=0.05"]["P_accept_deff_CP"] for k, v in res.items() if not k.endswith("rho=0.0"))}
# false-reject arm sizing: Wilson-free exact CP two-sided 95% half-width at an expected false-reject rate
def halfwidth(k, n):
    lo = M.cp_lower(k, n); hi = 1 - M.cp_lower(n - k, n)
    return (hi - lo) / 2
fr = {}
for q in (0.2, 0.5):
    for n in (100, 200, 400):
        fr[f"q={q}|n={n}"] = round(halfwidth(int(q * n), n), 4)
out = {"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED", "sims_per_cell": SIMS,
       "acceptance_rule_operating_characteristics": res,
       "worst_P_accept_at_p0.05_with_clustering": worst,
       "false_reject_arm_cp_halfwidth_95": fr,
       "finding": ("With independent generations (rho = 0) both rules are valid. With intra-lineage correlation, "
                   "the naive Clopper-Pearson rule accepts a gate whose true null-retain rate is 0.05 with probability "
                   "up to %.3f (should be <= 0.05). The design-effect-adjusted rule reduces this but does not remove it "
                   "(up to %.3f), because the intra-lineage correlation has to be estimated. Only one null generation "
                   "per independent lineage (m = 1) is valid in every simulated case. Proposed (for the operator's "
                   "decision): at least 400 null generations from at least 400 independent lineage contexts; if lineages "
                   "must be reused, m <= 5 with the design-effect-adjusted bound, and the residual excess disclosed." % (worst["naive"], worst["deff"]))}
print(json.dumps(out, indent=1, ensure_ascii=False))
