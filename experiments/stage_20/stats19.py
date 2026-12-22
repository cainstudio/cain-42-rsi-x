"""Statistical core for Stage 19 (stdlib only).

Data: D[r][f] = mean paired gain difference for meta-replicate r and task family f. Replicates and families are crossed
random factors:  D = mu + a_r + b_f + e_rf.  Inference is about mu for NEW replicates and NEW families.

crossed_t: Var(mean) = (MS_rep + MS_fam - MS_err)/(R F), floored at max(MS_rep, MS_fam)/(R F) (never smaller than the
one-factor analyses), Satterthwaite df capped by min(R,F)-1 when that factor dominates. p is a true null p-value for H0: mu <= 0
under approximate normality of the two marginal means. Checked by simulation in statistics_audit/."""
import math, random
class Missing(Exception): pass
def betacf(a, b, x):
    c, d = 1.0, 1 - (a + b) * x / (a + 1); d = 1 / (d if abs(d) > 1e-300 else 1e-300); h = d
    for m in range(1, 500):
        for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1 + num * d; d = 1 / (d if abs(d) > 1e-300 else 1e-300); c = 1 + num / c; c = c if abs(c) > 1e-300 else 1e-300; h *= d * c
        if abs(d * c - 1) < 1e-14: break
    return h
def betainc(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    f = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    return f * betacf(a, b, x) / a if x < (a + 1) / (a + b + 2) else 1 - f * betacf(b, a, 1 - x) / b
def t_sf(t, df):
    x, y = df / (df + t * t), t * t / (df + t * t)               # y = 1 - x computed directly: no cancellation near t = 0
    p = 0.5 * betainc(df / 2, 0.5, x) if t * t > 1 else 0.5 * (1 - betainc(0.5, df / 2, y)); return p if t >= 0 else 1 - p
def t_ppf(q, df):
    lo, hi = -1e3, 1e3
    for _ in range(80):
        m = (lo + hi) / 2; lo, hi = (m, hi) if 1 - t_sf(m, df) < q else (lo, m)
    return (lo + hi) / 2
def ms(D):
    R, F = len(D), len(D[0]); rm = [sum(x) / F for x in D]; fm = [sum(D[r][f] for r in range(R)) / R for f in range(F)]; m = sum(rm) / R
    a = F * sum((x - m) ** 2 for x in rm); b = R * sum((x - m) ** 2 for x in fm); e = sum((D[r][f] - rm[r] - fm[f] + m) ** 2 for r in range(R) for f in range(F))
    return m, a / (R - 1), b / (F - 1), e / ((R - 1) * (F - 1))
def se_df(D):
    R, F = len(D), len(D[0]); m, a, b, e = ms(D); v = a + b - e; hi = max(a, b)
    if v <= hi: v, df = hi, (R - 1 if a >= b else F - 1)
    else: df = v * v / (a * a / (R - 1) + b * b / (F - 1) + e * e / ((R - 1) * (F - 1)))
    return m, math.sqrt(v / (R * F)), max(1.0, df)
def crossed_t(D, alpha=0.05):
    if len(D) < 2 or len(D[0]) < 2 or any(len(r) != len(D[0]) or any(x is None or not math.isfinite(x) for x in r) for r in D): raise Missing("incomplete replicate x family matrix")
    m, se, df = se_df(D)
    if se == 0: return {"diff": m, "se": 0.0, "df": df, "ci95": [m, m], "ci99": [m, m], "p_null": 0.5 if m == 0 else float(m < 0)}
    q = t_ppf(1 - alpha / 2, df); z = t_ppf(0.995, df); return {"diff": m, "se": se, "df": df, "ci95": [m - q * se, m + q * se], "ci99": [m - z * se, m + z * se], "p_null": t_sf(m / se, df)}
def resample(D, r):
    R, F = len(D), len(D[0]); ff = [int(r.random() * F) for _ in range(F)]; return [[D[i][j] for j in ff] for i in (int(r.random() * R) for _ in range(R))]
def boot_original(D, seed, B): r = random.Random(seed); c = sorted(sum(map(sum, x)) / len(x) / len(x[0]) for x in (resample(D, r) for _ in range(B))); return (1 + sum(x <= 0 for x in c)) / (B + 1), [c[int(.025 * B)], c[int(.975 * B)]]
def boot_null_t(D, seed, B):
    """null-centred studentised two-way bootstrap: P(t* >= t_obs) with t* computed around the observed mean"""
    r = random.Random(seed); m, se, _ = se_df(D); t = m / se; k = 0
    for _ in range(B): a, s, _ = se_df(resample(D, r)); k += (a - m) / s >= t if s > 0 else 1
    return (1 + k) / (B + 1)
def signflip(D, seed, B):
    """sign-flip tests of the replicate means and of the family means; the larger p is reported (needs symmetry)"""
    r = random.Random(seed); out = []
    for v in ([sum(x) / len(x) for x in D], [sum(c) / len(c) for c in zip(*D)]): o = sum(v); out.append((1 + sum(sum(x if r.random() < .5 else -x for x in v) >= o - 1e-15 for _ in range(B))) / (B + 1))
    return max(out)
def holm(ps):
    o = sorted(range(len(ps)), key=lambda i: ps[i]); out = [0.0] * len(ps); m = 0.0
    for k, i in enumerate(o): m = max(m, min(1.0, ps[i] * (len(ps) - k))); out[i] = m
    return out
def wtl(D): f = [sum(c) / len(c) for c in zip(*D)]; return [sum(x > 1e-12 for x in f), sum(abs(x) <= 1e-12 for x in f), sum(x < -1e-12 for x in f)]
