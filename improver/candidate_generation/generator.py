"""Candidate generation: produce mechanism variants from an incumbent.

Operators (each a real, distinct search move):
- mutate_param: perturb numeric params
- crossover: blend two mechanisms
- strategy_switch: change search strategy family
- novelty: random far-from-incumbent sample
- local_refine: small greedy tweak around incumbent
"""
from __future__ import annotations
import copy, random, hashlib
from typing import Dict, Any, List

STRATEGIES = ["epsilon_greedy", "ucb", "thompson", "successive_halving"]
OPERATORS = ["mutate_param", "crossover", "strategy_switch", "novelty", "local_refine", "compose_hybrid"]

def _cid(prefix: str, rng: random.Random) -> str:
    return f"{prefix}_{hashlib.sha256(str(rng.random()).encode()).hexdigest()[:8]}"

def _clamp(x, lo, hi): return max(lo, min(hi, x))

def mutate_param(inc: Dict[str,Any], rng: random.Random) -> Dict[str,Any]:
    m = copy.deepcopy(inc)
    m["id"] = _cid("mut", rng); m["origin"] = "mutate_param"; m["parent"] = inc.get("id")
    key = rng.choice(["epsilon","ucb_c","prior","warmup"])
    if key == "epsilon": m["epsilon"] = _clamp(m.get("epsilon",0.2) + rng.uniform(-0.15,0.15), 0.01, 0.9)
    elif key == "ucb_c": m["ucb_c"] = _clamp(m.get("ucb_c",1.0) + rng.uniform(-0.6,0.6), 0.05, 4.0)
    elif key == "prior": m["prior"] = _clamp(m.get("prior",0.5) + rng.uniform(-0.3,0.3), 0.0, 1.0)
    else: m["warmup"] = int(_clamp(m.get("warmup",1) + rng.choice([-1,0,1,2]), 1, 5))
    m["kind"] = "param"
    return m

def crossover(inc: Dict[str,Any], other: Dict[str,Any], rng: random.Random) -> Dict[str,Any]:
    m = copy.deepcopy(inc)
    m["id"] = _cid("xover", rng); m["origin"] = "crossover"; m["parent"] = inc.get("id")
    for k in ["epsilon","ucb_c","prior","warmup","strategy"]:
        if rng.random() < 0.5 and k in other: m[k] = other[k]
    m["kind"] = "param"
    return m

def strategy_switch(inc: Dict[str,Any], rng: random.Random) -> Dict[str,Any]:
    m = copy.deepcopy(inc)
    m["id"] = _cid("switch", rng); m["origin"] = "strategy_switch"; m["parent"] = inc.get("id")
    choices = [s for s in STRATEGIES if s != inc.get("strategy")]
    m["strategy"] = rng.choice(choices) if choices else rng.choice(STRATEGIES)
    # sensible defaults for new strategy
    if m["strategy"] == "epsilon_greedy": m.setdefault("epsilon", 0.2)
    if m["strategy"] == "ucb": m["ucb_c"] = m.get("ucb_c", 1.0) or 1.0
    if m["strategy"] == "thompson": m["prior"] = 0.5
    m["kind"] = "param"
    return m

def novelty(rng: random.Random) -> Dict[str,Any]:
    return {"id": _cid("nov", rng), "origin": "novelty", "kind": "param",
            "strategy": rng.choice(STRATEGIES),
            "epsilon": round(rng.uniform(0.01,0.8),3),
            "ucb_c": round(rng.uniform(0.1,3.0),3),
            "prior": round(rng.uniform(0.0,1.0),3),
            "warmup": rng.randint(1,4)}

def local_refine(inc: Dict[str,Any], rng: random.Random) -> Dict[str,Any]:
    m = copy.deepcopy(inc)
    m["id"] = _cid("ref", rng); m["origin"] = "local_refine"; m["parent"] = inc.get("id")
    # small nudge to all numeric params
    m["epsilon"] = _clamp(m.get("epsilon",0.2) + rng.uniform(-0.05,0.05), 0.01, 0.9)
    m["ucb_c"] = _clamp(m.get("ucb_c",1.0) + rng.uniform(-0.15,0.15), 0.05, 4.0)
    m["kind"] = "param"
    return m

def compose_hybrid(inc: Dict[str,Any], other: Dict[str,Any], rng: random.Random) -> Dict[str,Any]:
    """Compose two mechanisms into a hybrid param mechanism (structural composition)."""
    m = copy.deepcopy(inc)
    m["id"] = _cid("hyb", rng); m["origin"] = "compose_hybrid"; m["parents"] = [inc.get("id"), other.get("id")]
    m["kind"] = "param"
    # hybrid strategy: pick a base and import exploration knob from other
    m["strategy"] = rng.choice([inc.get("strategy","ucb"), other.get("strategy","epsilon_greedy")])
    m["epsilon"] = _clamp((inc.get("epsilon",0.2)+other.get("epsilon",0.2))/2 + rng.uniform(-0.05,0.05), 0.01, 0.9)
    m["ucb_c"] = _clamp((inc.get("ucb_c",1.0)+other.get("ucb_c",1.0))/2 + rng.uniform(-0.1,0.1), 0.05, 4.0)
    m["prior"] = _clamp((inc.get("prior",0.5)+other.get("prior",0.5))/2, 0.0, 1.0)
    m["warmup"] = int(_clamp(round((inc.get("warmup",1)+other.get("warmup",1))/2) + rng.choice([0,1]), 1, 5))
    m["hybrid"] = True
    return m

def generate_candidates(incumbent: Dict[str,Any], rng: random.Random, n: int, policy: Dict[str,Any], adaptive=None) -> List[Dict[str,Any]]:
    if not isinstance(incumbent, dict):
        incumbent = {"id":"baseline","kind":"param","strategy":"epsilon_greedy","epsilon":0.3,"ucb_c":1.0,"prior":0.5,"warmup":1}
    weights = dict((policy or {}).get("operator_weights", {op:1.0 for op in OPERATORS}))
    # allow only known operators (tighten loop)
    weights = {k: float(v) for k, v in weights.items() if k in OPERATORS}
    if not weights:
        weights = {op: 1.0 for op in OPERATORS}
    ops = list(weights.keys())
    # include a small archive for crossover
    archive = [copy.deepcopy(incumbent)]
    out = []
    for _ in range(max(0, int(n))):
        # adaptive selection: blend static weights with observed operator rewards (UCB-style)
        ws = []
        for o in ops:
            base = max(0.01, float(weights.get(o,1.0)))
            if adaptive is not None:
                st = adaptive.stats().get(o)
                if st and st["n"] > 0:
                    # bonus for positive mean reward, scaled
                    bonus = max(0.0, st["mean_reward"]) * 5.0
                    base = base + bonus
            ws.append(base)
        op = rng.choices(ops, weights=ws, k=1)[0]
        if op == "mutate_param": cand = mutate_param(incumbent, rng)
        elif op == "crossover": cand = crossover(incumbent, rng.choice(archive), rng)
        elif op == "strategy_switch": cand = strategy_switch(incumbent, rng)
        elif op == "novelty": cand = novelty(rng)
        elif op == "compose_hybrid": cand = compose_hybrid(incumbent, rng.choice(archive), rng)
        else: cand = local_refine(incumbent, rng)
        out.append(cand)
        if len(archive) < 8: archive.append(cand)
        else: archive[rng.randrange(1,len(archive))] = cand
    return out
