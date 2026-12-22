"""Could ANY controller beat the G0 controller at the meta level? Surrogate built from pilot ledgers (development data only). numpy, scipy.
1. Effects: nonparametric maximum likelihood over a grid of (true effect, lineage noise SD), from every candidate's screen, refine and val means.
   Selection between stages depends only on observed data, so it is ignorable. Separate mixtures before and after the first adoption.
2. Meta-search simulated with those mixtures: K candidates, screen, refine, val, gate mean - z*se > 0, adopt the best lower bound.
OPTIMISTIC on purpose: effects add up without interaction and never run out, and the controller is right from the first cycle. A real SELF arm can only do worse.
usage: ceiling.py OUT.json LEDGER..."""
import sys, json, math, numpy as np; from scipy import stats as ss
rows = {0: [], 1: []}; seen = set(); gz = {}
for p in sys.argv[2:]:
    n = {}
    for l in open(p):
        try: b = json.loads(l)["body"]
        except Exception: break
        if b["type"] != "metagen": continue
        a = b["alloc"]; st = n.get(b["arm"], 0); G = {g["cand"]: g for g in b["gates"]}
        z = 1.984 if b["arm"] == "FROZEN" or st < 2 else None          # gate_z of the controller is known only while it is still G0's
        for i, c in enumerate(b["candidates"]):
            k = (c["genome"], b["used"], round(c["screen"], 12))
            if k in seen: continue
            seen.add(k); g = G.get(i); s = (g["val"]-g["lb"])/z*math.sqrt(a["val"]) if g and z else None
            rows[int(st > 0)].append((c["screen"], a["scr"], c["refine"], a["full"], g and g["val"], a["val"], s))
        if b["adopted"] is not None: n[b["arm"]] = st+1
TH = np.concatenate([-np.geomspace(.08, .0005, 24), [0], np.geomspace(.0005, .02, 20)]); SG = np.array([.0005, .003, .006, .01, .014, .02, .028]); th, sg = (x.ravel() for x in np.meshgrid(TH, SG)); mix = {}
for k, R in rows.items():
    L = np.zeros((len(R), th.size))
    for i, (y1, n1, y2, n2, y3, n3, s) in enumerate(R):
        for y, m in ((y1, n1), (y2, n2), (y3, n3)):
            if y is not None: L[i] += ss.norm.logpdf(y, th, sg/math.sqrt(m)+1e-5)
        if s: L[i] += ss.chi2.logpdf((n3-1)*s*s/sg**2, n3-1)+np.log((n3-1)*2*s/sg**2)
    L = np.exp(L-L.max(1, keepdims=True)); w = np.full(th.size, 1/th.size)
    for _ in range(3000): q = L*w; w = (q/q.sum(1, keepdims=True)).mean(0)
    mix[k] = w; print(f"{'after' if k else 'before'} first adoption: {len(R)} candidates; P(effect>.0005) {w[th > .0004].sum():.3f}  P(>.002) {w[th > .002].sum():.3f}  P(>.005) {w[th > .005].sum():.3f}  mean of positive ones {np.average(th[th > .0004], weights=w[th > .0004]+1e-15):.4f}")
DEPL, KEEP = float(__import__("os").environ.get("DEPLETION", 0)), float(__import__("os").environ.get("KEEP", 1))          # sensitivity: share of positive effects lost per adoption; share of small positives (<.002) that are real
for k in mix: m = (th > .0004) & (th < .002); lost = mix[k][m].sum()*(1-KEEP); mix[k][m] *= KEEP; mix[k][np.argmin(abs(th)+abs(sg-.01))] += lost
def sim(c, T, N, seed):
    K, n1, ref, n2, vt, n3, z = c; cost = (K+1)*n1+(ref+1)*n2+(vt+1)*n3; cyc = T//cost; g = np.random.default_rng(seed); tot = np.zeros(N); st = np.zeros(N, int); ad = np.zeros(N); r = np.arange(N)[:, None]; cum = {k: np.cumsum(w)/w.sum() for k, w in mix.items()}
    for _ in range(cyc):
        u = g.random((N, K)); ix = np.where(st[:, None] > 0, np.searchsorted(cum[1], u), np.searchsorted(cum[0], u)).clip(0, th.size-1); t, s = th[ix], sg[ix]
        if DEPL: t = np.where((t > 0) & (g.random(t.shape) > (1-DEPL)**st[:, None]), 0, t)
        y = t+s/math.sqrt(n1)*g.standard_normal((N, K)); o = np.argsort(-y, 1)[:, :ref]; t, s = t[r, o], s[r, o]
        y = t+s/math.sqrt(n2)*g.standard_normal(t.shape); o = np.argsort(-y, 1)[:, :vt]; t, s = t[r, o], s[r, o]
        v = t+s/math.sqrt(n3)*g.standard_normal(t.shape); lb = v-z*s*np.sqrt(g.chisquare(n3-1, t.shape)/(n3-1))/math.sqrt(n3); j = lb.argmax(1); q = np.arange(N); win = lb[q, j] > 0; tot += np.where(win, t[q, j], 0); st += win; ad += win
    return tot.mean(), tot.std(), ad.mean(), cyc
G0 = (24, 12, 6, 32, 2, 100, 1.984); g = np.random.default_rng(3); out = {"G0_controller": G0, "sesoi": .0035, "budgets": {}}
for T in (6600, 13200):
    b = sim(G0, T, 6000, 11); C = [(*G0[:6], z) for z in (0., .5, 1., 1.5)]
    while len(C) < 120:
        K = int(g.integers(4, 97)); ref = int(g.integers(1, min(K, 24)+1)); vt = int(g.integers(1, min(ref, 8)+1)); c = (K, int(2*2**g.uniform(0, 5)), ref, int(4*2**g.uniform(0, 5.5)), vt, int(8*2**g.uniform(0, 6)), float(g.uniform(0, 2.5)))
        cost = (K+1)*c[1]+(ref+1)*c[3]+(vt+1)*c[5]
        if 120 <= cost <= T/2: C.append(c)
    top = sorted(((sim(c, T, 500, 100+i)[0], c) for i, c in enumerate(C)), reverse=True)[:8]; fin = sorted(((sim(c, T, 6000, 999), c) for _, c in top), key=lambda x: -x[0][0])
    same = [(sim((*G0[:6], z), T, 6000, 999), z) for z in (0., 1.)]
    print(f"T={T}: G0 controller gain {b[0]:.4f} (lineage SD {b[1]:.4f}, {b[2]:.1f} adopted in {b[3]} cycles)"); print("   G0 with only the gate changed:", {z: f"{x[0]-b[0]:+.4f}" for x, z in same})
    for x, c in fin[:3]: print(f"   controller {c}: advantage {x[0]-b[0]:+.4f} ({x[2]:.1f} adopted in {x[3]} cycles)")
    out["budgets"][T] = {"G0": b, "gate_only": {z: x[0]-b[0] for x, z in same}, "best": [{"controller": c, "advantage": x[0]-b[0], "adopted": x[2], "cycles": x[3]} for x, c in fin]}
json.dump(out, open(sys.argv[1], "w"), indent=1, default=float)
