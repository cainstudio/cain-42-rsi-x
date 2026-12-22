"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: numerical primitives written for the rev4 audit, independently of rev3.

rev3 computed Student t quantiles from a Cornish-Fisher expansion (power15_rev3.py) and from integration
over the chi-square variate (audit15_rev3.py). rev4 uses different methods on purpose:
  * Student t CDF  : regularized incomplete beta I_x(a, b), Lentz continued fraction (betacf).
  * Student t quantile : bisection on that CDF.
  * chi-square CDF : regularized lower incomplete gamma P(a, x), series / continued fraction.
  * noncentral chi-square CDF : Poisson mixture of central chi-square CDFs, summed outward from the mode.
  * Clopper-Pearson bounds : bisection on the binomial CDF (exact sums, no beta-quantile shortcut).
Validation against closed forms (t with 1 and 2 df, chi-square with 2 df, normal limit) and Monte Carlo
is in test_numerics_rev4.py. Pure Python standard library only."""
import math

_EPS = 1e-15
_TINY = 1e-300


def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < _TINY:
        d = _TINY
    d = 1.0 / d
    h = d
    for m in range(1, 10000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < _TINY:
            d = _TINY
        c = 1.0 + aa / c
        if abs(c) < _TINY:
            c = _TINY
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < _TINY:
            d = _TINY
        c = 1.0 + aa / c
        if abs(c) < _TINY:
            c = _TINY
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < _EPS:
            return h
    raise ArithmeticError("betacf did not converge")


def betai(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1.0 - x) / b


def t_cdf(t, df):
    x = df / (df + t * t)
    tail = 0.5 * betai(df / 2.0, 0.5, x)
    return 1.0 - tail if t >= 0 else tail


_TQ = {}


def t_quantile(p, df):
    key = (p, df)
    if key in _TQ:
        return _TQ[key]
    if not 0.0 < p < 1.0:
        raise ValueError(p)
    if p < 0.5:
        v = -t_quantile(1.0 - p, df)
    else:
        lo, hi = 0.0, 1.0
        while t_cdf(hi, df) < p:
            hi *= 2.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if t_cdf(mid, df) < p:
                lo = mid
            else:
                hi = mid
            if hi - lo < 1e-12:
                break
        v = 0.5 * (lo + hi)
    _TQ[key] = v
    return v


def gammap(a, x):
    """Regularized lower incomplete gamma P(a, x)."""
    if x <= 0.0:
        return 0.0
    gln = math.lgamma(a)
    if x < a + 1.0:
        ap, s = a, 1.0 / a
        de = s
        for _ in range(100000):
            ap += 1.0
            de *= x / ap
            s += de
            if abs(de) < abs(s) * _EPS:
                break
        return s * math.exp(-x + a * math.log(x) - gln)
    b = x + 1.0 - a
    c = 1.0 / _TINY
    d = 1.0 / b
    h = d
    for i in range(1, 100000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < _TINY:
            d = _TINY
        c = b + an / c
        if abs(c) < _TINY:
            c = _TINY
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < _EPS:
            break
    return 1.0 - math.exp(-x + a * math.log(x) - gln) * h


def chi2_cdf(x, df):
    return gammap(df / 2.0, x / 2.0)


def chi2_quantile(p, df):
    lo, hi = 0.0, max(1.0, df)
    while chi2_cdf(hi, df) < p:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if chi2_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-12 * max(1.0, hi):
            break
    return 0.5 * (lo + hi)


def ncx2_sf(x, df, lam):
    """P(X > x) for a noncentral chi-square with df degrees of freedom and noncentrality lam."""
    if lam <= 0:
        return 1.0 - chi2_cdf(x, df)
    h = lam / 2.0
    j0 = int(h)
    total = 0.0

    def term(j):
        lw = -h + j * math.log(h) - math.lgamma(j + 1)
        return math.exp(lw) * (1.0 - chi2_cdf(x, df + 2 * j))

    j = j0
    while True:
        t = term(j)
        total += t
        if j > j0 + 10 and t < 1e-16:
            break
        j += 1
    j = j0 - 1
    while j >= 0:
        t = term(j)
        total += t
        if t < 1e-16 and j < j0 - 10:
            break
        j -= 1
    return total


def binom_cdf(k, n, p):
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    s = 0.0
    for i in range(k + 1):
        s += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                      + (i * math.log(p) if i else 0.0) + ((n - i) * math.log1p(-p) if n - i else 0.0))
    return min(1.0, s)


def cp_lower(k, n, conf=0.95):
    """Two-sided Clopper-Pearson lower bound at confidence conf (lower tail (1-conf)/2)."""
    if k == 0:
        return 0.0
    a = (1.0 - conf) / 2.0
    lo, hi = 0.0, k / n
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        # P(X >= k | mid) = 1 - cdf(k-1)
        if 1.0 - binom_cdf(k - 1, n, mid) < a:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def cp_upper_one_sided(k, n, conf=0.95):
    """One-sided Clopper-Pearson upper bound at confidence conf."""
    if k == n:
        return 1.0
    a = 1.0 - conf
    lo, hi = k / n, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if binom_cdf(k, n, mid) > a:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)
