"""Independent re-implementation of Stage 19 scoring: plain Python, one arm at a time, no shortcuts,
no import of (or ctypes call into) the engine. Written from SPEC.md. Programs are nested lists."""
import math
M = (1 << 64) - 1; GOLD = 0x9E3779B97F4A7C15
def mix(z):
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M; z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M
    return z ^ (z >> 31)
def H(*a):
    h = a[0]
    for b in a[1:]: h = mix(((h ^ b) + GOLD) & M)
    return h
def U(h): return (h >> 11) / 9007199254740992.0
class Stream:
    def __init__(s, k): s.k = k
    def u(s): s.k = (s.k + GOLD) & M; return U(mix(s.k))
def lg(x):
    y = 1.0 + x; m, e = math.frexp(y)                       # m in [0.5,1)
    m *= 2; e -= 1
    if m >= float.fromhex("0x1.6a09e667f3bcdp+0"): m /= 2; e += 1
    s = (m - 1.0) / (m + 1.0); z = s * s; p = 1.0 / 15
    for d in (13, 11, 9, 7, 5, 3): p = 1.0 / d + z * p
    p = 1.0 + z * p
    return e * 0.6931471805599453 + 2.0 * s * p
def fin(x): return x if abs(x) <= 1.7976931348623157e308 else 0.0
def ev(t, env):
    if isinstance(t, str): return env[t]
    if isinstance(t, (int, float)): return float(t)
    o = t[0]; a = [ev(x, env) for x in t[1:]]
    if o == "sqrt": return fin(math.sqrt(abs(a[0])))
    if o == "log": return lg(abs(a[0]))
    if o == "neg": return -a[0]
    if o == "inv": return fin(1.0 / a[0]) if abs(a[0]) > 1e-9 else 0.0
    if o == "add": return fin(a[0] + a[1])
    if o == "sub": return fin(a[0] - a[1])
    if o == "mul": return fin(a[0] * a[1])
    if o == "div": return fin(a[0] / a[1]) if abs(a[1]) > 1e-9 else a[0]
    if o == "min": return a[0] if a[0] < a[1] else a[1]
    if o == "max": return a[0] if a[0] > a[1] else a[1]
    if o == "ifpos": return a[1] if a[0] > 0 else a[2]
    raise ValueError(o)
def zd(h): return (float((h & 65535) + (h >> 16 & 65535) + (h >> 32 & 65535) + (h >> 48)) * 2.0 ** -16 - 2.0) * 1.7320508075688772
def first_max(v): return max(range(len(v)), key=lambda i: (v[i], -i))

def bandit(f, key, seed, S, F):
    n, B = f["n"], f["B"]; g = Stream(H(key, 11, f["id"]))
    q = [f["lo0"] + (f["lo1"] - f["lo0"]) * g.u() for _ in range(n)]; perm = list(range(n)); k1, k2 = f["nbest"], f["nbest"] + f["nmed"]
    for i in range(k2): j = i + int(g.u() * (n - i)); perm[i], perm[j] = perm[j], perm[i]
    for i in range(k1): q[perm[i]] = f["b0"] + (f["b1"] - f["b0"]) * g.u()
    for i in range(k1, k2): q[perm[i]] = max(q[perm[i]], f["m0"] + (f["m1"] - f["m0"]) * g.u())
    best = max(q); rk = H(key, 22, seed); N = [0] * n; w = [0.0] * n; cum = 0.0
    def env(i, t):
        m = (w[i] + 1) / (N[i] + 2); z = m + math.sqrt(m * (1 - m) / (N[i] + 3)) * zd(H(rk, 3, t, i))
        return dict(m=m, p=float(N[i]), w=w[i], t=float(t + 1), r=float(B - t), B=float(B), n=float(n), u=U(H(rk, 1, t, i)), ts=min(1.0, max(0.0, z)), sd=math.sqrt(m * (1 - m) / (N[i] + 1)))
    for t in range(B):
        i = first_max([ev(S, env(a, t)) for a in range(n)]); ok = H(rk, 2, i, N[i])
        pr = min(1.0, max(0.0, q[i] + (2 * U(ok) - 1) * f["noise"] * 0.3)); u2 = U(H(ok, 7)); ty = f["rtype"]
        if ty == 0: o = float(u2 < pr)
        elif ty == 1: o = min(1.0, max(0.0, q[i] + (2 * u2 - 1) * f["scale"]))
        elif ty == 2: o = float(u2 < pr * f["scale"])
        else:
            for _ in range(N[i]): pr *= f["scale"]
            o = float(u2 < pr)
        N[i] += 1; w[i] += o; cum += q[i]
    if f["obj"] == 1: return cum / B / best
    c = [i for i in range(n) if N[i]]; v = {i: ev(F, env(i, B)) for i in c}
    return q[max(c, key=lambda i: (v[i], N[i], -i))] / best
def binpack(f, key, seed, S):
    g = Stream(H(key, 11, f["id"], seed)); T = f["B"]; fill = []; cnt = []; tot = 0.0
    for t in range(T):
        x = f["lo0"] + (f["lo1"] - f["lo0"]) * g.u()
        if g.u() < f["scale"]: x = f["b0"] + (f["b1"] - f["b0"]) * g.u()
        x = max(1.0, math.floor(x * 100 + 0.5)); tot += x
        c = [b for b in range(len(fill)) if fill[b] + x <= 100] + [len(fill)]; v = []
        for i, b in enumerate(c):
            new = b == len(fill); fb = 0.0 if new else fill[b]
            v.append(ev(S, dict(m=(100 - fb - x) / 100, p=0.0 if new else float(cnt[b]), w=fb / 100, t=float(t + 1), r=float(T - t), B=float(T), n=float(len(fill)), u=U(H(key, 1, t, i)), ts=x / 100, sd=float(new))))
        b = c[first_max(v)]
        if b == len(fill): fill.append(0.0); cnt.append(0)
        fill[b] += x; cnt[b] += 1
    return math.ceil(tot / 100) / len(fill)
def dispatch(f, key, seed, S):
    g = Stream(H(key, 11, f["id"], seed)); n = f["n"]; pr = []; wt = []
    for _ in range(n): pr.append(f["lo0"] + (f["lo1"] - f["lo0"]) * g.u()); wt.append(f["b0"] + (f["b1"] - f["b0"]) * g.u())
    P = W = 0.0
    for a, b in zip(pr, wt): P += a; W += b
    du = [P * (f["m0"] + (f["m1"] - f["m0"]) * g.u()) for _ in range(n)]; now = tard = 0.0; rem = P; al = list(range(n))
    while al:
        c = len(al); v = [ev(S, dict(m=wt[i], p=pr[i], w=du[i], t=now, r=du[i] - now - pr[i], B=P, n=float(c), u=U(H(key, 1, c, i)), ts=wt[i] / pr[i], sd=rem / c)) for i in al]
        i = al.pop(first_max(v)); now += pr[i]; rem -= pr[i]
        if now > du[i]: tard += wt[i] * (now - du[i])
    return 1.0 - tard / (W * P)
def score(f, key, seed, S, F): return bandit(f, key, seed, S, F) if f["cls"] == 0 else binpack(f, key, seed, S) if f["cls"] == 1 else dispatch(f, key, seed, S)
def truth(f, tkey, n, S, F): return sum(score(f, H(tkey, 102, i), 0, S, F) for i in range(n)) / n
