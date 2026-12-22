"""Invalid inputs must be refused before any computation; boundary inputs must run and agree with the independent scorer."""
import sys, ctypes as ct, math; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "src"), str(R / "independent")]
import lib19 as X, indep19 as I
bad = 0; n = 0
def check(name, ok):
    global bad, n; n += 1; bad += not ok; print("ok  " if ok else "FAIL", name)
ok = X.legacy("REPAIR", 16); g = X.genome()
def refused(gs, f=ok, start=0, gi=0, b=2000, tn=10, starts=()):
    try: X.run(gs, [(f, 1, b, tn, start, 0, gi)], starts); return False
    except ValueError: return True
check("valid job accepted", not refused([g]))
for k, v in dict(n=0, B=0, nbest=0, nmed=99, rtype=7, obj=3, cls=9, lo0=float("nan"), noise=float("inf")).items(): check(f"family {k}={v}", refused([g], X.fam("x", **{k: v})))
check("family n=129", refused([g], X.fam("x", n=129))); check("binpack B=257", refused([g], X.fam("x", cls=1, B=257, b0=.4, b1=.6)))
check("dispatch zero processing time", refused([g], X.fam("x", cls=2, lo0=0., lo1=0.)))
def E(f): e = X.to_expr(["add", "m", "p"]); f(e); return e
def st(o, i, v): o[i] = v
for nm, f in {"len 0": lambda e: setattr(e, "len", 0), "len 41": lambda e: setattr(e, "len", 41), "truncated": lambda e: setattr(e, "len", 2), "op 13": lambda e: st(e.op, 0, 13), "op -1": lambda e: st(e.op, 0, -1), "feature 10": lambda e: st(e.val, 1, 10.), "feature 1.5": lambda e: st(e.val, 1, 1.5), "nan const": lambda e: (st(e.op, 1, 0), st(e.val, 1, math.nan))}.items():
    p = X.prog("m"); p.S = E(f); check("start program " + nm, refused([g], start=3, starts=[p])); h = X.genome(); h.rule = E(f); check("rule " + nm, refused([h]))
for k, v in dict(K=math.nan, gate_z=math.inf, screen_n=-1).items(): check(f"gene {k}={v}", refused([X.genome({k: v})]))
check("all op weights zero", refused([X.genome({"op_" + o: 0 for o in X.OPS})])); h = X.genome(); h.nlib = 9; check("nlib 9", refused([h]))
for nm, k in dict(gi=dict(gi=1), gi_neg=dict(gi=-1), start=dict(start=3), budget=dict(b=-1), nanb=dict(b=math.nan), truth0=dict(tn=0)).items(): check("job " + nm, refused([g], **k))
FD = lambda f: {k: getattr(f, k) for k in X.FAMF + X.FAMD + ["id"]}
for nm, f in {"n=1": X.fam("a", n=1, nmed=0), "B=1": X.fam("a", B=1), "n=128": X.fam("a", n=128, B=3), "all best": X.fam("a", n=5, nbest=5, nmed=0), "binpack 1 item": X.fam("a", cls=1, B=1, b0=.4, b1=.6), "binpack 256 items": X.fam("a", cls=1, B=256, lo0=.3, lo1=.5, b0=.4, b1=.6), "dispatch 1 job": X.fam("a", cls=2, n=1, lo0=1., lo1=2., b0=1., b1=2.), "dispatch 128": X.fam("a", cls=2, n=128, lo0=1., lo1=2., b0=1., b1=2.)}.items():
    s = ["ifpos", ["sub", "p", 1.0], ["mul", "m", ["mul", 1e300, 1e300]], ["div", "sd", ["sub", "u", "u"]]]; check("boundary " + nm, all(X.L.score_single(ct.byref(f), 5, j, ct.byref(X.prog(s, ["neg", "p"]))) == I.score(FD(f), 5, j, s, ["neg", "p"]) for j in range(3)))
    G = X.genome({"K": 96, "refine_top": 48, "val_top": 12, "bank": 8, "elites": 32, "screen_n": 2, "full_n": 2, "val_n": 4, "hard_frac": 1, "gate_z": -.5, "p_fresh": .5}); r = X.run([G], [(f, 3, 3000, 5, 0, 2, 0)])[0]; check(f"extreme genome on {nm}: gens {r.gens}, budget kept", 0 < r.gens and r.runs <= 3000)
r = X.run([g], [(ok, 1, 0, 10, 0, 0, 0)])[0]; check("zero budget: no work, no change", r.runs == 0 and r.gens == 0 and r.final_truth == r.start_truth)
print(f"{n} checks, {bad} failed"); sys.exit(bad > 0)
