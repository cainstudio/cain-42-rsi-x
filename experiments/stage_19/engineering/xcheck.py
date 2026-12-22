"""C engine vs independent Python: exact float equality of every run score, random programs x every family class."""
import sys, ctypes as ct, random; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "src"), str(R / "independent")]
import lib19 as X, families19 as F, indep19 as I
shard, shards, N = map(int, sys.argv[1:4]); g = X.genome({"p_const": .3}); D = F.dev_families() + [f for s in F.STRATA for f in F.final_families("XCHECK-NOT-THE-BEACON", s, 4)]
n = bad = 0; cls = {}; E = X.Expr()
for i in range(shard, N, shards):
    f = D[i % len(D)]; r = random.Random(i); t = []
    for k in range(2): X.L.random_expr(ct.byref(g), i * 2 + k, r.choice([1, 2, 3, 5, 8, 13, 21][: 7 if k == 0 else 4]), ct.byref(E)); t.append(X.from_expr(E))
    fd = {k: getattr(f, k) for k in X.FAMF + X.FAMD + ["id"]}; p = X.prog(*t)
    for j in range(3):
        a = X.L.score_single(ct.byref(f), 1000 + i, j, ct.byref(p)); b = I.score(fd, 1000 + i, j, *t); n += 1; cls[f.cls, f.rtype, f.obj] = cls.get((f.cls, f.rtype, f.obj), 0) + 1
        if a != b: bad += 1; print("MISMATCH", f.name, t, a, b) if bad < 4 else None
print(f"shard {shard}: {n} runs, {bad} mismatches, coverage {cls}"); sys.exit(bad > 0)
