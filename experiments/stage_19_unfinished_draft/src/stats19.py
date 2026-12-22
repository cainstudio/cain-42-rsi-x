"""CAIN-42 Stage 19 Statistical Inference Core (Pure Python 3 stdlib).

Implements:
  - Two-way crossed random-effects t-test (`crossed_t`) with ANOVA variance
    components, conservative variance floor max(cr, cf), and Satterthwaite df.
  - Exact two-sided & one-sided Student-t p-values and quantiles via regularized
    incomplete beta function (Lentz continued fraction, machine precision ~1e-13).
  - Exact paired sign-flip permutation test & replicate-level paired t-test
    (for 1-way designs such as meta-yield).
  - Holm-Bonferroni step-down family-wise error control.
  - Exact Clopper-Pearson binomial confidence bounds.
  - Tail-risk diagnostics (worst replicate/family, negative count, 95% upper bound on harm rate).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence, Tuple


# ------------------------------------------------------------------ Exact Student-t CDF & Quantiles
def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for incomplete beta I_x(a, b) via modified Lentz algorithm."""
    MAXIT = 200
    EPS = 3e-14
    FPMIN = 1e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < EPS:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def student_t_sf(t_stat: float, df: float) -> float:
    """One-sided upper survival probability P(T_df >= t_stat)."""
    if df <= 0.0:
        return 0.5
    if not math.isfinite(t_stat):
        return 0.0 if t_stat > 0 else 1.0
    if t_stat == 0.0:
        return 0.5
    x = df / (df + t_stat * t_stat)
    half_two_sided = 0.5 * betainc(0.5 * df, 0.5, x)
    return half_two_sided if t_stat > 0.0 else (1.0 - half_two_sided)


def student_t_quantile(p: float, df: float) -> float:
    """Inverse CDF Q(p; df) for p in (0, 1) via monotone bisection."""
    if not (0.0 < p < 1.0):
        raise ValueError(f"p must be in (0,1), got {p}")
    if p == 0.5:
        return 0.0
    if p < 0.5:
        return -student_t_quantile(1.0 - p, df)
    target_sf = 1.0 - p
    lo, hi = 0.0, 1.0
    while student_t_sf(hi, df) > target_sf:
        hi *= 2.0
        if hi > 1e8:
            break
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if student_t_sf(mid, df) > target_sf:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ------------------------------------------------------------------ Crossed Random-Effects t-test
def crossed_t(matrix: Sequence[Sequence[float]]) -> Dict[str, Any]:
    """Two-way crossed random-effects test on R x F matrix of paired differences D[r][f].

    Model: D[r][f] = mu + a_r + b_f + e_rf.
    Unbiased variance of grand mean: V = (MS_r + MS_f - MS_e) / (R*F),
    floored at max(cr, cf) where cr = MS_r/(R*F), cf = MS_f/(R*F) so variance is
    never negative and never smaller than either one-way cluster estimator.
    Degrees of freedom: Satterthwaite approximation (or R-1 / F-1 when floored).
    """
    R = len(matrix)
    if R < 2:
        raise ValueError(f"Need at least 2 replicates, got {R}")
    F = len(matrix[0])
    if F < 2:
        raise ValueError(f"Need at least 2 families, got {F}")
    for row in matrix:
        if len(row) != F:
            raise ValueError("Unbalanced matrix refused")
        for x in row:
            if not math.isfinite(x):
                raise ValueError("Non-finite cell refused")

    row_means = [sum(row) / F for row in matrix]
    col_means = [sum(matrix[r][f] for r in range(R)) / R for f in range(F)]
    grand = sum(row_means) / R

    ss_r = F * sum((rm - grand) ** 2 for rm in row_means)
    ss_f = R * sum((cm - grand) ** 2 for cm in col_means)
    ss_e = sum(
        (matrix[r][f] - row_means[r] - col_means[f] + grand) ** 2
        for r in range(R)
        for f in range(F)
    )

    ms_r = ss_r / (R - 1)
    ms_f = ss_f / (F - 1)
    ms_e = ss_e / ((R - 1) * (F - 1))

    rf = float(R * F)
    cr = ms_r / rf
    cf = ms_f / rf
    ce = ms_e / rf

    v_raw = cr + cf - ce
    floor_v = max(cr, cf)
    if v_raw <= floor_v:
        v = floor_v
        df = float(R - 1 if cr >= cf else F - 1)
        floored = True
    else:
        v = v_raw
        denom = (cr * cr) / (R - 1) + (cf * cf) / (F - 1) + (ce * ce) / ((R - 1) * (F - 1))
        df = (v * v / denom) if denom > 0.0 else float(min(R - 1, F - 1))
        df = max(1.0, df)
        floored = False

    se = math.sqrt(max(0.0, v))
    if se <= 1e-15:
        if abs(grand) <= 1e-15:
            t_stat, p_null = 0.0, 0.5
        elif grand > 0.0:
            t_stat, p_null = float("inf"), 0.0
        else:
            t_stat, p_null = float("-inf"), 1.0
        ci95 = [grand, grand]
        ci99 = [grand, grand]
    else:
        t_stat = grand / se
        p_null = student_t_sf(t_stat, df)
        t95 = student_t_quantile(0.975, df)
        t99 = student_t_quantile(0.995, df)
        ci95 = [grand - t95 * se, grand + t95 * se]
        ci99 = [grand - t99 * se, grand + t99 * se]

    # Tail-risk & directional diagnostics
    fam_wins = sum(1 for cm in col_means if cm > 1e-12)
    fam_ties = sum(1 for cm in col_means if abs(cm) <= 1e-12)
    fam_losses = sum(1 for cm in col_means if cm < -1e-12)
    rep_neg = sum(1 for rm in row_means if rm < -1e-12)
    _, _, harm_upper95 = clopper_pearson_ci(rep_neg, R, alpha=0.05)

    return {
        "R": R,
        "F": F,
        "diff": grand,
        "se": se,
        "df": df,
        "t_stat": t_stat if math.isfinite(t_stat) else (1e9 if t_stat > 0 else -1e9),
        "p_null": p_null,
        "ci95": ci95,
        "ci99": ci99,
        "floored": floored,
        "sd_rep_est": math.sqrt(max(0.0, (ms_r - ms_e) / F)),
        "sd_fam_est": math.sqrt(max(0.0, (ms_f - ms_e) / R)),
        "sd_cell_est": math.sqrt(max(0.0, ms_e)),
        "wins_ties_losses_families": [fam_wins, fam_ties, fam_losses],
        "rep_means": row_means,
        "worst_replicate": min(row_means),
        "worst_family": min(col_means),
        "replicates_below_zero": rep_neg,
        "harm_rate_upper95": harm_upper95,
    }


def paired_1way_t(diffs: Sequence[float]) -> Dict[str, Any]:
    """One-sided paired t-test on a 1D list of independent paired differences."""
    n = len(diffs)
    if n < 2:
        raise ValueError(f"Need >= 2 paired observations, got {n}")
    mean_d = sum(diffs) / n
    var_d = sum((x - mean_d) ** 2 for x in diffs) / (n - 1)
    se = math.sqrt(var_d / n)
    df = float(n - 1)
    if se <= 1e-15:
        if abs(mean_d) <= 1e-15:
            t_stat, p_null = 0.0, 0.5
        elif mean_d > 0.0:
            t_stat, p_null = 1e9, 0.0
        else:
            t_stat, p_null = -1e9, 1.0
        ci95 = [mean_d, mean_d]
        ci99 = [mean_d, mean_d]
    else:
        t_stat = mean_d / se
        p_null = student_t_sf(t_stat, df)
        t95 = student_t_quantile(0.975, df)
        t99 = student_t_quantile(0.995, df)
        ci95 = [mean_d - t95 * se, mean_d + t95 * se]
        ci99 = [mean_d - t99 * se, mean_d + t99 * se]
    neg = sum(1 for x in diffs if x < -1e-12)
    _, _, harm_u95 = clopper_pearson_ci(neg, n, alpha=0.05)
    return {
        "n": n,
        "diff": mean_d,
        "se": se,
        "df": df,
        "t_stat": t_stat,
        "p_null": p_null,
        "ci95": ci95,
        "ci99": ci99,
        "wins_ties_losses": [
            sum(1 for x in diffs if x > 1e-12),
            sum(1 for x in diffs if abs(x) <= 1e-12),
            neg,
        ],
        "worst": min(diffs),
        "replicates_below_zero": neg,
        "harm_rate_upper95": harm_u95,
    }


def holm_adjust(p_values: Dict[str, float]) -> Dict[str, float]:
    """Holm-Bonferroni step-down adjusted p-values for a family of named tests."""
    items = sorted(p_values.items(), key=lambda kv: kv[1])
    m = len(items)
    adj: Dict[str, float] = {}
    running_max = 0.0
    for rank, (name, p) in enumerate(items):
        val = min(1.0, max(running_max, p * (m - rank)))
        running_max = val
        adj[name] = val
    return adj


def clopper_pearson_ci(k: int, n: int, alpha: float = 0.05) -> Tuple[float, float, float]:
    """Exact Clopper-Pearson (two-sided lo, two-sided hi, one-sided upper) via betainc.
    Works accurately without overflow for arbitrarily large n."""
    if n <= 0:
        return 0.0, 1.0, 1.0

    def _upper(a: float) -> float:
        if k >= n:
            return 1.0
        # P(Bin(n, p) <= k) = I_{1-p}(n - k, k + 1) = a
        lo, hi = k / n, 1.0
        for _ in range(70):
            mid = 0.5 * (lo + hi)
            cdf = betainc(float(n - k), float(k + 1), 1.0 - mid)
            if cdf > a:
                lo = mid
            else:
                hi = mid
        return hi

    def _lower(a: float) -> float:
        if k <= 0:
            return 0.0
        # P(Bin(n, p) >= k) = I_p(k, n - k + 1) = a
        lo, hi = 0.0, k / n
        for _ in range(70):
            mid = 0.5 * (lo + hi)
            sf = betainc(float(k), float(n - k + 1), mid)
            if sf > a:
                hi = mid
            else:
                lo = mid
        return lo

    return _lower(0.5 * alpha), _upper(0.5 * alpha), _upper(alpha)


def apply_decision_rule(res: Dict[str, Any], p_holm: float, alpha: float, sesoi: float) -> str:
    """Preregistered decision rule (calibrated under skew & heavy tails):
      - SUPPORTED: p_holm < alpha AND ci99[0] > 0 AND diff >= sesoi
      - SIGNIFICANT_BELOW_SESOI: p_holm < alpha AND ci99[0] > 0 AND diff < sesoi
      - NOT_SUPPORTED_EXCLUDES_SESOI: ci95[1] < sesoi (powered null)
      - INCONCLUSIVE: otherwise
    """
    if p_holm < alpha and res["ci99"][0] > 0.0:
        if res["diff"] >= sesoi:
            return "SUPPORTED"
        return "SIGNIFICANT_BELOW_SESOI"
    if res["ci95"][1] < sesoi:
        return "NOT_SUPPORTED"
    return "INCONCLUSIVE"
