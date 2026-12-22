"""Behavioural novelty: does a motif RANK arms differently from everything the humans/AI author seeded? Stdlib only, no campaign code.
max |Spearman| between the motif and each seeded expression over simulated decision states. usage: novelty_behaviour.py 'JSON tree' ... | --selftest"""
import json, math, random, sys
UCB = ["sqrt", ["div", ["log", "t"], ["add", "p", 1.0]]]; SL = ["m", "p", "w", "t", "r", "B", "n", "u", "sd", "ts"]
SEED = {**{s: s for s in SL}, "ucb_bonus": UCB, "ucb": ["add", "m", UCB], "log t/(p+1)": UCB[1], "p+1": ["add", "p", 1.0]}
OPS = {"sqrt": lambda a: math.sqrt(abs(a)), "log": lambda a: math.log1p(abs(a)), "neg": lambda a: -a, "inv": lambda a: 0. if abs(a) <= 1e-9 else 1/a, "add": lambda a, b: a+b, "sub": lambda a, b: a-b, "mul": lambda a, b: a*b, "div": lambda a, b: a if abs(b) <= 1e-9 else a/b, "min": min, "max": max, "ifpos": lambda a, b, c: b if a > 0 else c}
def ev(t, v):
    if isinstance(t, str): return v[t]
    if isinstance(t, (int, float)): return float(t)
    r = OPS[t[0]](*[ev(a, v) for a in t[1:]]); return r if math.isfinite(r) else 0.
def states(N=400, seed=7):
    """N decisions; at each, the arms of one bandit state. Rankings are compared WITHIN a decision, because only that changes behaviour"""
    r = random.Random(seed); S = []
    for _ in range(N):
        n = r.randint(10, 80); B = max(6, min(128, round(n*r.uniform(.2, 4)))); t = r.randint(1, B); c = [0]*n; w = [0]*n; q = [r.uniform(0, .3) if r.random() < .8 else r.uniform(.45, 1) for _ in range(n)]; z = []
        for _ in range(t-1): i = r.randrange(n) if r.random() < .4 else max(range(n), key=lambda i: (w[i]+1)/(c[i]+2)+r.random()*.1); c[i] += 1; w[i] += r.random() < q[i]
        for i in range(n): m = (w[i]+1)/(c[i]+2); z.append(dict(m=m, p=c[i], w=w[i], t=t, r=B-t+1, B=B, n=n, u=r.random(), sd=math.sqrt(m*(1-m)/(c[i]+1)), ts=min(1, max(0, m+r.gauss(0, 1)*math.sqrt(m*(1-m)/(c[i]+3))))))
        S.append(z)
    return S
def rk(x):
    o = sorted(range(len(x)), key=lambda i: x[i]); R = [0.]*len(x); i = 0
    while i < len(o):
        j = i
        while j+1 < len(o) and abs(x[o[j+1]]-x[o[i]]) <= 1e-12: j += 1
        for k in range(i, j+1): R[o[k]] = (i+j)/2
        i = j+1
    return R
def sp(a, b):
    n = len(a); m = (n-1)/2; x = sum((p-m)**2 for p in a); y = sum((q-m)**2 for q in b)
    return 1. if x == y == 0 else 0. if x == 0 or y == 0 else sum((p-m)*(q-m) for p, q in zip(a, b))/math.sqrt(x*y)
S = states()
QUIET = [[{**v, "u": .5, "ts": v["m"]} for v in z] for z in S]          # random slots switched off: seeded code plus noise scores 1 here
_C = {}
def seed_ranks(S):          # cached: the seeds' ranks do not depend on the motif
    if id(S) not in _C: _C[id(S)] = {k: [rk([ev(e, v) for v in z]) for z in S] for k, e in SEED.items()}
    return _C[id(S)]
def nearest(t, S=S):
    best = (0., "")
    A = [rk([ev(t, v) for v in z]) for z in S]
    con = [min(a) == max(a) for a in A]
    for k, Q in seed_ranks(S).items():
        both = [f and min(q) == max(q) for f, q in zip(con, Q)]; c = (abs(sum(sp(a, q) for a, q, z in zip(A, Q, both) if not z))+sum(both))/len(S); best = max(best, (c, k))          # NOVELTY_SPEC v3: ties count as agreement for reversed copies too
    return {"max_abs_rank_correlation": round(best[0], 4), "nearest_seed": best[1]}
if __name__ == "__main__":
    T = [["add", ["mul", "m", 1.0], ["sqrt", ["div", ["log", ["add", "t", 0.0]], ["add", "p", 1.0]]]], ["sqrt", ["div", "m", ["add", "p", 1.0]]], ["add", "m", ["sqrt", ["div", ["log", "t"], ["add", ["add", "p", 1.0], ["div", "B", "r"]]]]], ["mul", "m", ["sub", "r", "p"]]] if "--selftest" in sys.argv else [json.loads(x) for x in sys.argv[1:]]
    for t in T: print(json.dumps(t), nearest(t))
