"""Second-order self-modification: mutate the improver policy itself.

A policy controls discovery (budget, operator weights, invention quota, selection, acceptance).
`propose_policy_mutation` produces a child policy; `meta_evaluate` (in runner) decides acceptance
by comparing mechanism-discovery yield on held-out dev tasks under equal discovery budget.

V2 (evidence-driven): when phase-A evidence is provided (operator rewards, acceptance rate,
domain weakness profile), mutations are biased toward what actually worked, rather than blind
random walks. This makes self-modification depend on measured run evidence.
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

def _evidence_bias(evidence: Dict[str, Any] | None) -> Dict[str, Any]:
    """Derive mutation biases from phase-A evidence. Purely data-driven, no oracle."""
    bias = {"op_bonus": {}, "raise_invention_quota": False, "raise_ucb_c": False, "tighten_accept": False}
    if not evidence:
        return bias
    stats = evidence.get("selector_stats", {}) or {}
    # boost operators that yielded positive mean reward
    for op, st in stats.items():
        n = st.get("n", 0); mr = st.get("mean_reward", 0.0)
        if n > 0 and mr > 0:
            bias["op_bonus"][op] = min(0.8, mr * 20.0)
        elif n > 0 and mr <= 0:
            bias["op_bonus"][op] = -0.1
    acc_rate = evidence.get("accept_rate")
    if acc_rate is not None:
        # low acceptance => explore more (higher ucb_c, more invention, looser margin)
        if acc_rate < 0.10:
            bias["raise_invention_quota"] = True
            bias["raise_ucb_c"] = True
            bias["tighten_accept"] = False
        elif acc_rate > 0.35:
            # high acceptance => exploit/refine more, slightly tighter margin is ok
            bias["tighten_accept"] = True
    # domain weakness: if any domain lags badly, favor novelty/strategy_switch
    by_domain = evidence.get("best_by_domain", {}) or {}
    if by_domain:
        vals = list(by_domain.values())
        if vals and (max(vals) - min(vals)) > 0.10:
            bias["op_bonus"]["strategy_switch"] = bias["op_bonus"].get("strategy_switch", 0.0) + 0.2
            bias["op_bonus"]["novelty"] = bias["op_bonus"].get("novelty", 0.0) + 0.15
    return bias

def propose_policy_mutation(parent: Dict[str,Any], rng: random.Random, n: int = 6,
                            evidence: Dict[str, Any] | None = None) -> List[Dict[str,Any]]:
    out = []
    bias = _evidence_bias(evidence)
    for i in range(n):
        p = copy.deepcopy(parent)
        p["id"] = _cid(rng)
        p["parent"] = parent.get("id")
        p["origin"] = "self_modification_evidence_driven" if evidence else "self_modification"
        # mutate 1-2 knobs
        knobs = ["discovery_budget","invention_quota","accept_margin","selection_ucb_c","operator_weights","eval_budget"]
        for knob in rng.sample(knobs, k=rng.randint(1,2)):
            if knob == "operator_weights":
                # evidence-driven: prefer boosting operators with positive observed reward
                ops = list(p["operator_weights"].keys())
                bonuses = [max(0.01, 1.0 + bias["op_bonus"].get(o, 0.0)) for o in ops]
                op = rng.choices(ops, weights=bonuses, k=1)[0]
                bump = rng.uniform(-0.3, 0.8) + bias["op_bonus"].get(op, 0.0) * 0.3
                p["operator_weights"][op] = clamp(p["operator_weights"][op] + bump, 0.05, 3.0)
                # evidence-driven invention/novelty nudge
                if bias["raise_invention_quota"] and rng.random() < 0.5:
                    p["operator_weights"]["novelty"] = clamp(p["operator_weights"].get("novelty",0.4) + rng.uniform(0.1,0.5), 0.05, 3.0)
                elif rng.random() < 0.3:
                    p["operator_weights"]["novelty"] = clamp(p["operator_weights"].get("novelty",0.4) + rng.uniform(0,0.5), 0.05, 3.0)
            elif knob in ("discovery_budget","invention_quota","eval_budget"):
                lo,hi = POLICY_BOUNDS[knob]
                step = 2 if knob!="invention_quota" else 1
                delta = rng.choice([-step,step,2*step])
                # evidence bias for invention quota
                if knob == "invention_quota" and bias["raise_invention_quota"] and delta < 0:
                    delta = abs(delta)
                p[knob] = int(clamp(p[knob] + delta, lo, hi))
            else:
                lo,hi = POLICY_BOUNDS[knob]
                span = (hi-lo)*0.2
                delta = rng.uniform(-span, span)
                if knob == "selection_ucb_c" and bias["raise_ucb_c"]:
                    delta = abs(delta)
                if knob == "accept_margin" and bias["tighten_accept"]:
                    delta = rng.uniform(-span, span*0.3)
                p[knob] = round(clamp(p[knob] + delta, lo, hi), 4)
        # keep invariant: invention_quota <= discovery_budget
        p["invention_quota"] = min(p["invention_quota"], p["discovery_budget"])
        # ensure at least one evidence-driven candidate in the batch
        if evidence and i == 0:
            # deterministic "best-guess" candidate from evidence
            for op, bonus in bias["op_bonus"].items():
                if op in p["operator_weights"] and bonus > 0:
                    p["operator_weights"][op] = clamp(p["operator_weights"][op] + bonus * 0.4, 0.05, 3.0)
            if bias["raise_invention_quota"]:
                p["invention_quota"] = min(int(clamp(p["invention_quota"] + 2, *POLICY_BOUNDS["invention_quota"])), p["discovery_budget"])
            if bias["raise_ucb_c"]:
                p["selection_ucb_c"] = round(clamp(p["selection_ucb_c"] + 0.3, *POLICY_BOUNDS["selection_ucb_c"]), 4)
            p["origin"] = "self_modification_evidence_driven_bestguess"
        out.append(p)
    return out

def apply_policy(base: Dict[str,Any], patch: Dict[str,Any]) -> Dict[str,Any]:
    p = copy.deepcopy(base); p.update(patch); return p
