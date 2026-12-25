"""What the improver knows, as separate immutable objects, each with its own hash.

The solver is one object. Everything about *how to search* is in the others, and only those can be handed to another
lineage (`knowledge`). They hold no solver weight, no sign, no task, no name of a candidate and no permission.
"""
from __future__ import annotations
import hashlib, json, math
from dataclasses import asdict, dataclass, fields
from typing import Tuple
from .families import D, check_solver

SCHEMA = "rsix.adaptive_search_state.v1"
OPERATORS = ("one", "few", "many", "blend")   # change one feature, three, about half, or mix two good solvers


def canon(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(value) -> str:
    return hashlib.sha256(canon(value)).hexdigest()


class Part:
    """Base of the state objects: frozen, with a hash that depends on kind and content."""
    @property
    def sha256(self) -> str:
        return sha({"object": type(self).__name__, **asdict(self)})


def _numbers(values, size, low, high, name):
    if len(values) != size or not all(type(x) in (int, float) and math.isfinite(x) and low <= x <= high for x in values):
        raise ValueError(f"bad_state:{name}")


@dataclass(frozen=True)
class SolverCapability(Part):
    weights: Tuple[float, ...]
    def __post_init__(self):
        check_solver({"kind": "param", "solver": "weights.v1", "weights": list(self.weights)})


@dataclass(frozen=True)
class SearchStrategy(Part):
    """Fixed by the engine's version; a lineage cannot change it."""
    name: str = "adaptive.v1"
    operators: Tuple[str, ...] = OPERATORS
    def __post_init__(self):
        if self.name != "adaptive.v1" or tuple(self.operators) != OPERATORS:
            raise ValueError("bad_state:strategy")


@dataclass(frozen=True)
class SearchPolicy(Part):
    """Exploration against exploitation. `trust` is how many observations inherited knowledge may count for."""
    explore: float = 0.25
    step: float = 1.0
    trust: float = 40.0
    def __post_init__(self):
        _numbers((self.explore,), 1, 0.05, 1, "explore"); _numbers((self.step,), 1, .01, 10, "step"); _numbers((self.trust,), 1, 0, 1000, "trust")


@dataclass(frozen=True)
class OperatorEffectiveness(Part):
    """Per kind of change: how much of it was tried and how much it gained. Per feature: how much changing it mattered."""
    tried: Tuple[float, ...] = (0.0,) * len(OPERATORS)
    gained: Tuple[float, ...] = (0.0,) * len(OPERATORS)
    feature_seen: Tuple[float, ...] = (0.0,) * D
    feature_effect: Tuple[float, ...] = (0.0,) * D     # sums of absolute effects, so no direction is stored
    def __post_init__(self):
        for name, size in (("tried", len(OPERATORS)), ("gained", len(OPERATORS)), ("feature_seen", D), ("feature_effect", D)):
            _numbers(getattr(self, name), size, 0, 1e9, name)


@dataclass(frozen=True)
class Uncertainty(Part):
    """Sums of squared effects, from which the spread of each estimate follows."""
    feature_square: Tuple[float, ...] = (0.0,) * D
    noise_sum: float = 0.0
    noise_count: float = 0.0
    def __post_init__(self):
        _numbers(self.feature_square, D, 0, 1e9, "feature_square"); _numbers((self.noise_sum, self.noise_count), 2, 0, 1e9, "noise")


@dataclass(frozen=True)
class SearchExperience(Part):
    generations: int = 0
    candidates: int = 0
    def __post_init__(self):
        if any(type(x) is not int or not 0 <= x < 10 ** 9 for x in (self.generations, self.candidates)):
            raise ValueError("bad_state:experience")


@dataclass(frozen=True)
class ResourceAllocation(Part):
    """Task runs. The total is the engine's limit, not something that can be learned."""
    total: int = 600
    first_look: int = 6
    second_look: int = 18
    batch: int = 8
    def __post_init__(self):
        if (self.total, self.first_look, self.second_look, self.batch) != (600, 6, 18, 8):
            raise ValueError("bad_state:allocation")


@dataclass(frozen=True)
class CandidateProvenance(Part):
    """One proposal: what it was made from, by which operator, and the hash of the knowledge used."""
    candidate_sha256: str
    parent_sha256: str
    operator: str
    knowledge_sha256: str
    batch: int


@dataclass(frozen=True)
class EvaluationHistory(Part):
    """The scores of a run, in order. Kept as evidence; never handed on."""
    entries: Tuple[Tuple[str, int, float], ...] = ()


KNOWLEDGE = {"strategy": SearchStrategy, "policy": SearchPolicy, "effectiveness": OperatorEffectiveness,
             "uncertainty": Uncertainty, "experience": SearchExperience, "allocation": ResourceAllocation}


@dataclass(frozen=True)
class Knowledge:
    strategy: SearchStrategy = SearchStrategy()
    policy: SearchPolicy = SearchPolicy()
    effectiveness: OperatorEffectiveness = OperatorEffectiveness()
    uncertainty: Uncertainty = Uncertainty()
    experience: SearchExperience = SearchExperience()
    allocation: ResourceAllocation = ResourceAllocation()

    def dump(self) -> dict:
        parts = {name: getattr(self, name) for name in KNOWLEDGE}
        body = {"schema": SCHEMA, **{n: {**asdict(p)} for n, p in parts.items()}, "hashes": {n: p.sha256 for n, p in parts.items()}}
        return json.loads(canon(body))

    @property
    def sha256(self) -> str:
        return sha(self.dump())

    def permuted(self, rng) -> "Knowledge":
        """The shuffled control: the same numbers attached to other features and other kinds of change."""
        f, o = list(range(D)), list(range(len(OPERATORS)))
        rng.shuffle(f); rng.shuffle(o)
        e, u = self.effectiveness, self.uncertainty
        return Knowledge(self.strategy, self.policy, OperatorEffectiveness(
            tuple(e.tried[i] for i in o), tuple(e.gained[i] for i in o), tuple(e.feature_seen[i] for i in f),
            tuple(e.feature_effect[i] for i in f)), Uncertainty(tuple(u.feature_square[i] for i in f), u.noise_sum, u.noise_count),
            self.experience, self.allocation)


def load(data) -> Knowledge:
    """Strict: unknown or missing fields, wrong hashes and wrong ranges are refused, not repaired."""
    if not isinstance(data, dict) or set(data) != {"schema", "hashes", *KNOWLEDGE} or data["schema"] != SCHEMA:
        raise ValueError("bad_state:fields")
    parts = {}
    for name, kind in KNOWLEDGE.items():
        raw = data[name]
        if not isinstance(raw, dict) or set(raw) != {f.name for f in fields(kind)}:
            raise ValueError(f"bad_state:{name}")
        parts[name] = kind(**{k: tuple(v) if isinstance(v, list) else v for k, v in raw.items()})
        if data["hashes"].get(name) != parts[name].sha256:
            raise ValueError(f"bad_state:hash:{name}")
    return Knowledge(**parts)
