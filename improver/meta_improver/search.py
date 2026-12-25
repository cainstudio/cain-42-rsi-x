"""First-level search for a better solver, steered completely by a search policy (policy.py).
The same search can work on search policies instead of solvers (`Policies`): then the improver improves improvers.

New compared with the Stage 20.33 engine: five more operators, among them two that learn from outcomes directly (`mirror`
goes the other way from a change that failed, `repeat` goes further in a direction that worked), a set of good solvers instead
of one, and a policy-controlled split of the fixed compute between many short looks and few long ones.
"""
from __future__ import annotations
import math, statistics
from improver.adaptive_improver.engine import solver_of
from improver.adaptive_improver.families import D
from .policy import GENES, OPERATORS, RUNS, make, original, settings, sha, vector

FEW = 3


class Solvers:
    """The space of solvers: 16 weights around zero."""
    size, scale, origin, low, high = D, 1.0, (0.0,) * D, -50.0, 50.0
    build = staticmethod(solver_of)
    read = staticmethod(lambda solver: list(solver["weights"]))


class Policies:
    """The space of search policies: the improver can be applied to itself. 18 settings between 0 and 1, around the original policy."""
    size, scale, origin, low, high = len(GENES), .16, tuple(vector(original())), 0.0, 1.0
    build = staticmethod(lambda w: make(dict(zip(GENES, w)), 1, sha(original())))
    read = staticmethod(vector)


def _propose(space, ops, elites, failed, worked, step, rng):
    """(weights, operator). Uses the policy, solvers found in this run and their outcomes. No task, no name."""
    best = elites[0]
    usable = {"blend": len(elites) > 1, "average": len(elites) > 2, "mirror": bool(failed), "repeat": bool(worked), "drop": any(b != o for b, o in zip(best, space.origin))}
    weights = [w if usable.get(o, True) else 0.0 for o, w in zip(OPERATORS, ops)]
    if not any(weights):
        weights = [1.0 if o == "few" else 0.0 for o in OPERATORS]
    op = rng.choices(OPERATORS, weights)[0]
    if op in ("one", "few", "many"):
        w = list(best)
        for i in rng.sample(range(space.size), {"one": 1, "few": FEW, "many": space.size // 2}[op]):
            w[i] += rng.gauss(0, step)
    elif op == "blend":
        other, share = rng.choice(elites[1:]), rng.uniform(.25, 1.25)
        w = [b + share * (o - b) for b, o in zip(best, other)]
    elif op in ("mirror", "repeat"):
        move, share = rng.choice(failed if op == "mirror" else worked), rng.uniform(.3, 1.2)
        w = [b + (-share if op == "mirror" else share) * m for b, m in zip(best, move)]
    elif op == "fresh":
        w = [o + rng.gauss(0, step) for o in space.origin]
    elif op == "average":
        w = [statistics.fmean(e[i] for e in elites) + rng.gauss(0, step / 6) for i in range(space.size)]
    else:
        w = list(best); i = rng.choice([i for i in range(space.size) if w[i] != space.origin[i]]); w[i] = space.origin[i]
    return [max(space.low, min(space.high, x)) for x in w], op


def search(start, tasks, rng, measure, policy, runs=RUNS, space=Solvers):
    """`tasks(n)` gives the next n development tasks, `measure(solver, tasks) -> [quality]` is the caller's evaluator."""
    s = settings(policy)
    best = space.read(start); elites, failed, worked, records = [best], [], [], []
    tried, gained = dict.fromkeys(OPERATORS, 0), dict.fromkeys(OPERATORS, 0.0)
    left, number = runs, 0
    while True:
        first, second, finalists = s["first_look"], s["second_look"], s["finalists"]
        batch = min(s["batch"], (left - (finalists + 1) * second) // first - 1)   # the last batch takes what is left
        if batch < max(1, min(finalists, 2)):
            break
        finalists = min(finalists, batch)
        looks, base_solver = tasks(first), space.build(elites[0])
        base = measure(base_solver, looks); left -= first
        average = sum(gained.values()) / max(sum(tried.values()), 1)
        value = {o: (gained[o] + 2 * average) / (tried[o] + 2) for o in OPERATORS}; top = max(value.values())
        ops = [w * ((1 - s["credit"]) + s["credit"] * (value[o] / top if top > 0 else 1.0)) for o, w in zip(OPERATORS, s["ops"])]
        field = []
        for k in range(batch):
            w, op = _propose(space, ops, elites, failed, worked, space.scale * s["step"] * s["decay"] ** number, rng)
            solver = space.build(w); diffs = [a - b for a, b in zip(measure(solver, looks), base)]; left -= first
            tried[op] += 1; gained[op] += max(statistics.fmean(diffs), 0.0)
            field.append((statistics.fmean(diffs), -k, space.read(solver), diffs, op))
        field.sort(reverse=True, key=lambda x: x[:2])
        more = tasks(second); base2 = measure(base_solver, more); left -= second
        finals = []
        for _, _, w, diffs, op in field[:finalists]:
            diffs = diffs + [a - b for a, b in zip(measure(space.build(w), more), base2)]; left -= second
            mean, error = statistics.fmean(diffs), statistics.stdev(diffs) / math.sqrt(len(diffs))
            finals.append((mean - s["caution"] * error, w, op, mean))
        finals.sort(key=lambda x: -x[0])
        old = elites[0]; move = lambda w: [a - b for a, b in zip(w, old)]
        won = finals[0][0] > 0
        records.append({"batch": number, "candidates": batch, "won": won, "operator": finals[0][2] if won else None, "gain": round(finals[0][3], 6),
                        "tried": {o: sum(f[4] == o for f in field) for o in OPERATORS if any(f[4] == o for f in field)}})
        failed = [move(f[2]) for f in field[-3:] if f[0] < 0] + failed[:5]
        if won:
            worked = [move(finals[0][1])] + worked[:3]
            elites = [finals[0][1], *[f[1] for f in finals[1:] if f[3] > 0], *elites]
        else:
            elites = [elites[0], *[f[1] for f in finals if f[3] > -.02], *elites[1:]]
        elites = elites[:s["elites"]]; number += 1
    changed = sha(elites[0]) != sha(space.read(start))
    return {"best": space.build(elites[0]) if changed else start, "task_runs": runs - left, "records": records}
