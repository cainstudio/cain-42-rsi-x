"""Hardened sandbox for invented mechanism programs.

Design goals (tight loop):
- no ambient builtins / no __import__ / no open / no reflection
- strict AST allowlist (deny-by-default)
- deterministic, resource-bounded execution (wall-clock timeout on Linux)
- fail closed: invalid or misbehaving programs are rejected, never executed unsafely

This is a defense-in-depth boundary, not a claim of perfect isolation.
"""
from __future__ import annotations

import ast
import math
import signal
from typing import Any, Dict, Tuple

SAFE_BUILTINS: Dict[str, Any] = {
    "range": range,
    "len": len,
    "max": max,
    "min": min,
    "sum": sum,
    "sorted": sorted,
    "list": list,
    "enumerate": enumerate,
    "abs": abs,
    "round": round,
    "int": int,
    "float": float,
    "bool": bool,
    "zip": zip,
    "map": map,
    "filter": filter,
    "any": any,
    "all": all,
    "reversed": reversed,
    "tuple": tuple,
    "dict": dict,
    "set": set,
    "str": str,
    "pow": pow,
    "True": True,
    "False": False,
    "None": None,
}

ALLOWED_NODES = {
    ast.Module,
    ast.FunctionDef,
    ast.arguments,
    ast.arg,
    ast.Assign,
    ast.AugAssign,
    ast.AnnAssign,
    ast.Return,
    ast.For,
    ast.While,
    ast.If,
    ast.Break,
    ast.Continue,
    ast.Pass,
    ast.Expr,
    ast.BinOp,
    ast.UnaryOp,
    ast.BoolOp,
    ast.Compare,
    ast.Call,
    ast.Name,
    ast.Constant,
    ast.List,
    ast.Tuple,
    ast.Dict,
    ast.Set,
    ast.Subscript,
    ast.Slice,
    ast.Load,
    ast.Store,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
    ast.USub,
    ast.UAdd,
    ast.Not,
    ast.And,
    ast.Or,
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
    ast.Is,
    ast.IsNot,
    ast.In,
    ast.NotIn,
    ast.IfExp,
    ast.ListComp,
    ast.comprehension,
    ast.GeneratorExp,
    ast.Attribute,
    ast.keyword,
    ast.Lambda,
}

# Names that must never appear (even as locals) to reduce reflection/sandbox escape surface.
FORBIDDEN_NAMES = {
    "__import__",
    "eval",
    "exec",
    "compile",
    "open",
    "input",
    "breakpoint",
    "help",
    "exit",
    "quit",
    "globals",
    "locals",
    "vars",
    "dir",
    "getattr",
    "setattr",
    "delattr",
    "hasattr",
    "object",
    "type",
    "super",
    "classmethod",
    "staticmethod",
    "property",
    "memoryview",
    "bytearray",
    "bytes",
    "__builtins__",
    "__loader__",
    "__spec__",
}

ALLOWED_ATTRS = {
    # math module
    "sqrt", "log", "exp", "fabs", "floor", "ceil", "isfinite", "inf",
    # rng (random.Random instance passed as argument)
    "random", "randrange", "randint", "choice", "uniform", "shuffle", "sample", "gammavariate",
}

ALLOWED_GLOBAL_NAMES = {"math"} | set(SAFE_BUILTINS.keys())

MAX_AST_NODES = 1200
MAX_SOURCE_CHARS = 20000
MAX_LINES = 400


class SandboxError(ValueError):
    pass


def _ast_check(code: str) -> ast.AST:
    if not isinstance(code, str):
        raise SandboxError("code_not_string")
    if len(code) > MAX_SOURCE_CHARS:
        raise SandboxError("code_too_large")
    if code.count("\n") + 1 > MAX_LINES:
        raise SandboxError("too_many_lines")
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise SandboxError(f"syntax:{e.msg}") from e

    node_count = 0
    fnames = set()
    for node in ast.walk(tree):
        node_count += 1
        if node_count > MAX_AST_NODES:
            raise SandboxError("ast_too_large")
        if type(node) not in ALLOWED_NODES:
            raise SandboxError(f"node_not_allowed:{type(node).__name__}")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            raise SandboxError("import_not_allowed")
        if isinstance(node, (ast.AsyncFunctionDef, ast.Await, ast.AsyncFor, ast.AsyncWith)):
            raise SandboxError("async_not_allowed")
        if isinstance(node, (ast.Try, ast.Raise, ast.With, ast.Global, ast.Nonlocal, ast.ClassDef)):
            raise SandboxError(f"construct_not_allowed:{type(node).__name__}")
        if isinstance(node, ast.Attribute):
            if node.attr.startswith("_") or node.attr not in ALLOWED_ATTRS:
                raise SandboxError(f"attr_not_allowed:{node.attr}")
            # only allow math.<attr> or rng.<attr> form where base is a simple Name
            if not isinstance(node.value, ast.Name) or node.value.id not in {"math", "rng"}:
                raise SandboxError("attribute_base_not_allowed")
            if node.value.id == "math" and node.attr not in {"sqrt", "log", "exp", "fabs", "floor", "ceil", "isfinite", "inf"}:
                raise SandboxError(f"math_attr_not_allowed:{node.attr}")
            if node.value.id == "rng" and node.attr not in {"random", "randrange", "randint", "choice", "uniform", "shuffle", "sample", "gammavariate"}:
                raise SandboxError(f"rng_attr_not_allowed:{node.attr}")
        if isinstance(node, ast.Name):
            if node.id.startswith("__") or node.id in FORBIDDEN_NAMES:
                raise SandboxError(f"name_not_allowed:{node.id}")
        if isinstance(node, ast.Call):
            # disallow calling dangerous names directly; allow calls to names/attributes only
            if isinstance(node.func, ast.Name):
                if node.func.id.startswith("__") or node.func.id in FORBIDDEN_NAMES:
                    raise SandboxError(f"call_name_not_allowed:{node.func.id}")
            elif isinstance(node.func, ast.Attribute):
                pass  # attribute already checked
            else:
                raise SandboxError("call_target_not_allowed")
        if isinstance(node, (ast.FunctionDef,)):
            fnames.add(node.name)
            if node.name.startswith("__") or node.name in FORBIDDEN_NAMES:
                raise SandboxError(f"bad_function_name:{node.name}")
            # no decorators, no annotations tricks (annotations are ignored but keep tight)
            if node.decorator_list:
                raise SandboxError("decorators_not_allowed")
    if "choose_arm" not in fnames:
        raise SandboxError("missing_choose_arm")
    return tree


def validate_program_static(code: str) -> Tuple[bool, str]:
    try:
        _ast_check(code)
    except Exception as e:
        return False, str(e)
    return True, "ok"


def validate_program(code: str) -> Tuple[bool, str]:
    """Local probe for trusted fixtures; not used by candidate discovery."""
    ok, reason = validate_program_static(code)
    if not ok:
        return ok, reason
    # sandbox probe
    try:
        fn = compile_program(code)
    except Exception as e:
        return False, f"compile:{type(e).__name__}:{e}"
    budget = {"n": 0}

    def pull(i):
        budget["n"] += 1
        if budget["n"] > 20:
            raise RuntimeError("BUDGET_EXCEEDED")
        return 1.0 if i == 0 else 0.0

    try:
        r = run_choose_arm(fn, n_arms=3, budget=10, pull=pull, rng_seed=0, timeout_s=1.0)
    except Exception as e:
        return False, f"probe_error:{type(e).__name__}:{e}"
    if not isinstance(r, int) or not (0 <= r < 3):
        return False, "bad_return"
    if budget["n"] < 1:
        return False, "probe_no_pulls"
    return True, "ok"


def compile_program(code: str):
    """Compile and return choose_arm callable in a restricted namespace. No ambient builtins."""
    _ast_check(code)
    safe_globals = {"__builtins__": dict(SAFE_BUILTINS), "math": math}
    loc: Dict[str, Any] = {}
    exec(compile(code, "<invented_mechanism>", "exec"), safe_globals, loc)  # noqa: S102 - hardened sandbox
    fn = loc.get("choose_arm")
    if not callable(fn):
        raise SandboxError("choose_arm_not_callable")
    return fn


class _Timeout(Exception):
    pass


def _alarm_handler(signum, frame):
    raise _Timeout("timeout")


def run_choose_arm(fn, *, n_arms: int, budget: int, pull, rng_seed: int, timeout_s: float = 2.0) -> int:
    """Run choose_arm with wall-clock timeout (POSIX). Fail closed on timeout/error."""
    import random

    rng = random.Random(rng_seed)
    use_alarm = hasattr(signal, "SIGALRM") and timeout_s and timeout_s > 0
    old = None
    if use_alarm:
        old = signal.getsignal(signal.SIGALRM)
        signal.signal(signal.SIGALRM, _alarm_handler)
        # signal.alarm takes integer seconds; use setitimer for sub-second when available
        if hasattr(signal, "setitimer"):
            signal.setitimer(signal.ITIMER_REAL, float(timeout_s))
        else:
            signal.alarm(max(1, int(math.ceil(timeout_s))))
    try:
        return int(fn(n_arms=n_arms, budget=budget, pull=pull, rng=rng))
    finally:
        if use_alarm:
            if hasattr(signal, "setitimer"):
                signal.setitimer(signal.ITIMER_REAL, 0.0)
            else:
                signal.alarm(0)
            signal.signal(signal.SIGALRM, old)
