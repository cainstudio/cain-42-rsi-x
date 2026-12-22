"""stats19 and recalc19 numerics against SciPy (trusted external reference), and the variance estimator against known components.
Tolerance fixed in advance: |abs error| <= 1e-8 for stats19 tails, 1e-6 for the Simpson tails; p-values are reported to 4 decimals."""
import math, random, re, sys; from pathlib import Path
import scipy, scipy.stats as ss
R0 = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R0)); from stats19 import *
src = (R0 / "independent/recalc19.py").read_text(); i = src.index("    def tail("); body = src[i:src.index("    wrong = 0; P = {}")]; ns = {"math": math}; exec("\n".join(l[4:] for l in body.split("\n")), ns); tail = ns["tail"]
e1 = e2 = rel = 0; n = 0
for df in (1, 1.5, 2, 3, 5, 9, 11, 20, 47, 100, 473, 5000):
    for t in (-40, -8, -3, -1, -.1, 0, 1e-6, .1, .5, 1, 1.7, 2, 2.5, 3, 5, 8, 15, 40): x = ss.t.sf(t, df); n += 1; e1 = max(e1, abs(t_sf(t, df) - x)); e2 = max(e2, abs(tail(t, df) - x)); rel = max(rel, abs(t_sf(t, df) / x - 1) if x > 1e-200 else 0)
q = max(abs(t_ppf(p, df) - ss.t.ppf(p, df)) for p in (.025, .5, .9, .95, .975, .995) for df in (1, 2, 5, 9, 47, 500))
print(f"scipy {scipy.__version__}: {n} tail points; stats19 max abs err {e1:.1e}, max rel err {rel:.1e}; recalc19 Simpson max abs err {e2:.1e}; quantile max err {q:.1e}")
r = random.Random(3); bad = (e1 > 1e-8) + (e2 > 1e-6) + (q > 1e-6)
for R, F, sr, sf, se in ((10, 48, .3, .6, 1), (5, 6, 1, 0, .2), (3, 40, 0, 1, 1), (10, 12, 0, 0, 1)):
    true = sr ** 2 / R + sf ** 2 / F + se ** 2 / R / F; v = fl = 0; N = 1500
    for _ in range(N):
        a = [r.gauss(0, sr) for _ in range(R)]; b = [r.gauss(0, sf) for _ in range(F)]; m, x, y, z = ms([[a[i] + b[j] + r.gauss(0, se) for j in range(F)] for i in range(R)]); v += (x + y - z) / R / F / N; fl += (x + y - z <= max(x, y)) / N
    print(f"R={R} F={F} sd=({sr},{sf},{se}): true Var(mean) {true:.5f}, mean unfloored estimate {v:.5f} (ratio {v/true:.3f}); floor used in {fl:.1%} of samples"); bad += abs(v / true - 1) > .1
sys.exit(int(bool(bad)))
