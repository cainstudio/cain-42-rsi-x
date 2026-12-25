"""The improver's own search policy as explicit, bounded, immutable data: this is what learning at the second level changes.

A policy is a point in a unit box; `settings` turns it into the numbers that the search uses. It says how to search. It has
no solver weight, no feature name, no task and no permission, and the compute limit is not part of it.
"""
from __future__ import annotations
import hashlib, json, math
from typing import Dict, List

SCHEMA = "rsix.search_policy.v2"
OPERATORS = ("one", "few", "many", "blend", "mirror", "repeat", "fresh", "average", "drop")
SHAPE = {"step": (.15, 4.0, "log"), "decay": (.25, 1.5, "log"), "batch": (3, 40, "logint"), "first_look": (2, 14, "logint"),
         "finalists": (1, 5, "logint"), "second_look": (2, 30, "logint"), "caution": (0.0, 2.0, "lin"), "credit": (0.0, 1.0, "lin"), "elites": (2, 8, "logint")}
GENES = tuple(f"op_{o}" for o in OPERATORS) + tuple(SHAPE)
RUNS = 324      # task runs per search, the same for every policy; a limit of the engine, not of the policy


def _back(low, high, how, x):
    return (x - low) / (high - low) if how == "lin" else math.log(x / low) / math.log(high / low)


def original() -> Dict:
    """The settings of the Stage 20.33 engine `adaptive`, written in this form: four operators, equal shares."""
    genes = {f"op_{o}": 1.0 if o in ("one", "few", "many", "blend") else 0.0 for o in OPERATORS}
    for name, x in {"step": 1.0, "decay": 1.0, "batch": 8, "first_look": 6, "finalists": 2, "second_look": 18, "caution": .5, "credit": .75, "elites": 2}.items():
        genes[name] = _back(*SHAPE[name], x)
    return make(genes, 0, None)


def make(genes, generation, parent) -> Dict:
    genes = {g: round(min(1.0, max(0.0, float(genes[g]))), 6) for g in GENES}
    return {"schema": SCHEMA, "id": f"policy_{sha(genes)[:12]}", "generation": generation, "parent_sha256": parent, "genes": genes}


def sha(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def check(policy) -> Dict:
    """Strict: anything unexpected is refused, not repaired."""
    if not isinstance(policy, dict) or set(policy) != {"schema", "id", "generation", "parent_sha256", "genes"} or policy["schema"] != SCHEMA:
        raise ValueError("bad_policy:fields")
    genes = policy["genes"]
    if not isinstance(genes, dict) or set(genes) != set(GENES) or not all(type(x) in (int, float) and 0 <= x <= 1 for x in genes.values()):
        raise ValueError("bad_policy:genes")
    if type(policy["generation"]) is not int or policy["generation"] < 0 or policy["id"] != f"policy_{sha(genes)[:12]}":
        raise ValueError("bad_policy:identity")
    if not any(genes[f"op_{o}"] > 0 for o in OPERATORS):
        raise ValueError("bad_policy:no_operator")
    return policy


def settings(policy) -> Dict:
    g = check(policy)["genes"]; out = {"ops": [g[f"op_{o}"] ** 2 for o in OPERATORS]}
    for name, (low, high, how) in SHAPE.items():
        x = low + g[name] * (high - low) if how == "lin" else low * (high / low) ** g[name]
        out[name] = round(x) if how == "logint" else x
    return out


def vector(policy) -> List[float]:
    return [policy["genes"][g] for g in GENES]


def scrambled(policy, rng) -> Dict:
    """Control: the same changes since the original policy, attached to other settings."""
    a, b = vector(original()), vector(policy)
    change = [y - x for x, y in zip(a, b)]; rng.shuffle(change)
    return make({g: x + c for g, x, c in zip(GENES, a, change)}, policy["generation"], policy["parent_sha256"])
