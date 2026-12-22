"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev3: donor-change measure D(theta) and the threshold tau (no oracle runs).

PRE-COMMITTED RULE (written and committed before any learned process state was measured with D):
  * Measured distribution, per weakness mode m (5 modes, equal weight), at temperature 1 and library off:
        p_theta,m(op, target) = [0.7 * TS(mode_op[m]) + 0.3 * TS(op)](op) * TS(mode_target[m])(target)
    where TS(table) is the Thompson-sampling choice distribution of search12._sample_beta over the
    available keys (6 library-off operators, 2 targets): P(k) = P(Beta(a_k,b_k) is the max), with the
    code's clamp max(0.5, .). This is exactly the top-level proposal decision in search12.propose.
  * D(theta) = mean over m of TV(p_theta,m, p_naive,m), TV = 0.5 * sum |p - q| over the 12 cells.
    theta is the state a recipient actually receives: search12.shrink_meta_for_inheritance(donor meta).
  * tau = the smallest TV d such that a Pearson chi-square goodness-of-fit test (alpha 0.05, df 11) on
    N = 192 top-level decisions (8 recipient generations x 24 proposals) detects a departure of size d
    from the naive distribution with probability 0.80, for the least-detectable shape (the departure
    spread evenly over all 12 cells). Rationale: below tau, a recipient's own proposal decisions over
    its whole lifetime are not reliably distinguishable from a naive recipient's, so a null transplant
    result would be uninformative. Power 0.80 matches the power convention used everywhere else.
  * Part III is TESTABLE iff (i) median D over all donors >= tau AND (ii) the lower 95% Clopper-Pearson
    bound of the fraction of donors with D >= tau is >= 0.50. Otherwise Part III (H6a-c, H7, H8) is
    NOT TESTABLE. Evaluated on donor states only, before any recipient outcome is unsealed.
"""
import math, random, json, sys

def beta_pdf_grid(a, b, xs):
    lg = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    out = []
    for x in xs:
        if x <= 0 or x >= 1: out.append(0.0); continue
        out.append(math.exp(lg + (a - 1) * math.log(x) + (b - 1) * math.log(1 - x)))
    return out

def thompson_probs(params, grid=4000):
    """P(arm k has the max Beta draw), by quadrature on a midpoint grid with cumulative CDFs."""
    h = 1.0 / grid
    xs = [(i + 0.5) * h for i in range(grid)]
    pdfs, cdfs = [], []
    for a, b in params:
        a, b = max(0.5, a), max(0.5, b)
        p = beta_pdf_grid(a, b, xs); s = sum(p) * h; p = [v / s for v in p]
        c, acc = [], 0.0
        for v in p:
            c.append(acc + v * h / 2); acc += v * h
        pdfs.append(p); cdfs.append(c)
    probs = []
    for k in range(len(params)):
        tot = 0.0
        for i in range(grid):
            prod = pdfs[k][i]
            for j in range(len(params)):
                if j != k: prod *= cdfs[j][i]
            tot += prod * h
        probs.append(tot)
    s = sum(probs)
    return [p / s for p in probs]

OPS = ("point", "subtree", "grow", "hoist", "cross", "macro2")
TGT = ("S", "F")
MODES = ("coverage_starvation", "over_exploration", "ident_error", "horizon_gap", "noise_regret")

def decision_dist(meta, m):
    pm = thompson_probs([meta["mode_op"][m][o] for o in OPS])
    pg = thompson_probs([meta["op"][o] for o in OPS])
    pt = thompson_probs([meta["mode_target"][m][t] for t in TGT])
    return [(0.7 * pm[i] + 0.3 * pg[i]) * pt[j] for i in range(len(OPS)) for j in range(len(TGT))]

def D(meta):
    q = [1 / 12] * 12  # naive state: all Beta(1,1) -> uniform
    return sum(0.5 * sum(abs(a - b) for a, b in zip(decision_dist(meta, m), q)) for m in MODES) / len(MODES)

def chi2_crit(df, alpha, sims=200000, seed=1):
    rng = random.Random(seed)
    v = sorted(sum(rng.gauss(0, 1) ** 2 for _ in range(df)) for _ in range(sims))
    return v[int((1 - alpha) * sims)]

def power_spread(d, N=192, k=12, alpha=0.05, sims=20000, seed=7, crit=None):
    rng = random.Random(seed)
    q = 1 / k
    p = [q + (2 * d / k if i < k // 2 else -2 * d / k) for i in range(k)]
    cum = [sum(p[:i + 1]) for i in range(k)]
    hit = 0
    for _ in range(sims):
        cnt = [0] * k
        for _ in range(N):
            u = rng.random(); i = 0
            while u > cum[i] and i < k - 1: i += 1
            cnt[i] += 1
        x2 = sum((c - N * q) ** 2 / (N * q) for c in cnt)
        hit += x2 > crit
    return hit / sims

def calibrate_tau():
    crit = chi2_crit(11, 0.05)
    lo, hi = 0.0, 0.5
    table = {}
    for d in [0.05, 0.075, 0.10, 0.125, 0.15, 0.175, 0.20]:
        table[f"{d:.3f}"] = power_spread(d, crit=crit)
    for _ in range(14):
        mid = (lo + hi) / 2
        if power_spread(mid, crit=crit) >= 0.80: hi = mid
        else: lo = mid
    return {"chi2_crit_df11_a05": round(crit, 3), "power_by_d_spread_shape": table, "tau": round(hi, 3),
            "analytic_check_tau": round(math.sqrt(14.8 / (4 * 192)), 3)}

if __name__ == "__main__":
    out = {"tau_calibration": calibrate_tau()}
    # self-checks of D
    naive = {"op": {o: [1.0, 1.0] for o in OPS}, "mode_op": {m: {o: [1.0, 1.0] for o in OPS} for m in MODES},
             "mode_target": {m: {t: [1.0, 1.0] for t in TGT} for m in MODES}}
    out["D_naive"] = round(D(naive), 6)
    rng = random.Random(3)
    tp = thompson_probs([(7.0, 4.0), (1.0, 3.0), (4.0, 4.0)])
    mc = [0, 0, 0]
    for _ in range(200000):
        v = [rng.betavariate(7, 4), rng.betavariate(1, 3), rng.betavariate(4, 4)]
        mc[v.index(max(v))] += 1
    out["quadrature_vs_montecarlo_max_abs_err"] = round(max(abs(a - b / 200000) for a, b in zip(tp, mc)), 4)
    print(json.dumps(out, indent=1))
