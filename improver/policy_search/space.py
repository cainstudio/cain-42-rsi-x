from __future__ import annotations
import copy, random
from typing import Dict, Any, List

# Frozen policy space (Campaign 4 prereg). Same bounds as self_modification.POLICY_BOUNDS
# but made explicit and versioned.
SPACE = {
    "version": "c4.policy_space.v1",
    "bounds": {
        "invention_quota": (0, 12),
        "accept_margin": (0.0, 0.05),
        "selection_ucb_c": (0.0, 2.0),
        "operator_weights": (0.05, 3.0),
    },
    "fixed_equal_budget": {
        # forced equal for fairness; not searched
        "discovery_budget": 24,
        "eval_budget": 16,
    },
    "operator_keys": ["mutate_param","crossover","strategy_switch","novelty","local_refine","compose_hybrid"],
}

def clamp(v, lo, hi): return max(lo, min(hi, v))

def random_policy(rng: random.Random, base: Dict[str,Any], policy_id: str) -> Dict[str,Any]:
    """Sample a policy uniformly within the frozen space (independent random search candidate)."""
    p = copy.deepcopy(base)
    p["id"] = policy_id
    p["parent"] = base.get("id")
    p["origin"] = "random_search_c4"
    b = SPACE["bounds"]
    p["invention_quota"] = int(rng.randint(b["invention_quota"][0], b["invention_quota"][1]))
    p["accept_margin"] = round(rng.uniform(*b["accept_margin"]), 4)
    p["selection_ucb_c"] = round(rng.uniform(*b["selection_ucb_c"]), 4)
    for k in SPACE["operator_keys"]:
        p.setdefault("operator_weights", {})[k] = round(rng.uniform(*b["operator_weights"]), 4)
    # enforce fixed budgets
    p["discovery_budget"] = SPACE["fixed_equal_budget"]["discovery_budget"]
    p["eval_budget"] = SPACE["fixed_equal_budget"]["eval_budget"]
    p["invention_quota"] = min(p["invention_quota"], p["discovery_budget"])
    return p

def mutate_guided(rng: random.Random, base: Dict[str,Any], policy_id: str, knob_credits: Dict[str,float] | None = None) -> Dict[str,Any]:
    """Hypothesis-driven mutation: bias knob choice by observed credit (mean delta when knob changed)."""
    p = copy.deepcopy(base)
    p["id"] = policy_id
    p["parent"] = base.get("id")
    p["origin"] = "guided_c4"
    b = SPACE["bounds"]
    knobs = ["invention_quota","accept_margin","selection_ucb_c"] + [f"op:{k}" for k in SPACE["operator_keys"]]
    if knob_credits:
        # softmax-ish weighting over credits (shifted to positive)
        vals = [knob_credits.get(k, 0.0) for k in knobs]
        m = min(vals)
        weights = [max(0.05, v - m + 0.1) for v in vals]
        total = sum(weights)
        probs = [w/total for w in weights]
        # sample 1-2 knobs by weighted choice without replacement
        chosen=[]
        pool=list(range(len(knobs)))
        for _ in range(rng.randint(1,2)):
            if not pool: break
            pp=[probs[i] for i in pool]; s=sum(pp); pp=[x/s for x in pp]
            r=rng.random(); cum=0; pick=pool[-1]
            for idx,pi in zip(pool,pp):
                cum+=pi
                if r<=cum: pick=idx; break
            chosen.append(knobs[pick]); pool.remove(pick)
    else:
        chosen = rng.sample(knobs, k=rng.randint(1,2))

    for knob in chosen:
        if knob == "invention_quota":
            lo,hi=b["invention_quota"]; step=rng.choice([-2,-1,1,2])
            p["invention_quota"]=int(clamp(p["invention_quota"]+step, lo, hi))
        elif knob == "accept_margin":
            lo,hi=b["accept_margin"]
            p["accept_margin"]=round(clamp(p["accept_margin"]+rng.uniform(-0.01,0.01), lo, hi),4)
        elif knob == "selection_ucb_c":
            lo,hi=b["selection_ucb_c"]
            p["selection_ucb_c"]=round(clamp(p["selection_ucb_c"]+rng.uniform(-0.4,0.4), lo, hi),4)
        elif knob.startswith("op:"):
            op=knob.split(":",1)[1]
            lo,hi=b["operator_weights"]
            p.setdefault("operator_weights",{})[op]=round(clamp(p["operator_weights"].get(op,0.5)+rng.uniform(-0.6,0.6), lo, hi),4)
    p["discovery_budget"]=SPACE["fixed_equal_budget"]["discovery_budget"]
    p["eval_budget"]=SPACE["fixed_equal_budget"]["eval_budget"]
    p["invention_quota"]=min(p["invention_quota"], p["discovery_budget"])
    p["mutated_knobs"]=chosen
    return p

def policy_fingerprint(p: Dict[str,Any]) -> tuple:
    """Diversity key: rounded knob values."""
    ow=p.get("operator_weights",{})
    return (
        int(p.get("invention_quota",0)),
        round(float(p.get("accept_margin",0)),3),
        round(float(p.get("selection_ucb_c",0)),2),
        tuple(round(float(ow.get(k,0)),1) for k in SPACE["operator_keys"])
    )
