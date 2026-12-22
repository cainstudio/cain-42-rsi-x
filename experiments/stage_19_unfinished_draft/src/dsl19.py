"""CAIN-42 Stage 19 Sandboxed Expression DSL, Fast Evaluator, Probes & Intron Ablation.

Zero exec/eval. All programs are canonical JSON-serializable expression trees
evaluated over candidate feature vectors of length K.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Callable, Dict, List, Set, Tuple

from .rng19 import Stream64, hkey

FEATURES = ("m", "p", "w", "t", "r", "B", "n", "u", "ts", "sd")
FEAT_IDX = {name: idx for idx, name in enumerate(FEATURES)}
UNARY = ("sqrt", "log", "neg", "inv", "tanh")
BINARY = ("add", "sub", "mul", "div", "min", "max")
TERNARY = ("ifpos",)
OPS = UNARY + BINARY + TERNARY
ARITY = {**{o: 1 for o in UNARY}, **{o: 2 for o in BINARY}, **{o: 3 for o in TERNARY}}

MAX_NODES = 32
MAX_DEPTH = 7
CONST_POOL = (-2.0, -1.0, -0.5, -0.25, 0.1, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0)


def validate_expr(expr, macros: Dict[str, Any] | None = None, _stack: Set[str] | None = None) -> Tuple[int, int]:
    """Validate AST safety, acyclicity, node count, and depth. Returns (nodes, depth)."""
    if not isinstance(expr, (tuple, list)) or len(expr) < 2:
        raise ValueError(f"Malformed expr: {expr!r}")
    k = expr[0]
    if k == "c":
        val = float(expr[1])
        if not math.isfinite(val):
            raise ValueError(f"Non-finite constant: {val}")
        return 1, 1
    if k == "f":
        if expr[1] not in FEAT_IDX:
            raise ValueError(f"Unknown feature: {expr[1]}")
        return 1, 1
    if k == "M":
        name = expr[1]
        if macros is None or name not in macros:
            raise ValueError(f"Unknown macro: {name}")
        stk = set() if _stack is None else _stack
        if name in stk:
            raise ValueError(f"Cyclic macro: {name}")
        stk.add(name)
        n_sub, d_sub = validate_expr(macros[name], macros, stk)
        stk.remove(name)
        return n_sub, d_sub
    if k not in ARITY:
        raise ValueError(f"Unknown operator: {k}")
    if len(expr) != 1 + ARITY[k]:
        raise ValueError(f"Wrong arity for {k}: {len(expr) - 1}")
    total_n = 1
    max_d = 1
    for child in expr[1:]:
        cn, cd = validate_expr(child, macros, _stack)
        total_n += cn
        if cd + 1 > max_d:
            max_d = cd + 1
    return total_n, max_d


def is_valid_expr(expr, macros: Dict[str, Any] | None = None) -> bool:
    try:
        n, d = validate_expr(expr, macros)
        return n <= MAX_NODES and d <= MAX_DEPTH
    except Exception:
        return False


def expand_macros(expr, macros: Dict[str, Any]) -> Tuple:
    """Fully inline macro references for canonical size/complexity analysis."""
    k = expr[0]
    if k == "c":
        return ("c", round(float(expr[1]), 6))
    if k == "f":
        return ("f", expr[1])
    if k == "M":
        return expand_macros(macros[expr[1]], macros)
    return tuple([k] + [expand_macros(x, macros) for x in expr[1:]])


def expr_size(expr) -> int:
    if expr[0] in ("c", "f", "M"):
        return 1
    return 1 + sum(expr_size(x) for x in expr[1:])


def expr_depth(expr) -> int:
    if expr[0] in ("c", "f", "M"):
        return 1
    return 1 + max(expr_depth(x) for x in expr[1:])


def canon_expr(expr):
    if expr[0] == "c":
        v = round(float(expr[1]), 6)
        if v == -0.0:
            v = 0.0
        return ["c", v]
    if expr[0] in ("f", "M"):
        return [expr[0], str(expr[1])]
    return [expr[0]] + [canon_expr(x) for x in expr[1:]]


def from_json_expr(j) -> Tuple:
    if j[0] == "c":
        return ("c", float(j[1]))
    if j[0] in ("f", "M"):
        return (j[0], str(j[1]))
    return tuple([j[0]] + [from_json_expr(x) for x in j[1:]])


def expr_to_str(expr) -> str:
    k = expr[0]
    if k == "c":
        return repr(round(float(expr[1]), 4))
    if k in ("f", "M"):
        return str(expr[1])
    return f"{k}(" + ", ".join(expr_to_str(x) for x in expr[1:]) + ")"


def used_macros(expr) -> Set[str]:
    out: Set[str] = set()
    stack = [expr]
    while stack:
        e = stack.pop()
        if e[0] == "M":
            out.add(e[1])
        elif e[0] not in ("c", "f"):
            stack.extend(e[1:])
    return out


def tree_shape(expr) -> Tuple:
    if expr[0] == "c":
        return ("c",)
    if expr[0] in ("f", "M"):
        return (expr[0], expr[1])
    return tuple([expr[0]] + [tree_shape(x) for x in expr[1:]])


def make_program(S, F=("f", "m"), macros: Dict[str, Any] | None = None, origin: str = "seed") -> Dict[str, Any]:
    raw_macros = macros or {}
    needed = used_macros(S) | used_macros(F)
    # Transitive closure of needed macros
    closure: Dict[str, Any] = {}
    queue = list(needed)
    while queue:
        mname = queue.pop()
        if mname in closure or mname not in raw_macros:
            continue
        mexpr = from_json_expr(canon_expr(raw_macros[mname]))
        closure[mname] = mexpr
        for sub in used_macros(mexpr):
            if sub not in closure:
                queue.append(sub)
    prog = {
        "S": from_json_expr(canon_expr(S)),
        "F": from_json_expr(canon_expr(F)),
        "macros": {k: closure[k] for k in sorted(closure)},
        "origin": origin,
    }
    prog["id"] = program_id(prog)
    return prog


def prog_to_json(prog: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": prog["id"],
        "S": canon_expr(prog["S"]),
        "F": canon_expr(prog["F"]),
        "macros": {k: canon_expr(v) for k, v in sorted(prog.get("macros", {}).items())},
        "origin": prog.get("origin", ""),
    }


def prog_from_json(j: Dict[str, Any]) -> Dict[str, Any]:
    macros = {k: from_json_expr(v) for k, v in j.get("macros", {}).items()}
    return make_program(from_json_expr(j["S"]), from_json_expr(j["F"]), macros, j.get("origin", ""))


def program_id(prog: Dict[str, Any]) -> str:
    payload = {
        "S": canon_expr(prog["S"]),
        "F": canon_expr(prog["F"]),
        "macros": {k: canon_expr(v) for k, v in sorted(prog.get("macros", {}).items())},
    }
    return "p19_" + hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()[:14]


def _clamp_finite(x: float) -> float:
    return x if math.isfinite(x) else 0.0


def compile_expr(expr, macros: Dict[str, Any]) -> Callable[[Tuple[List[float], ...], int], List[float]]:
    """Compile a validated AST into a fast pure-Python closure (zero eval/exec)."""
    k = expr[0]
    if k == "c":
        val = float(expr[1])
        return lambda cols, n, v=val: [v] * n
    if k == "f":
        idx = FEAT_IDX[expr[1]]
        return lambda cols, n, i=idx: cols[i]
    if k == "M":
        return compile_expr(macros[expr[1]], macros)

    if k == "sqrt":
        fa = compile_expr(expr[1], macros)
        _sqrt = math.sqrt
        return lambda cols, n, a=fa: [_sqrt(abs(x)) for x in a(cols, n)]
    if k == "log":
        fa = compile_expr(expr[1], macros)
        _log1p = math.log1p
        return lambda cols, n, a=fa: [_log1p(abs(x)) for x in a(cols, n)]
    if k == "neg":
        fa = compile_expr(expr[1], macros)
        return lambda cols, n, a=fa: [-x for x in a(cols, n)]
    if k == "inv":
        fa = compile_expr(expr[1], macros)
        return lambda cols, n, a=fa: [(1.0 / x if abs(x) > 1e-9 else 0.0) for x in a(cols, n)]
    if k == "tanh":
        fa = compile_expr(expr[1], macros)
        _tanh = math.tanh
        return lambda cols, n, a=fa: [_tanh(x) if -50.0 < x < 50.0 else (1.0 if x > 0.0 else -1.0) for x in a(cols, n)]

    if k == "add":
        fa, fb = compile_expr(expr[1], macros), compile_expr(expr[2], macros)
        _isf = math.isfinite
        def _add(cols, n, a=fa, b=fb):
            va, vb = a(cols, n), b(cols, n)
            return [(x + y if _isf(x + y) else 0.0) for x, y in zip(va, vb)]
        return _add
    if k == "sub":
        fa, fb = compile_expr(expr[1], macros), compile_expr(expr[2], macros)
        _isf = math.isfinite
        def _sub(cols, n, a=fa, b=fb):
            va, vb = a(cols, n), b(cols, n)
            return [(x - y if _isf(x - y) else 0.0) for x, y in zip(va, vb)]
        return _sub
    if k == "mul":
        fa, fb = compile_expr(expr[1], macros), compile_expr(expr[2], macros)
        _isf = math.isfinite
        def _mul(cols, n, a=fa, b=fb):
            va, vb = a(cols, n), b(cols, n)
            out = []
            for x, y in zip(va, vb):
                z = x * y
                out.append(z if _isf(z) else 0.0)
            return out
        return _mul
    if k == "div":
        fa, fb = compile_expr(expr[1], macros), compile_expr(expr[2], macros)
        _isf = math.isfinite
        def _div(cols, n, a=fa, b=fb):
            va, vb = a(cols, n), b(cols, n)
            out = []
            for x, y in zip(va, vb):
                z = x / y if abs(y) > 1e-9 else x
                out.append(z if _isf(z) else 0.0)
            return out
        return _div
    if k == "min":
        fa, fb = compile_expr(expr[1], macros), compile_expr(expr[2], macros)
        return lambda cols, n, a=fa, b=fb: [(x if x < y else y) for x, y in zip(a(cols, n), b(cols, n))]
    if k == "max":
        fa, fb = compile_expr(expr[1], macros), compile_expr(expr[2], macros)
        return lambda cols, n, a=fa, b=fb: [(x if x > y else y) for x, y in zip(a(cols, n), b(cols, n))]
    if k == "ifpos":
        fa = compile_expr(expr[1], macros)
        fb = compile_expr(expr[2], macros)
        fc = compile_expr(expr[3], macros)
        return lambda cols, n, a=fa, b=fb, c=fc: [
            (y if x > 0.0 else z) for x, y, z in zip(a(cols, n), b(cols, n), c(cols, n))
        ]
    raise ValueError(f"Unsupported op: {k}")


def eval_expr(expr, cols: Tuple[List[float], ...], n: int, macros: Dict[str, Any]) -> List[float]:
    return compile_expr(expr, macros)(cols, n)


# ------------------------------------------------------------------ Zero-leakage synthetic probes
def _build_synthetic_probes() -> List[Tuple[int, Tuple[List[float], ...]]]:
    """24 fixed synthetic candidate-state matrices spanning diverse ranges and signs.
    Depends ONLY on fixed constants — never touches any task generator or experiment salt."""
    st = Stream64(hkey("S19-SYNTHETIC-PROBES-V1"))
    probes = []
    for idx in range(24):
        k = 8 if idx < 16 else 2  # include 2-choice and multi-choice probes
        B_val = float(16 + (idx % 4) * 12)
        t_val = (1.0 + (idx % 5) * 0.2) / 2.0
        r_val = max(0.0, 1.0 - t_val)
        m = [st.uniform_range(-0.5, 1.5) if idx % 3 == 0 else st.uniform_range(0.05, 0.95) for _ in range(k)]
        p = [float(st.randrange(8)) if idx % 2 == 0 else st.uniform_range(0.05, 1.0) for _ in range(k)]
        if k > 2:
            p[0] = 0.0
        w = [st.uniform_range(0.0, 1.0) for _ in range(k)]
        t_col = [t_val] * k
        r_col = [st.uniform_range(-0.4, 0.8) if idx % 4 == 1 else r_val for _ in range(k)]
        B_col = [B_val] * k
        n_col = [float(k)] * k
        u_col = [st.uniform() for _ in range(k)]
        ts_col = [st.uniform_range(0.05, 2.5) for _ in range(k)]
        sd_col = [1.0 if (j == k - 1 and idx % 3 == 1) else st.uniform_range(0.0, 0.5) for j in range(k)]
        cols = (m, p, w, t_col, r_col, B_col, n_col, u_col, ts_col, sd_col)
        probes.append((k, cols))
    return probes


SYNTHETIC_PROBES = _build_synthetic_probes()


def behavior_signature(prog: Dict[str, Any]) -> Tuple[Tuple[int, int], ...]:
    """Observable argmax choices on the 24 zero-leakage synthetic probes."""
    macros = prog.get("macros", {})
    fn_s = compile_expr(prog["S"], macros)
    fn_f = compile_expr(prog["F"], macros)
    sig = []
    for k, cols in SYNTHETIC_PROBES:
        sv = fn_s(cols, k)
        fv = fn_f(cols, k)
        s_pick = 0
        s_best = sv[0]
        for j in range(1, k):
            if sv[j] > s_best:
                s_best = sv[j]
                s_pick = j
        f_pick = 0
        f_best = fv[0]
        for j in range(1, k):
            if fv[j] > f_best:
                f_best = fv[j]
                f_pick = j
        sig.append((s_pick, f_pick))
    return tuple(sig)


def behavior_niche(prog: Dict[str, Any]) -> Tuple[int, int, int]:
    """Coarse behavioral/structural niche key for diversity archive (MAP-Elites style)."""
    sig = behavior_signature(prog)
    # Partition by behavioral hash bucket (8), expanded AST complexity bucket (4), macro usage (2)
    h = hashlib.sha256(repr(sig).encode("utf-8")).digest()
    b_bucket = h[0] % 8
    exp_sz = expr_size(expand_macros(prog["S"], prog.get("macros", {})))
    sz_bucket = 0 if exp_sz <= 3 else (1 if exp_sz <= 7 else (2 if exp_sz <= 14 else 3))
    uses_m = 1 if prog.get("macros") else 0
    return (b_bucket, sz_bucket, uses_m)


def expr_is_varying(expr, macros: Dict[str, Any]) -> bool:
    """True iff expr produces distinct values across candidates on at least 2 synthetic probes."""
    fn = compile_expr(expr, macros)
    varying_count = 0
    for k, cols in SYNTHETIC_PROBES[:12]:
        vals = fn(cols, k)
        if max(vals) - min(vals) > 1e-7:
            varying_count += 1
            if varying_count >= 2:
                return True
    return False


def expr_probe_rank_sig(expr, macros: Dict[str, Any]) -> Tuple[int, ...]:
    """Rank-order signature on probes to deduplicate semantically equivalent macros."""
    fn = compile_expr(expr, macros)
    out = []
    for k, cols in SYNTHETIC_PROBES[:10]:
        vals = fn(cols, k)
        out.append(max(range(k), key=lambda j: vals[j]))
        out.append(min(range(k), key=lambda j: vals[j]))
    return tuple(out)


def macro_is_functional_on_probes(prog: Dict[str, Any], macro_name: str) -> bool:
    """Causal ablation on synthetic probes: replacing macro_name with 0.0, 1.0, or -1.0
    must change observable argmax behavior. Eliminates dead-code introns."""
    macros = prog.get("macros", {})
    if macro_name not in macros:
        return False
    base = behavior_signature(prog)
    for const_val in (0.0, 1.0, -1.0):
        m2 = dict(macros)
        m2[macro_name] = ("c", const_val)
        p2 = {"S": prog["S"], "F": prog["F"], "macros": m2}
        if behavior_signature(p2) != base:
            return True
    return False


def functional_macros_in_program(prog: Dict[str, Any]) -> List[str]:
    return sorted(k for k in prog.get("macros", {}) if macro_is_functional_on_probes(prog, k))


# Standard start program S0 used across all domains and arms
START_PROGRAM = make_program(("f", "m"), ("f", "m"), origin="start_S0")
