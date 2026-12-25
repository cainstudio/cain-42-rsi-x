"""Intervals used in all reports of this folder. Student's t is computed exactly, so small samples get honestly wide intervals."""
import math, statistics
from functools import lru_cache


def _tail(t, df):
    """P(T > t) for t > 0: half of the regularised incomplete beta function, by its continued fraction."""
    x, a, b = df / (df + t * t), df / 2, .5
    flip = x > (a + 1) / (a + b + 2)
    if flip:
        x, a, b = 1 - x, b, a
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)) / a
    c, d = 1.0, 1 / (1 - (a + b) * x / (a + 1)); f = d
    for m in range(1, 500):
        for top in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1 / (1 + top * d); c = 1 + top / c; f *= c * d
        if abs(c * d - 1) < 1e-15:
            break
    return (1 - front * f if flip else front * f) / 2


@lru_cache(maxsize=None)
def tpoint(df, level=.95):
    """The t with P(|T| <= t) = level."""
    if df < 1 or not 0 < level < 1:
        raise ValueError("bad_t_request")
    low, high = 0.0, 1.0
    while _tail(high, df) > (1 - level) / 2:
        high *= 2
    for _ in range(200):
        middle = (low + high) / 2; low, high = (middle, high) if _tail(middle, df) > (1 - level) / 2 else (low, middle)
    return high


def interval(xs, level=.95):
    """n, mean, lower, upper, standard deviation, standardised effect. With fewer than 2 values, or no spread at all, there is no interval."""
    xs = list(xs)
    if not xs or not all(math.isfinite(x) for x in xs):
        raise ValueError("no_or_invalid_values")
    m = statistics.fmean(xs); sd = statistics.stdev(xs) if len(xs) > 1 else None
    if not sd:
        return {"n": len(xs), "mean": round(m, 6), "low": None, "high": None, "sd": sd, "d": None}
    h = tpoint(len(xs) - 1, level) * sd / math.sqrt(len(xs))
    return {"n": len(xs), "mean": round(m, 6), "low": round(m - h, 6), "high": round(m + h, 6), "sd": round(sd, 6), "d": round(m / sd, 3)}


def interval_many(xs, comparisons):
    """The same, corrected for several comparisons at once (Bonferroni)."""
    if type(comparisons) is not int or comparisons < 1:
        raise ValueError("bad_number_of_comparisons")
    return interval(xs, 1 - .05 / comparisons)


def show(i):
    return f"{i['mean']:+.4f} " + (f"[{i['low']:+.4f}, {i['high']:+.4f}]" if i["low"] is not None else "[no interval]")
