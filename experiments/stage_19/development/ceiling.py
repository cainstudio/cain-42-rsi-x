"""Surrogate meta-search: how much could ANY fixed controller gain over G0's controller? Edit effects drawn from the pilot-2 estimates
REJECTED ANALYSIS: it predicts 7.5 adoptions per 8 cycles, the real ledgers show 2 to 3, so its advantages are far too large. Kept for the record. Inputs: (mean, SD per group), paired lineage noise SD 0.0081; effects add up (optimistic, no diminishing returns); the library step (+0.0055) can be taken once."""
import json, math, random, sys
SD = .0081; G = {"alloc": (-.0011, .0029), "gate": (-.0003, .0014), "vocab": (-.0003, .0019), "proposal": (-.0009, .0027), "rule": (-.0123, .0164)}
def run(r, T, K, scr, ref, full, vt, val, z, scale=1.0, evolve=None):
    used = tot = 0.0; lib = 0; n = ad = 0
    while True:
        cost = (K + 1) * scr + (ref + 1) * full + (vt + 1) * val
        if used + cost > T: return tot, n, ad
        used += cost; n += 1; C = []
        for _ in range(K):
            g = r.choice(list(G) + ["library"])
            if g == "library": e = (.0055 if r.random() < .25 else r.gauss(-.002, .003)) if not lib else r.gauss(-.0015, .002)
            else: m, s = G[g]; e = r.gauss(m, s * scale)
            C.append((e, g))
        a = sorted(((e + r.gauss(0, SD / math.sqrt(scr)), e, g) for e, g in C), reverse=True)[:ref]
        b = sorted(((e + r.gauss(0, SD / math.sqrt(full)), e, g) for _, e, g in a), reverse=True)[:vt]
        c = [(e + r.gauss(0, SD / math.sqrt(val)), e, g) for _, e, g in b]; o, e, g = max(c)
        if o - z * SD / math.sqrt(val) > 0: tot += e; ad += 1; lib |= g == "library"
if __name__ == "__main__":
    N = 1500; out = []
    CT = {"G0": (24, 12, 6, 32, 2, 100, 1.984), "z=1": (24, 12, 6, 32, 2, 100, 1.0), "z=0": (24, 12, 6, 32, 2, 100, 0.0), "K48 small val, z=1": (48, 8, 8, 32, 2, 60, 1.0), "half size, z=1": (24, 6, 6, 16, 2, 50, 1.0), "third size, z=.5": (16, 6, 4, 16, 2, 40, .5)}
    for T in (6600, 13200, 26400):
        base = None
        for nm, c in CT.items():
            r = random.Random(f"ceil{T}{nm}"); X = [run(r, T, *c) for _ in range(N)]; m = sum(x[0] for x in X) / N; s = math.sqrt(sum((x[0] - m) ** 2 for x in X) / N); base = m if base is None else base
            out.append({"T": T, "controller": nm, "mean_total": m, "sd_between_runs": s, "advantage_over_G0": m - base, "cycles": sum(x[1] for x in X) / N, "adoptions": sum(x[2] for x in X) / N}); print(f"T {T:6d} {nm:20s} total {m:.4f} sd {s:.4f} advantage {m-base:+.4f} cycles {out[-1]['cycles']:.1f} adopted {out[-1]['adoptions']:.1f}")
    json.dump(out, open(sys.argv[1], "w"), indent=1)
