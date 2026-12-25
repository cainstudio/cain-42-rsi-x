"""Three more task families, held out: no search policy is ever learned on them. Each mixes limits of the older families.

DUAL: two budgets and items that exclude each other. CREW: deadlines and items that exclude each other. RUSH: deadlines and a
second budget. `shift` gives any family more items and tighter limits than were met in learning. Optima are exact.
"""
from __future__ import annotations
import hashlib
from improver.adaptive_improver.families import FAMILIES as SEEN, NO_DUE, ItemTask, make_item_task, rng_of, variant

HELD_OUT = ("DUAL", "CREW", "RUSH")
SPLITS = ("develop", "validate", "exam")
PARENTS = {"DUAL": ("PACK", "LINK"), "CREW": ("JOBS", "LINK"), "RUSH": ("JOBS", "PACK")}


def exact(t: ItemTask) -> float:
    """Best total value under all limits together. A set of jobs that can be on time is on time in order of due date."""
    n = len(t.values); order = sorted(range(n), key=lambda i: t.due[i])
    rest = [0.0] * (n + 1)
    for k in range(n - 1, -1, -1):
        rest[k] = rest[k + 1] + t.values[order[k]]
    blocked = [0] * n
    for i, j in t.links:
        blocked[i] |= 1 << j; blocked[j] |= 1 << i
    top, seen = 0.0, {}

    def go(k, value, a, b, clock, closed):
        nonlocal top
        top = max(top, value)
        if k == n or value + rest[k] <= top:
            return
        key = (k, a, b, clock, closed)
        if seen.get(key, -1.0) >= value:
            return
        seen[key] = value
        i = order[k]; timed = t.due[i] < NO_DUE; end = clock + t.cost_a[i] if timed else clock
        if a + t.cost_a[i] <= t.limit_a and b + t.cost_b[i] <= t.limit_b and end <= t.due[i] and not closed >> i & 1:
            go(k + 1, value + t.values[i], a + t.cost_a[i], b + t.cost_b[i], end, closed | blocked[i])
        go(k + 1, value, a, b, clock, closed)
    go(0, 0.0, 0, 0, 0, 0)
    return top


def make_task(family: str, name: str, split: str, idx: int, shift: bool = False) -> ItemTask:
    """The older families are unchanged. A split is part of every random stream, so splits never share a task."""
    if split not in SPLITS:
        raise ValueError("unknown_split")
    if family in SEEN and not shift:
        return make_item_task(family, name, split, idx)
    first, second = PARENTS.get(family, (family, family))
    v, w, r = variant(first, name), variant(second, name), rng_of("mixed-task", family, name, split, idx, shift)
    import math
    n = int(v["n"]) + (3 if shift else 0); hard = .85 if shift else 1.0
    a, b = [r.randint(2, 20) for _ in range(n)], [r.randint(2, 20) for _ in range(n)]
    values = [round(math.exp(v["spread"] * (v["corr"] * (x - 11) / 6 + math.sqrt(1 - v["corr"] ** 2) * r.gauss(0, 1) * .8)) * 10, 3) for x in a]
    limit_a = limit_b = 10 ** 6; due, links = [NO_DUE] * n, []
    if "PACK" in (first, second):
        pack = v if first == "PACK" else w
        limit_b = int((pack["tight_b"] + (.15 if second != first else 0)) * hard * sum(b))
        if "JOBS" not in (first, second):
            limit_a = int((pack["tight"] + (.15 if second != first else 0)) * hard * sum(a))
    if "JOBS" in (first, second):
        horizon = v["tight"] * hard * sum(a) * 1.6
        due = [max(c, int(r.uniform(.2, 1.0) * horizon)) for c in a]
    if "LINK" in (first, second):
        links = [[i, j] for i in range(n) for j in range(i) if r.random() < w["density"] * (.6 if second != first else 1.0)]
    uid = hashlib.sha256(f"{family}|{name}|{split}|{idx}|{shift}".encode()).hexdigest()[:16]
    t = ItemTask(uid, family, values, a, b, due, links, limit_a, limit_b, 0.0)
    t.optimum = round(exact(t), 6)
    return t
