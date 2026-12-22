"""Fixed scoring corpus (the 7,200 cases of xcheck.py) run on one engine build; writes one hex score per line with feature tags."""
import sys, ctypes as ct, random, hashlib, json; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src"))
import lib19 as X, families19 as F
so, out = sys.argv[1:3]; V = ct.CDLL(so); V.score_single.restype = ct.c_double; V.score_single.argtypes = X.L.score_single.argtypes; h = hashlib.sha256()
g = X.genome({"p_const": .3}); D = F.dev_families() + [f for s in F.STRATA for f in F.final_families("XCHECK-NOT-THE-BEACON", s, 4)]; E = X.Expr()
with open(out, "w") as fo:
    for i in range(2400):
        r = random.Random(i); t = []; fm = D[i % len(D)]
        for k in range(2): X.L.random_expr(ct.byref(g), i * 2 + k, r.choice([1, 2, 3, 5, 8, 13, 21][: 7 if k == 0 else 4]), ct.byref(E)); t.append(X.from_expr(E))
        p = X.prog(*t); s = json.dumps(t); tag = ("T" if '"ts"' in s and fm.cls == 0 else "") + ("L" if '"log"' in s else "") + ("W" if fm.rtype == 3 else "")
        for j in range(3): x = V.score_single(ct.byref(fm), 1000 + i, j, ct.byref(p)).hex(); h.update(x.encode()); fo.write(f"{x} {tag or '-'}\n")
print("hash", h.hexdigest()[:16])
