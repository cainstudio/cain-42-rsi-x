"""CAIN-42 independent audit kit: statistical reference implementations (standard library only).

Written for the audit from textbook definitions; imports nothing from CAIN-42.
  - regularised incomplete beta (Lentz continued fraction, Numerical Recipes 6.4)
  - Student t CDF and quantile (via the incomplete beta; quantile by bisection)
  - Clopper-Pearson exact binomial intervals (via beta quantiles by bisection)
  - paired-difference summary (mean, SD, SE, t, 95% t-CI, wins/ties/losses, Cohen's d)
  - percentile bootstrap with a fixed, documented seed (Python's Mersenne Twister)
  - Ed25519 signature verification (RFC 8032 section 5.1.7, reference arithmetic)
"""
import hashlib, math, random


def _betacf(a, b, x):
    tiny, qab, qap, qam = 1e-300, a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > tiny else tiny); h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d; d = tiny if abs(d) < tiny else d
        c = 1 + aa / c; c = tiny if abs(c) < tiny else c
        d = 1 / d; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d; d = tiny if abs(d) < tiny else d
        c = 1 + aa / c; c = tiny if abs(c) < tiny else c
        d = 1 / d; de = d * c; h *= de
        if abs(de - 1) < 1e-15:
            break
    return h


def betai(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1 - math.exp(lb) * _betacf(b, a, 1 - x) / b


def t_cdf(t, df):
    x = df / (df + t * t)
    p = 0.5 * betai(df / 2, 0.5, x)
    return 1 - p if t > 0 else p


def t_quantile(p, df):
    lo, hi = -1000.0, 1000.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p: lo = mid
        else: hi = mid
    return (lo + hi) / 2


def beta_quantile(p, a, b):
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if betai(a, b, mid) < p: lo = mid
        else: hi = mid
    return (lo + hi) / 2


def clopper_pearson(k, n, conf=0.95):
    a = 1 - conf
    lo = 0.0 if k == 0 else beta_quantile(a / 2, k, n - k + 1)
    hi = 1.0 if k == n else beta_quantile(1 - a / 2, k + 1, n - k)
    return lo, hi


def cp_upper_one_sided(k, n, conf=0.95):
    return 1.0 if k == n else beta_quantile(conf, k + 1, n - k)


def mean(x):
    return sum(x) / len(x)


def sd(x):
    m = mean(x)
    return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


def paired(diffs):
    n = len(diffs); m = mean(diffs); s = sd(diffs); se = s / math.sqrt(n)
    tq = t_quantile(0.975, n - 1)
    return {"n": n, "mean": m, "sd": s, "se": se, "t": m / se if se else float("inf"),
            "p_one_sided": 1 - t_cdf(m / se, n - 1) if se else 0.0,
            "ci95_t": [m - tq * se, m + tq * se], "cohens_d": m / s if s else float("inf"),
            "wins": sum(d > 0 for d in diffs), "ties": sum(d == 0 for d in diffs), "losses": sum(d < 0 for d in diffs)}


def bootstrap_mean_ci(x, reps=10000, seed=20261222, conf=0.95):
    rng = random.Random(seed); n = len(x)
    ms = sorted(sum(x[rng.randrange(n)] for _ in range(n)) / n for _ in range(reps))
    return [ms[int((1 - conf) / 2 * reps)], ms[int((1 + conf) / 2 * reps) - 1]]


def cluster_bootstrap_ratio(clusters, num, den, reps=2000, seed=20261222):
    """Percentile CI of sum(num)/sum(den) resampling whole clusters (lineages)."""
    rng = random.Random(seed); n = len(clusters); out = []
    for _ in range(reps):
        s = [clusters[rng.randrange(n)] for _ in range(n)]
        d = sum(den(c) for c in s)
        if d: out.append(sum(num(c) for c in s) / d)
    out.sort()
    return [out[int(0.025 * len(out))], out[int(0.975 * len(out)) - 1]]


# ---- Ed25519 verification (RFC 8032), independent reference arithmetic ----
_P = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _P - 2, _P) % _P
_I = pow(2, (_P - 1) // 4, _P)


def _xrecover(y, sign):
    x2 = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P: x = x * _I % _P
    if (x * x - x2) % _P: return None
    if x & 1 != sign: x = _P - x
    return x


def _add(A, B):
    x1, y1, z1, t1 = A; x2, y2, z2, t2 = B
    a = (y1 - x1) * (y2 - x2) % _P; b = (y1 + x1) * (y2 + x2) % _P
    c = 2 * t1 * t2 * _D % _P; d = 2 * z1 * z2 % _P
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % _P, g * h % _P, f * g % _P, e * h % _P)


def _mul(s, A):
    Q = (0, 1, 1, 0)
    while s:
        if s & 1: Q = _add(Q, A)
        A = _add(A, A); s >>= 1
    return Q


def _decode(b):
    if len(b) != 32: return None
    y = int.from_bytes(b, "little"); sign = y >> 255; y &= (1 << 255) - 1
    if y >= _P: return None
    x = _xrecover(y, sign)
    return None if x is None else (x, y, 1, x * y % _P)


def _eq(A, B):
    return (A[0] * B[2] - B[0] * A[2]) % _P == 0 and (A[1] * B[2] - B[1] * A[2]) % _P == 0


_G = (_xrecover(4 * pow(5, _P - 2, _P) % _P, 0), 4 * pow(5, _P - 2, _P) % _P, 1, 0)
_G = (_G[0], _G[1], 1, _G[0] * _G[1] % _P)


def ed25519_verify(pub, msg, sig):
    if len(sig) != 64: return False
    A = _decode(pub); R = _decode(sig[:32]); s = int.from_bytes(sig[32:], "little")
    if A is None or R is None or s >= _L: return False
    h = int.from_bytes(hashlib.sha512(sig[:32] + pub + msg).digest(), "little") % _L
    return _eq(_mul(s, _G), _add(R, _mul(h, A)))
