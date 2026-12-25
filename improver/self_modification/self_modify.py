"""Second-order self-modification: mutate the improver policy itself.

A policy controls discovery (budget, operator weights, invention quota, selection, acceptance).
`propose_policy_mutation` produces a child policy; `meta_evaluate` (in runner) decides acceptance
by comparing mechanism-discovery yield on held-out dev tasks under equal discovery budget.

This is deliberately modest and measurable: it changes the improver, not just the solver.
"""
from __future__ import annotations
import copy, hashlib, random
from typing import Dict, Any, List

POLICY_BOUNDS = {
    "discovery_budget": (8, 60),
    "eval_budget": (8, 24),
    "invention_quota": (0, 12),
    "accept_margin": (0.0, 0.05),
    "selection_ucb_c": (0.0, 2.0),
}

DEFAULT_POLICY = {
    "id": "policy_g0",
    "discovery_budget": 24,
    "eval_budget": 16,
    "invention_quota": 2,
    "accept_margin": 0.0,
    "selection_ucb_c": 0.5,
    "operator_weights": {
        "mutate_param": 1.0, "crossover": 0.5, "strategy_switch": 0.8,
        "novelty": 0.4, "local_refine": 0.6, "compose_hybrid": 0.7,
    },
}

def _cid(rng: random.Random) -> str:
    return "pol_" + hashlib.sha256(str(rng.random()).encode()).hexdigest()[:8]

def clamp(v, lo, hi): return max(lo, min(hi, v))

# In a fixed order: a set here made policy mutations depend on the hash seed of the process (Stage 20.14 to 20.30).
ALLOWED_OPERATOR_KEYS = tuple(DEFAULT_POLICY["operator_weights"])


def normalize_policy(policy: Dict[str,Any]) -> Dict[str,Any]:
    """Fail-closed policy normalization: clamp bounds, drop unknown operator keys, ensure types."""
    p = copy.deepcopy(DEFAULT_POLICY)
    p.update(copy.deepcopy(policy or {}))
    p["discovery_budget"] = int(clamp(int(p.get("discovery_budget", 24)), *POLICY_BOUNDS["discovery_budget"]))
    p["eval_budget"] = int(clamp(int(p.get("eval_budget", 16)), *POLICY_BOUNDS["eval_budget"]))
    p["invention_quota"] = int(clamp(int(p.get("invention_quota", 2)), *POLICY_BOUNDS["invention_quota"]))
    p["invention_quota"] = min(p["invention_quota"], p["discovery_budget"])
    p["accept_margin"] = round(clamp(float(p.get("accept_margin", 0.0)), *POLICY_BOUNDS["accept_margin"]), 6)
    p["selection_ucb_c"] = round(clamp(float(p.get("selection_ucb_c", 0.5)), *POLICY_BOUNDS["selection_ucb_c"]), 6)
    ow = p.get("operator_weights") or {}
    clean = {}
    for k in ALLOWED_OPERATOR_KEYS:
        v = ow.get(k, DEFAULT_POLICY["operator_weights"].get(k, 0.5))
        clean[k] = round(clamp(float(v), 0.05, 3.0), 6)
    p["operator_weights"] = clean
    # preserve optional flags but force boolean type when present
    if "inherit_selector_stats" in p:
        p["inherit_selector_stats"] = bool(p["inherit_selector_stats"])
    if "selector_inheritance_decay" in p:
        p["selector_inheritance_decay"] = round(clamp(float(p["selector_inheritance_decay"]), 0.0, 1.0), 6)
    return p


def propose_policy_mutation(parent: Dict[str,Any], rng: random.Random, n: int = 6) -> List[Dict[str,Any]]:
    parent = normalize_policy(parent)
    out = []
    for _ in range(n):
        p = copy.deepcopy(parent)
        p["id"] = _cid(rng)
        p["parent"] = parent.get("id")
        p["origin"] = "self_modification"
        # mutate 1-2 knobs
        knobs = ["discovery_budget","invention_quota","accept_margin","selection_ucb_c","operator_weights","eval_budget"]
        for knob in rng.sample(knobs, k=rng.randint(1,2)):
            if knob == "operator_weights":
                op = rng.choice(list(p["operator_weights"].keys()))
                p["operator_weights"][op] = clamp(p["operator_weights"][op] + rng.uniform(-0.5,0.8), 0.05, 3.0)
                if rng.random() < 0.3:
                    p["operator_weights"]["novelty"] = clamp(p["operator_weights"]["novelty"] + rng.uniform(0,0.5), 0.05, 3.0)
            elif knob in ("discovery_budget","invention_quota","eval_budget"):
                lo,hi = POLICY_BOUNDS[knob]
                step = 2 if knob!="invention_quota" else 1
                p[knob] = int(clamp(p[knob] + rng.choice([-step,step,2*step]), lo, hi))
            else:
                lo,hi = POLICY_BOUNDS[knob]
                p[knob] = round(clamp(p[knob] + rng.uniform(-(hi-lo)*0.2,(hi-lo)*0.2), lo, hi), 4)
        p = normalize_policy(p)
        p["id"] = p.get("id") or _cid(rng)
        p["parent"] = parent.get("id")
        p["origin"] = "self_modification"
        out.append(p)
    return out

def apply_policy(base: Dict[str,Any], patch: Dict[str,Any]) -> Dict[str,Any]:
    p = copy.deepcopy(base); p.update(patch); return p
