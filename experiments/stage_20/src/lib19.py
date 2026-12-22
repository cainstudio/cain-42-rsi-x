"""ctypes binding for rsi19.c plus the frozen reference genome G0 and the task families."""
import ctypes as ct, hashlib, json, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
BUILD = Path(os.environ.get("STAGE19_BUILD", HERE.parent / "build"))
CFLAGS = os.environ.get("STAGE19_CFLAGS", "-O3 -std=gnu11 -march=native -ffp-contract=off -fno-math-errno -shared -fPIC").split()
MAXNODE, MAXLIB, NG = 40, 8, 57

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def _load():
    so = BUILD / f"rsi19_{hashlib.sha256((HERE/'rsi19.c').read_bytes() + ' '.join(CFLAGS).encode()).hexdigest()[:16]}.so"
    if not so.exists():
        BUILD.mkdir(parents=True, exist_ok=True)
        tmp = str(so) + f".{os.getpid()}"
        subprocess.run(["gcc", *CFLAGS, str(HERE / "rsi19.c"), "-o", tmp, "-lm", "-lpthread"], check=True)
        os.replace(tmp, so)
    return ct.CDLL(str(so))

class Expr(ct.Structure): _fields_ = [("len", ct.c_int32), ("op", ct.c_int32 * MAXNODE), ("pad", ct.c_int32), ("val", ct.c_double * MAXNODE)]
class Prog(ct.Structure): _fields_ = [("S", Expr), ("F", Expr)]
class Genome(ct.Structure): _fields_ = [("g", ct.c_double * NG), ("rule", Expr), ("nlib", ct.c_int32), ("pad", ct.c_int32), ("libw", ct.c_double * MAXLIB), ("lib", Expr * MAXLIB)]
FAMF = ["cls", "n", "B", "nbest", "nmed", "rtype", "obj", "pad"]; FAMD = ["lo0", "lo1", "b0", "b1", "m0", "m1", "noise", "scale"]
class Family(ct.Structure): _fields_ = [(k, ct.c_int32) for k in FAMF] + [(k, ct.c_double) for k in FAMD] + [("id", ct.c_uint64)]
class Job(ct.Structure): _fields_ = [("fam", Family), ("seed", ct.c_uint64), ("budget", ct.c_double), ("truth_n", ct.c_int32), ("start", ct.c_int32), ("diag", ct.c_int32), ("gi", ct.c_int32)]
class Result(ct.Structure): _fields_ = [(k, ct.c_double) for k in ("start_truth", "final_truth", "runs", "ops", "truth_ops")] + [(k, ct.c_int32) for k in ("gens", "retains", "tries", "clones")] + [("f", ct.c_double * 8), ("false_ret", ct.c_double), ("srr", ct.c_double), ("final", Prog)]

L = _load()
_s = (ct.c_int * 6)(); L.sizes(_s)
assert list(_s) == [ct.sizeof(x) for x in (Expr, Prog, Genome, Family, Job, Result)], (list(_s), "struct layout mismatch")
L.truth_score.restype = ct.c_double
L.truth_score.argtypes = [ct.POINTER(Family), ct.c_uint64, ct.c_int, ct.POINTER(Prog), ct.POINTER(ct.c_double)]
L.score_single.restype = ct.c_double
L.score_single.argtypes = [ct.POINTER(Family), ct.c_uint64, ct.c_uint64, ct.POINTER(Prog)]
L.gen_cost.restype = ct.c_double; L.gen_cost.argtypes = [ct.POINTER(Genome)]
L.mutate_genome.argtypes = [ct.POINTER(Genome), ct.c_uint64, ct.c_int, ct.c_double, ct.c_double, ct.POINTER(Expr), ct.c_int, ct.c_double, ct.POINTER(Genome)]
L.random_expr.argtypes = [ct.POINTER(Genome), ct.c_uint64, ct.c_int, ct.POINTER(Expr)]
L.harvest.argtypes = [ct.POINTER(Prog), ct.POINTER(Expr), ct.c_int]
_D = ct.POINTER(ct.c_double)
L.rank_by_rule.argtypes = [ct.POINTER(Expr), _D, _D, _D, ct.c_double, ct.c_double, _D, _D, ct.c_double, ct.c_uint64, ct.c_int, _D]

# ---------------------------------------------------------------- names
OPN = ["c", "f", "sqrt", "log", "neg", "inv", "add", "sub", "mul", "div", "min", "max", "ifpos"]
ARN = [0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3]
FEATS = ["m", "p", "w", "t", "r", "B", "n", "u", "ts", "sd"]
OPS = ["point", "subtree", "grow", "hoist", "cross", "libleaf", "compose", "macro2", "const"]
GENES = ["op_" + o for o in OPS] + ["feat_" + f for f in FEATS] + ["bin_" + o for o in OPN[6:12]] + ["oth_" + o for o in ("sqrt", "log", "neg", "inv", "ifpos")] + \
    ["p_const", "p_lib", "p_other", "p_targetS", "p_inc_parent", "K", "screen_n", "refine_top", "full_n", "val_top", "val_n", "gate_z", "elites", "hard_frac", "bank", "seeds_per_task", "tournament", "pool_w",
     "meta_sigma", "meta_rate", "p_fresh"] + ["grp_" + g for g in ("proposal", "vocab", "alloc", "gate", "rule", "library")]
GROUPS = ["proposal", "vocab", "alloc", "gate", "rule", "library"]
assert len(GENES) == NG
GI = {k: i for i, k in enumerate(GENES)}

def to_expr(tree):
    e = Expr()
    def put(o, v): e.op[e.len] = o; e.val[e.len] = v; e.len += 1
    def rec(t):
        if isinstance(t, (int, float)): put(0, float(t))
        elif isinstance(t, str): put(1, FEATS.index(t))
        else:
            put(OPN.index(t[0]), 0)
            for x in t[1:]: rec(x)
    rec(tree); return e
def from_expr(e):
    pos = 0
    def rec():
        nonlocal pos
        o, v = e.op[pos], e.val[pos]; pos += 1
        if o == 0: return v
        if o == 1: return FEATS[int(v)]
        return [OPN[o]] + [rec() for _ in range(ARN[o])]
    return rec()
def show(t): return t if isinstance(t, str) else repr(t) if isinstance(t, (int, float)) else f"{t[0]}({', '.join(show(x) for x in t[1:])})"
def prog(S, F="m"): p = Prog(); p.S = to_expr(S); p.F = to_expr(F); return p
def prog_json(p): return [from_expr(p.S), from_expr(p.F)]

G0_GENES = {**{"op_" + o: 1.0 for o in ("point", "subtree", "grow", "hoist", "cross", "macro2")}, "op_libleaf": 0.0, "op_compose": 0.0, "op_const": 0.0,
            **{"feat_" + f: 1.0 for f in FEATS}, **{k: 1.0 for k in GENES if k.startswith(("bin_", "oth_"))},
            "p_const": 0.36, "p_lib": 0.0, "p_other": 0.32, "p_targetS": 0.8, "p_inc_parent": 0.0,
            "K": 24, "screen_n": 24, "refine_top": 6, "full_n": 64, "val_top": 2, "val_n": 200, "gate_z": 1.984, "elites": 8, "hard_frac": 0, "bank": 0,
            "seeds_per_task": 2, "tournament": 3, "pool_w": 0, "meta_sigma": 0.5, "meta_rate": 0.3, "p_fresh": 0, **{"grp_" + g: 1.0 for g in GROUPS}}
def genome(genes=None, rule="m", lib=()):
    g = Genome(); d = {**G0_GENES, **(genes or {})}
    assert set(d) == set(GENES), set(d) ^ set(GENES)
    for k, v in d.items(): g.g[GI[k]] = float(v)
    g.rule = to_expr(rule); g.nlib = len(lib)
    for i, (w, t) in enumerate(lib): g.lib[i] = to_expr(t); g.libw[i] = w
    return g
def genome_json(g): return {"genes": {k: g.g[i] for i, k in enumerate(GENES)}, "rule": from_expr(g.rule), "lib": [[g.libw[i], from_expr(g.lib[i])] for i in range(g.nlib)]}
def genome_from(j): return genome(j["genes"], j["rule"], j["lib"])
def clone(g): return Genome.from_buffer_copy(g)

# ---------------------------------------------------------------- families
def fam(name, **k):
    f = Family(); d = dict(cls=0, n=20, B=16, nbest=1, nmed=3, rtype=0, obj=0, pad=0, lo0=0., lo1=.3, b0=.85, b1=1., m0=.45, m1=.7, noise=.3, scale=1.); d.update(k)
    for a, v in d.items(): setattr(f, a, v)
    f.id = int.from_bytes(hashlib.sha256(json.dumps(d, sort_keys=True).encode()).digest()[:8], "big") >> 1
    f.name = name; return f
def legacy(dom, B):
    k = {"REPAIR": dict(n=24, nmed=4, noise=.25), "MATH": dict(n=32, nmed=5, noise=.35), "CAUSAL": dict(n=20, nmed=3, noise=.30),
         "SCHED": dict(n=18, lo0=.1, lo1=.35, nbest=2, b0=.8, b1=1., nmed=4, m0=.5, m1=.65, noise=.45),
         "ROUTE": dict(n=28, lo0=0., lo1=.15, nbest=1, b0=.9, b1=1., nmed=1, m0=.6, m1=.75, noise=.2)}[dom]
    return fam(f"{dom}-B{B}", B=B, **k)

def h64(*a): return int.from_bytes(hashlib.sha256("|".join(map(str, a)).encode()).digest()[:8], "big")

THREADS = int(os.environ.get("STAGE19_THREADS", max(1, min(6, os.cpu_count() or 1))))
def run(genomes, jobs, starts=()):
    """jobs: list of (family, seed, budget, truth_n, start, diag, genome_index)"""
    n = len(jobs); J = (Job * n)(); R = (Result * n)(); G = (Genome * len(genomes))(*genomes); S = (Prog * max(1, len(starts)))(*starts)
    for i, (f, s, b, tn, st, dg, gi) in enumerate(jobs):
        J[i].fam = f; J[i].seed = s; J[i].budget = b; J[i].truth_n = tn; J[i].start = st; J[i].diag = dg; J[i].gi = gi
    rc = L.run_batch(G, len(genomes), J, S, len(starts), R, n, THREADS)
    if rc: raise ValueError(f"engine refused invalid input (code {rc})")
    return R
def truth(f, key, n, p):
    if not (L.ok_family(ct.byref(f)) and L.ok_prog(ct.byref(p))): raise ValueError('invalid family or program')
    return L.truth_score(ct.byref(f), key, n, ct.byref(p), None)
def gen_cost(g): return L.gen_cost(ct.byref(g))
