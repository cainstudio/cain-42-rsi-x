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
    "holdout_margin": (0.0, 0.05),
}

DEFAULT_POLICY = {
    "id": "policy_g0",
    "discovery_budget": 24,
    "eval_budget": 16,
    "invention_quota": 2,
    "accept_margin": 0.0,
    "selection_ucb_c": 0.5,
    "inner_selection": "dev",  # dev | holdout | two_stage
    "holdout_margin": 0.0,
    "operator_weights": {
        "mutate_param": 1.0, "crossover": 0.5, "strategy_switch": 0.8,
        "novelty": 0.4, "local_refine": 0.6, "compose_hybrid": 0.7,
    },
}

def _cid(rng: random.Random) -> str:
    return "pol_" + hashlib.sha256(str(rng.random()).encode()).hexdigest()[:8]

def clamp(v, lo, hi): return max(lo, min(hi, v))

def propose_policy_mutation(parent: Dict[str,Any], rng: random.Random, n: int = 6) -> List[Dict[str,Any]]:
    out = []
    for _ in range(n):
        p = copy.deepcopy(parent)
        p["id"] = _cid(rng)
        p["parent"] = parent.get("id")
        p["origin"] = "self_modification"
        # mutate 1-2 knobs
        knobs = ["discovery_budget","invention_quota","accept_margin","selection_ucb_c","operator_weights","eval_budget","inner_selection","holdout_margin"]
        for knob in rng.sample(knobs, k=rng.randint(1,2)):
            if knob == "operator_weights":
                op = rng.choice(list(p["operator_weights"].keys()))
                p["operator_weights"][op] = clamp(p["operator_weights"][op] + rng.uniform(-0.5,0.8), 0.05, 3.0)
                # occasionally boost invention by favoring novelty
                if rng.random() < 0.3:
                    p["operator_weights"]["novelty"] = clamp(p["operator_weights"]["novelty"] + rng.uniform(0,0.5), 0.05, 3.0)
            elif knob == "inner_selection":
                p["inner_selection"] = rng.choice(["dev","holdout","two_stage"])
            elif knob in ("discovery_budget","invention_quota","eval_budget"):
                lo,hi = POLICY_BOUNDS[knob]
                step = 2 if knob!="invention_quota" else 1
                p[knob] = int(clamp(p[knob] + rng.choice([-step,step,2*step]), lo, hi))
            else:
                lo,hi = POLICY_BOUNDS[knob]
                p[knob] = round(clamp(p[knob] + rng.uniform(-(hi-lo)*0.2,(hi-lo)*0.2), lo, hi), 4)
        # keep invariant: invention_quota <= discovery_budget
        p["invention_quota"] = min(p["invention_quota"], p["discovery_budget"])
        out.append(p)
    return out

def apply_policy(base: Dict[str,Any], patch: Dict[str,Any]) -> Dict[str,Any]:
    p = copy.deepcopy(base); p.update(patch); return p
