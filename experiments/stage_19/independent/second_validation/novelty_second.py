"""Second implementation of NOVELTY_SPEC.md. Imports neither novelty_behaviour.py, campaign code nor verdict logic.
Different algorithms: Zhang-Shasha keyroot distance, compiled postfix evaluation, count-based mid-ranks, own decision simulator and seed.
Disclosure: written by the session that also wrote novelty_behaviour.py. A second implementation, not an independent author."""
import bisect, math, random
ARITY = {"sqrt": 1, "log": 1, "neg": 1, "inv": 1, "add": 2, "sub": 2, "mul": 2, "div": 2, "min": 2, "max": 2, "ifpos": 3}
BONUS = ["sqrt", ["div", ["log", "t"], ["add", "p", 1]]]; VAR = ["mul", "m", ["sub", 1, "m"]]; SLOTS = "m p w t r B n u sd ts".split()
TREES = [["add", "m", BONUS], ["sqrt", ["div", VAR, ["add", "p", 1]]], ["add", "m", ["mul", ["sqrt", ["div", VAR, ["add", "p", 3]]], "u"]], 1, *SLOTS]
BEHAVE = {"ucb": TREES[0], "bonus": BONUS, "bonus^2": BONUS[1], "p+1": ["add", "p", 1], **{s: s for s in SLOTS}}
def kids(t): return t[1:] if isinstance(t, list) else []
def lab(t): return t[0] if isinstance(t, list) else t if isinstance(t, str) else "#"
def walk(t):
    yield t
    for c in kids(t): yield from walk(c)
def flat(t):
    """postorder labels, leftmost-leaf indices and keyroots"""
    L, l = [], []
    def go(x):
        first = None
        for c in kids(x): f = go(c); first = f if first is None else first
        L.append(lab(x)); l.append(len(L)-1 if first is None else first); return l[-1]
    go(t); return L, l, sorted({v: i for i, v in enumerate(l)}.values())
def ted(a, b):
    A, la, ka = flat(a); B, lb, kb = flat(b); T = [[0]*len(B) for _ in A]
    for i in ka:
        for j in kb:
            p, q = la[i], lb[j]; D = [[0]*(j-q+2) for _ in range(i-p+2)]
            for x in range(1, i-p+2): D[x][0] = x
            for y in range(1, j-q+2): D[0][y] = y
            for x in range(1, i-p+2):
                for y in range(1, j-q+2):
                    u, v = p+x-1, q+y-1; base = min(D[x-1][y], D[x][y-1])+1
                    if la[u] == p and lb[v] == q: D[x][y] = T[u][v] = min(base, D[x-1][y-1]+(A[u] != B[v]))
                    else: D[x][y] = min(base, D[la[u]-p][lb[v]-q]+T[u][v])
    return T[-1][-1]
def distance(t): return min(ted(t, s) for q in TREES for s in walk(q))
def compile_(t):
    code = []
    def go(x):
        for c in kids(x): go(c)
        code.append(x[0] if isinstance(x, list) else ("slot", x) if isinstance(x, str) else ("const", float(x)))
    go(t)
    def run(v):
        k = []
        for c in code:
            if isinstance(c, tuple): k.append(v[c[1]] if c[0] == "slot" else c[1]); continue
            a = k[-ARITY[c]:]; del k[-ARITY[c]:]
            if c == "sqrt": z = abs(a[0])**.5
            elif c == "log": z = math.log(1+abs(a[0]))
            elif c == "neg": z = 0-a[0]
            elif c == "inv": z = 1/a[0] if abs(a[0]) > 1e-9 else 0.
            elif c == "add": z = a[0]+a[1]
            elif c == "sub": z = a[0]-a[1]
            elif c == "mul": z = a[0]*a[1]
            elif c == "div": z = a[0]/a[1] if abs(a[1]) > 1e-9 else a[0]
            elif c == "min": z = a[0] if a[0] < a[1] else a[1]
            elif c == "max": z = a[0] if a[0] > a[1] else a[1]
            else: z = a[1] if a[0] > 0 else a[2]
            k.append(z if math.isfinite(z) else 0.)
        return k[0]
    return run
def decisions(N, seed, quiet=False):
    g = random.Random(f"novelty-second|{seed}"); out = []
    for _ in range(N):
        n = g.randint(10, 80); B = min(128, max(6, round(n*g.uniform(.2, 4)))); t = g.randint(1, B); qual = [g.uniform(.45, 1) if g.random() >= .8 else g.uniform(0, .3) for _ in range(n)]; P, W = [0]*n, [0]*n
        for _ in range(t-1):
            if g.random() < .4: i = g.randrange(n)
            else: v = [(W[j]+1)/(P[j]+2)+g.uniform(0, .1) for j in range(n)]; i = v.index(max(v))
            P[i] += 1; W[i] += int(g.random() < qual[i])
        arms = []
        for p, w in zip(P, W):
            m = (w+1)/(p+2); s2 = m*(1-m); ts = min(1., max(0., m+math.sqrt(s2/(p+3))*g.gauss(0, 1))); u = g.random()
            arms.append({"m": m, "p": p, "w": w, "t": t, "r": B-t+1, "B": B, "n": n, "u": .5 if quiet else u, "sd": math.sqrt(s2/(p+1)), "ts": m if quiet else ts})
        out.append(arms)
    return out
def centred(x):
    s = sorted(x); r = [(bisect.bisect_left(s, v-1e-12)+bisect.bisect_right(s, v+1e-12)-len(x))/2 for v in x]; n = math.sqrt(sum(a*a for a in r)); return [a/n for a in r] if n > 1e-9 else None
class Judge:
    def __init__(self, N=400, seed=1, quiet=None):
        self.q = Judge(N, seed, True) if quiet is None else None; self.S = decisions(N, seed, bool(quiet)); self.ref = {k: self.ranks(t) for k, t in BEHAVE.items()}
    def ranks(self, t): f = compile_(t); return [centred([f(v) for v in z]) for z in self.S]
    def behaviour(self, t):
        A = self.ranks(t); best = (-1., "")
        for k, R in self.ref.items(): c = abs(sum(1. if a is None and b is None else 0. if a is None or b is None else sum(x*y for x, y in zip(a, b)) for a, b in zip(A, R))/len(A)); best = max(best, (c, k))
        return best
    def classify(self, t): d = distance(t); c, k = self.behaviour(t); q, kq = self.q.behaviour(t); return {"distance": d, "behaviour": round(c, 4), "nearest": k, "quiet_behaviour": round(q, 4), "quiet_nearest": kq, "counts": d >= 3 and c < .95 and q < .95, "borderline": min(abs(c-.95), abs(q-.95)) < .01}
