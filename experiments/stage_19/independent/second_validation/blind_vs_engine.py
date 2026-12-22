"""Black-box comparison: blind scorer against the campaign engine. usage: blind_vs_engine.py STAGE19_DIR OUT.json N"""
import sys, os, json, hashlib, random, collections; from pathlib import Path
sys.dont_write_bytecode = True; H = Path(__file__).resolve().parent; os.environ["STAGE19_BUILD"] = str(H/"build"); sys.path[:0] = [str(H), sys.argv[1]+"/src"]
import lib19 as X, families19 as F, score_rows as Z, ctypes as ct
r = random.Random(41); FS = [("DEV", f) for f in F.dev_families()]+[(s, f) for s in F.STRATA for f in F.final_families("BLIND-SCORER-TEST-NOT-FINAL", s, 12)]; G = X.genome(); J = []; E = []; T = []
def rnd(): e = X.Expr(); X.L.random_expr(ct.byref(G), r.getrandbits(60), r.randint(1, 24), ct.byref(e)); return X.from_expr(e)
for i in range(int(sys.argv[3])):
    s, f = FS[i % len(FS)]; seed = r.getrandbits(64); S, Fi = Z.START[i//len(FS) % 2] if i < 2*len(FS) else (rnd(), rnd()); n = 200; p = X.prog(S, Fi)
    fd = {k: getattr(f, k) for k in X.FAMF+X.FAMD+["id"]}; J.append(Z.job(fd, seed, S, Fi, n)); T.append((s, f.cls, f.rtype, f.obj, S, Fi)); M = (1 << 64)-1
    z = ((seed ^ 0x7247)+0x9E3779B97F4A7C15) & M; z = ((z ^ z >> 30)*0xBF58476D1CE4E5B9) & M; z = ((z ^ z >> 27)*0x94D049BB133111EB) & M; E.append(X.truth(f, z ^ z >> 31, n, p))
B = Z.score(J, 2); tab = collections.defaultdict(lambda: [0, 0, 0.]); ex = []
for t, a, b in zip(T, E, B):
    k = f"{t[0]} cls{t[1]} r{t[2]} o{t[3]}"; q = tab[k]; q[0] += 1; q[1] += abs(a-b) > 1e-10; q[2] = max(q[2], abs(a-b))
    if abs(a-b) > 1e-10: ex.append([k, a, b, t[4], t[5]])
o = {"cases": len(J), "instances_per_case": 200, "mismatches": len(ex), "bitwise_equal": sum(a == b for a, b in zip(E, B)), "by_type[cases,mismatches,max_diff]": tab, "engine_sha256": X.sha(sys.argv[1]+"/src/rsi19.c"), "spec_sha256": X.sha(sys.argv[1]+"/SPEC.md"), "examples": ex[:25]}
Path(sys.argv[2]).write_text(json.dumps(o, indent=1)); print({k: v for k, v in o.items() if k != "examples"}); [print(x) for x in ex[:12]]
