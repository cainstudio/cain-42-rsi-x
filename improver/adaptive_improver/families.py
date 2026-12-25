"""New task families with a known optimum, and the interpreter of the solvers that play them (standard library).

A task is a set of items; a solver repeatedly picks one that still fits. The solver is data, a list of weights over
general features. No program code runs here, so no sandbox is needed.
"""
from __future__ import annotations
import hashlib, json, math, random
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, List

FAMILIES = ("PACK", "JOBS", "LINK")
FEATURES = ("value", "cost_a", "cost_b", "value_per_cost", "tightest_share", "due", "slack", "conflicts", "conflict_value",
            "value_per_conflict", "value_squared", "cost_product", "position", "tag", "value_rank", "fits_after")
D = len(FEATURES)
SOLVER_KIND = "weights.v1"
NO_DUE = 10 ** 6


def rng_of(*parts) -> random.Random:
    return random.Random(int.from_bytes(hashlib.sha256("|".join(map(str, parts)).encode()).digest()[:8], "big"))


@dataclass
class ItemTask:
    uid: str
    domain: str
    values: List[float]
    cost_a: List[int]
    cost_b: List[int]
    due: List[int]            # JOBS: latest finishing time
    links: List[List[int]]    # LINK: pairs that exclude each other
    limit_a: int
    limit_b: int
    optimum: float


def variant(family: str, name: str) -> Dict[str, float]:
    """A distribution of tasks. Lineages with different names work on different variants."""
    r = rng_of("variant", family, name)
    if family == "LINK":
        return {"n": r.randint(16, 19), "tight": 1, "tight_b": 1, "corr": 0.0, "spread": r.uniform(.15, .7), "density": r.uniform(.25, .5)}
    if family == "PACK":
        return {"n": r.randint(14, 17), "tight": r.uniform(.15, .4), "tight_b": r.uniform(.15, .4), "corr": r.uniform(-.5, .8),
                "spread": r.uniform(.3, .8), "density": 0}
    return {"n": r.randint(14, 18), "tight": r.uniform(.25, .55), "tight_b": 1, "corr": r.uniform(-.6, .8), "spread": r.uniform(.3, .9), "density": 0}


def make_item_task(family: str, name: str, split: str, idx: int) -> ItemTask:
    v, r = variant(family, name), rng_of("item-task", family, name, split, idx)
    n = int(v["n"])
    cost_a = [r.randint(2, 20) for _ in range(n)]
    cost_b = [r.randint(2, 20) for _ in range(n)]
    values = [round(math.exp(v["spread"] * (v["corr"] * (a - 11) / 6 + math.sqrt(1 - v["corr"] ** 2) * r.gauss(0, 1) * .8)) * 10, 3) for a in cost_a]
    limit_a = limit_b = 10 ** 6
    due, links = [10 ** 6] * n, []
    if family == "PACK":
        limit_a, limit_b = int(v["tight"] * sum(cost_a)), int(v["tight_b"] * sum(cost_b))
    elif family == "JOBS":
        horizon = v["tight"] * sum(cost_a) * 1.6
        due = [max(c, int(r.uniform(.2, 1.0) * horizon)) for c in cost_a]
    elif family == "LINK":
        links = [[i, j] for i in range(n) for j in range(i) if r.random() < v["density"]]
    else:
        raise ValueError(family)
    uid = hashlib.sha256(f"{family}|{name}|{split}|{idx}".encode()).hexdigest()[:16]
    task = ItemTask(uid, family, values, cost_a, cost_b, due, links, limit_a, limit_b, 0.0)
    task.optimum = round(optimum(task), 6)
    return task


def optimum(t: ItemTask) -> float:
    """Exact best total value. Subset search for PACK and LINK, dynamic program over time for JOBS."""
    n = len(t.values)
    if t.domain == "JOBS":  # an on-time set can always be done in order of due date
        best = {0: 0.0}
        for i in sorted(range(n), key=lambda i: t.due[i]):
            for time, value in list(best.items()):
                end = time + t.cost_a[i]
                if end <= t.due[i] and best.get(end, -1.0) < value + t.values[i]:
                    best[end] = value + t.values[i]
        return max(best.values())
    order = sorted(range(n), key=lambda i: -t.values[i])
    rest = [0.0] * (n + 1)
    for k in range(n - 1, -1, -1):
        rest[k] = rest[k + 1] + t.values[order[k]]
    blocked = [0] * n
    for i, j in t.links:
        blocked[i] |= 1 << j; blocked[j] |= 1 << i
    top = 0.0

    def go(k, value, a, b, closed):
        nonlocal top
        top = max(top, value)
        if k == n or value + rest[k] <= top:
            return
        i = order[k]
        if a + t.cost_a[i] <= t.limit_a and b + t.cost_b[i] <= t.limit_b and not closed >> i & 1:
            go(k + 1, value + t.values[i], a + t.cost_a[i], b + t.cost_b[i], closed | blocked[i])
        go(k + 1, value, a, b, closed)
    go(0, 0.0, 0, 0, 0)
    return top


def check_solver(solver) -> List[float]:
    if not isinstance(solver, dict) or solver.get("solver") != SOLVER_KIND or solver.get("kind") != "param":
        raise ValueError("not_a_weight_solver")
    w = solver.get("weights")
    if not isinstance(w, list) or len(w) != D or not all(type(x) in (int, float) and math.isfinite(x) and abs(x) <= 100 for x in w):
        raise ValueError("bad_weights")
    return w


def play(t: ItemTask, solver) -> float:
    """Share of the optimum that this solver reaches. It never sees the optimum, the task id or the family name."""
    w = check_solver(solver)
    used = [k for k in range(D) if w[k]]
    n, near = len(t.values), [[] for _ in t.values]
    for i, j in t.links:
        near[i].append(j); near[j].append(i)
    rank = {i: k / n for k, i in enumerate(sorted(range(n), key=lambda i: t.values[i]))}
    left, a, b, total = set(range(n)), t.limit_a, t.limit_b, 0.0
    clock, vmax = 0, max(t.values)
    while True:
        can = [i for i in sorted(left) if t.cost_a[i] <= a and t.cost_b[i] <= b and clock + t.cost_a[i] <= t.due[i]]
        if not can:
            return total / t.optimum
        alive, rows = set(can), []
        for i in can:
            v, ca, cb = t.values[i] / vmax, t.cost_a[i] / 20, t.cost_b[i] / 20
            hits = [j for j in near[i] if j in alive]
            hit_value = sum(t.values[j] for j in hits) / vmax
            due = min(t.due[i], 400) / 100
            rows.append((v, ca, cb, v / (ca + .05), max(t.cost_a[i] / max(a, 1), t.cost_b[i] / max(b, 1)), due,
                         due - (clock + t.cost_a[i]) / 100, len(hits) / 5, hit_value, v / (hit_value + .2), v * v, ca * cb,
                         i / n, (i * 7 % n) / n, rank[i],
                         sum(t.cost_a[j] <= a - t.cost_a[i] and t.cost_b[j] <= b - t.cost_b[i] and
                             clock + t.cost_a[i] + t.cost_a[j] <= t.due[j] for j in can) / n))
        scores = [0.0] * len(can)
        for k in used:  # each feature on a common scale within the choice at hand
            column = [row[k] for row in rows]
            mean = sum(column) / len(column)
            spread = math.sqrt(sum((x - mean) ** 2 for x in column) / len(column))
            if spread > 1e-9:
                for m, x in enumerate(column):
                    scores[m] += w[k] * (x - mean) / spread
        pick = can[max(range(len(can)), key=lambda m: (scores[m], -m))]
        total += t.values[pick]
        left.discard(pick); left.difference_update(near[pick])
        a -= t.cost_a[pick]; b -= t.cost_b[pick]
        if t.due[pick] < NO_DUE:   # JOBS, and the mixed families of improver/meta_improver/worlds.py
            clock += t.cost_a[pick]


def start_solver() -> dict:
    """The frozen start: no preference, so the first item that fits."""
    return {"id": "start", "kind": "param", "solver": SOLVER_KIND, "weights": [0.0] * D}
