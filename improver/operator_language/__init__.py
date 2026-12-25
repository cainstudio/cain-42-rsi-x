"""Search moves as data: the improver builds its own operators from safe steps instead of only setting shares of nine fixed ones.

An operator is nine numbers between 0 and 1 that `move` interprets. There is no generated code, no solver weight, no task and no
permission in it. With all three shares at 0 the search is exactly that of improver/meta_improver/search.py.
Exploratory: not connected to the governed loop and not part of any frozen protocol.
"""
from __future__ import annotations
import hashlib, json, math, statistics
from improver.meta_improver import policy as P, search as R

PARTS = ("share", "average", "difference", "worked", "failed", "width", "focus", "noise", "shrink")
MADE = 3
GENES = (*P.GENES, *(f"made{k}_{part}" for k in range(MADE) for part in PARTS))
SCHEMA = "rsix.operator_policy.v1"


def sha(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def make(genes, generation=0, parent=None):
    genes = {g: round(min(1.0, max(0.0, float(genes[g]))), 6) for g in GENES}
    return {"schema": SCHEMA, "id": f"operators_{sha(genes)[:12]}", "generation": generation, "parent_sha256": parent, "genes": genes}


def original():
    """The original policy; the made operators exist as a plain mixture but have no share."""
    return make({**P.original()["genes"], **{f"made{k}_{part}": 0.0 if part == "share" else .3 for k in range(MADE) for part in PARTS}})


def check(p):
    if not isinstance(p, dict) or set(p) != {"schema", "id", "generation", "parent_sha256", "genes"} or p["schema"] != SCHEMA:
        raise ValueError("bad_operator_policy:fields")
    if not isinstance(p["genes"], dict) or set(p["genes"]) != set(GENES) or not all(type(x) in (int, float) and 0 <= x <= 1 for x in p["genes"].values()):
        raise ValueError("bad_operator_policy:genes")
    if type(p["generation"]) is not int or p["generation"] < 0 or p["id"] != f"operators_{sha(p['genes'])[:12]}":
        raise ValueError("bad_operator_policy:identity")
    return p


def fixed_part(p):
    return P.make({g: p["genes"][g] for g in P.GENES}, p["generation"], p["parent_sha256"])


def move(parts, space, elites, failed, worked, step, rng):
    """One made operator: start point, pulls along known directions, a mask, noise, and a pull back to the origin."""
    size, best = space.size, elites[0]
    centre = [statistics.fmean(e[i] for e in elites) for i in range(size)]; w = [b + parts["average"] * (c - b) for b, c in zip(best, centre)]
    pull = [0.0] * size
    if len(elites) > 1:
        a, b = rng.sample(elites, 2); pull = [x + 1.5 * parts["difference"] * (p - q) for x, p, q in zip(pull, a, b)]
    if worked:
        d = rng.choice(worked); pull = [x + 1.5 * parts["worked"] * m for x, m in zip(pull, d)]
    if failed:
        d = rng.choice(failed); pull = [x - 1.5 * parts["failed"] * m for x, m in zip(pull, d)]
    count = max(1, round(size ** parts["width"])); lately = sorted(range(size), key=lambda i: -max((abs(m[i]) for m in worked), default=0.0))[:count]
    chosen = lately if worked and rng.random() < parts["focus"] else rng.sample(range(size), count)
    for i in chosen:
        w[i] += pull[i] + rng.gauss(0, 2 * parts["noise"] * step); w[i] += .5 * parts["shrink"] * (space.origin[i] - w[i])
    return [max(space.low, min(space.high, x)) for x in w]


class Space:
    """The space of these policies, so that the same search can work on them."""
    size, scale, origin, low, high = len(GENES), .16, tuple(original()["genes"][g] for g in GENES), 0.0, 1.0
    build = staticmethod(lambda w: make(dict(zip(GENES, w)), 1))
    read = staticmethod(lambda p: [p["genes"][g] for g in GENES])


def search(start, tasks, rng, measure, policy, runs=P.RUNS, space=R.Solvers):
    """meta_improver.search with up to three more operators. The compute limit is the caller's, never the policy's."""
    genes = check(policy)["genes"]; s = P.settings(fixed_part(policy)); made = [{part: genes[f"made{k}_{part}"] for part in PARTS} for k in range(MADE)]
    names = (*P.OPERATORS, *(f"made{k}" for k in range(MADE))); shares = [*s["ops"], *(4 * m["share"] for m in made)]
    best = space.read(start); elites, failed, worked, records = [best], [], [], []; tried, gained = dict.fromkeys(names, 0), dict.fromkeys(names, 0.0); left, number = runs, 0
    while True:
        first, second, finalists = s["first_look"], s["second_look"], s["finalists"]
        batch = min(s["batch"], (left - (finalists + 1) * second) // first - 1)
        if batch < max(1, min(finalists, 2)):
            break
        finalists = min(finalists, batch); looks, base_solver = tasks(first), space.build(elites[0]); base = measure(base_solver, looks); left -= first
        average = sum(gained.values()) / max(sum(tried.values()), 1); value = {o: (gained[o] + 2 * average) / (tried[o] + 2) for o in names}; top = max(value[o] for o, w in zip(names, shares) if w > 0)
        ops = [w * ((1 - s["credit"]) + s["credit"] * (value[o] / top if top > 0 else 1.0)) for o, w in zip(names, shares)]; field = []
        for k in range(batch):
            step = space.scale * s["step"] * s["decay"] ** number; new = sum(ops[len(P.OPERATORS):])
            if new and rng.random() < new / sum(ops):
                j = rng.choices(range(MADE), ops[len(P.OPERATORS):])[0]; op, w = f"made{j}", move(made[j], space, elites, failed, worked, step, rng)
            else:
                w, op = R._propose(space, ops[:len(P.OPERATORS)], elites, failed, worked, step, rng)
            solver = space.build(w); diffs = [a - b for a, b in zip(measure(solver, looks), base)]; left -= first
            tried[op] += 1; gained[op] += max(statistics.fmean(diffs), 0.0); field.append((statistics.fmean(diffs), -k, space.read(solver), diffs, op))
        field.sort(reverse=True, key=lambda x: x[:2]); more = tasks(second); base2 = measure(base_solver, more); left -= second; finals = []
        for _, _, w, diffs, op in field[:finalists]:
            diffs = diffs + [a - b for a, b in zip(measure(space.build(w), more), base2)]; left -= second
            mean = statistics.fmean(diffs); finals.append((mean - s["caution"] * statistics.stdev(diffs) / math.sqrt(len(diffs)), w, op, mean))
        finals.sort(key=lambda x: -x[0]); old = elites[0]; change = lambda w: [a - b for a, b in zip(w, old)]; won = finals[0][0] > 0
        records.append({"batch": number, "won": won, "operator": finals[0][2] if won else None, "tried": {o: sum(f[4] == o for f in field) for o in names if any(f[4] == o for f in field)}})
        failed = [change(f[2]) for f in field[-3:] if f[0] < 0] + failed[:5]
        if won:
            worked = [change(finals[0][1])] + worked[:3]; elites = [finals[0][1], *[f[1] for f in finals[1:] if f[3] > 0], *elites]
        else:
            elites = [elites[0], *[f[1] for f in finals if f[3] > -.02], *elites[1:]]
        elites = elites[:s["elites"]]; number += 1
    return {"best": start if elites[0] == space.read(start) else space.build(elites[0]), "task_runs": runs - left, "records": records}
