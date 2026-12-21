"""Stage 12 core utilities: reuses Stage 11 core11 CRN oracle & DSL interpreter unchanged,
adding multi-horizon suite generation, zero-leakage synthetic behavioral probes, causal intron
ablation verification for inherited primitives, structural AST shape checks, and task-clustered
paired bootstrap statistics."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import random
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

STAGE11_SRC = Path(__file__).resolve().parents[2] / "stage_11" / "src"
if str(STAGE11_SRC) not in sys.path:
    sys.path.insert(0, str(STAGE11_SRC))

import core11 as C  # noqa: E402
import search11 as S11  # noqa: E402

ORIG_DOMAINS = C.ORIG_DOMAINS        # ("REPAIR", "MATH", "CAUSAL")
TRANSFER_DOMAINS = C.TRANSFER_DOMAINS  # ("SCHED", "ROUTE")
ALL_FEATURES = C.FEATURES
ALL_BINARY = C.BINARY
ALL_UNARY = C.UNARY
ALL_TERNARY = C.TERNARY
ALL_OPS = C.OPS


def seed_int(*parts) -> int:
    return C._seed_int(*parts)


def h_json(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def multi_suite(salt: str, split: str, domains, budgets, per_domain: int):
    """Deterministic multi-horizon task suite via legacy make_task."""
    tasks = []
    for b in budgets:
        for d in domains:
            for i in range(per_domain):
                tasks.append(C.make_task(d, f"{salt}|B{b}", split, i, int(b)))
    return tasks


def permute_task_arms(task, perm_seed_key):
    """Valid exchangeability null: permute hidden arm qualities of a task without changing distribution."""
    t = copy.copy(task)
    r = random.Random(seed_int("armperm", task.uid, perm_seed_key))
    idx = list(range(task.n))
    r.shuffle(idx)
    t.qualities = [task.qualities[i] for i in idx]
    return t


# ------------------------------------------------------------------ zero-leakage synthetic probes
def _build_probe_envs() -> List[Tuple[int, Dict[str, List[float]]]]:
    """Fixed synthetic arm-state probes for behavioral deduplication and causal intron checks.
    Uses only fixed synthetic numbers; never reads any task generator or experiment salt."""
    rng = random.Random(2026122101)
    envs = []
    for B, n in [(16, 10), (32, 10), (20, 10), (36, 10)]:
        for t in (1, max(2, B // 3), max(3, (2 * B) // 3), B - 1):
            pulls = [rng.randint(0, max(1, t // 2)) for _ in range(n)]
            pulls[0] = 0  # guarantee at least one untried arm
            wins = [float(rng.randint(0, p)) for p in pulls]
            m = [(wins[i] + 1.0) / (pulls[i] + 2.0) for i in range(n)]
            sd = [math.sqrt(m[i] * (1.0 - m[i]) / (pulls[i] + 1.0)) for i in range(n)]
            u = [rng.random() for _ in range(n)]
            ts = [rng.betavariate(wins[i] + 1.0, pulls[i] - wins[i] + 1.0) for i in range(n)]
            env = {
                "m": m,
                "p": [float(x) for x in pulls],
                "w": wins,
                "t": [float(t)] * n,
                "r": [float(B - t)] * n,
                "B": [float(B)] * n,
                "n": [float(n)] * n,
                "u": u,
                "sd": sd,
                "ts": ts,
            }
            envs.append((n, env))
    return envs


PROBE_ENVS = _build_probe_envs()


def behavior_sig(prog: Dict[str, Any]) -> Tuple[Tuple[int, int], ...]:
    """Observable argmax choices on synthetic probe states (S selection + F final choice)."""
    lib = prog.get("lib_used", {})
    sig = []
    for n, env in PROBE_ENVS:
        sv = C.evalx(prog["S"], env, lib, n)
        fv = C.evalx(prog["F"], env, lib, n)
        s_pick = max(range(n), key=lambda j: sv[j])
        cand = [j for j in range(n) if env["p"][j] > 0] or [0]
        f_pick = max(cand, key=lambda j: (fv[j], env["p"][j]))
        sig.append((s_pick, f_pick))
    return tuple(sig)


def expr_is_arm_varying(expr, lib: Dict[str, Any]) -> bool:
    """True iff expr produces different values across arms on at least one synthetic probe."""
    for n, env in PROBE_ENVS[:6]:
        vals = C.evalx(expr, env, lib, n)
        if max(vals) - min(vals) > 1e-9:
            return True
    return False


def expr_probe_vec(expr, lib: Dict[str, Any]) -> Tuple[int, ...]:
    """Rank-signature of an expression on probes (deduplicates semantically equivalent primitives)."""
    out = []
    for n, env in PROBE_ENVS[:6]:
        vals = C.evalx(expr, env, lib, n)
        out.append(max(range(n), key=lambda j: vals[j]))
        out.append(min(range(n), key=lambda j: vals[j]))
    return tuple(out)


def primitive_is_functional(prog: Dict[str, Any], prim_name: str) -> bool:
    """Causal ablation on synthetic probes: replacing prim_name with constant 0.0 or 1.0 must
    change the program's observable argmax behavior. Prevents counting dead-code introns."""
    lib = prog.get("lib_used", {})
    if prim_name not in lib:
        return False
    base = behavior_sig(prog)
    for const_val in (0.0, 1.0):
        p2 = dict(prog)
        lib2 = dict(lib)
        lib2[prim_name] = ("c", const_val)
        p2["lib_used"] = lib2
        if behavior_sig(p2) != base:
            return True
    return False


def functional_primitives_used(prog: Dict[str, Any]) -> List[str]:
    return sorted(k for k in prog.get("lib_used", {}) if primitive_is_functional(prog, k))


# ------------------------------------------------------------------ AST structural checks
def tree_shape(e) -> Tuple:
    """AST shape ignoring numeric constant values (distinguishes structural edit from tuning)."""
    if e[0] == "c":
        return ("c",)
    if e[0] in ("f", "L"):
        return tuple(e)
    return tuple([e[0]] + [tree_shape(x) for x in e[1:]])


def shape_differs(p_old: Dict[str, Any], p_new: Dict[str, Any]) -> bool:
    return tree_shape(p_old["S"]) != tree_shape(p_new["S"]) or tree_shape(p_old["F"]) != tree_shape(p_new["F"])


def extract_features_and_ops(expr, lib: Dict[str, Any]) -> Tuple[set, set]:
    feats, bops = set(), set()
    stack = [expr]
    seen_l = set()
    while stack:
        x = stack.pop()
        k = x[0]
        if k == "f":
            feats.add(x[1])
        elif k == "L":
            if x[1] in lib and x[1] not in seen_l:
                seen_l.add(x[1])
                stack.append(lib[x[1]])
        elif k != "c":
            if k in ALL_BINARY:
                bops.add(k)
            stack.extend(x[1:])
    return feats, bops


# ------------------------------------------------------------------ task-clustered statistics
def clustered_lower_bound(scores_a: List[float], scores_b: List[float], n_seeds: int,
                          alpha: float, n_boot: int, seed: int) -> Tuple[float, float]:
    """Task-clustered paired bootstrap lower bound of (scores_b - scores_a).
    Averages paired diffs within each task first, then resamples tasks with replacement."""
    assert len(scores_a) == len(scores_b) and len(scores_a) % n_seeds == 0
    n_tasks = len(scores_a) // n_seeds
    per_task = [
        sum(scores_b[i * n_seeds + j] - scores_a[i * n_seeds + j] for j in range(n_seeds)) / n_seeds
        for i in range(n_tasks)
    ]
    r = random.Random(seed)
    boots = sorted(sum(per_task[r.randrange(n_tasks)] for _ in range(n_tasks)) / n_tasks for _ in range(n_boot))
    idx = min(n_boot - 1, max(0, int(alpha * n_boot)))
    return boots[idx], sum(per_task) / n_tasks


def clopper_pearson_ci(k: int, n: int, alpha: float = 0.05) -> Tuple[float, float, float]:
    """Exact Clopper-Pearson (two-sided 95% lo, two-sided 95% hi, one-sided 95% upper)."""
    def upper(a):
        if k >= n:
            return 1.0
        lo, hi = k / n, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2.0
            cdf = sum(math.comb(n, i) * (mid ** i) * ((1.0 - mid) ** (n - i)) for i in range(k + 1))
            if cdf > a:
                lo = mid
            else:
                hi = mid
        return hi

    def lower(a):
        if k <= 0:
            return 0.0
        lo, hi = 0.0, k / n
        for _ in range(60):
            mid = (lo + hi) / 2.0
            sf = sum(math.comb(n, i) * (mid ** i) * ((1.0 - mid) ** (n - i)) for i in range(k, n + 1))
            if sf > a:
                hi = mid
            else:
                lo = mid
        return lo

    return lower(alpha / 2.0), upper(alpha / 2.0), upper(alpha)
