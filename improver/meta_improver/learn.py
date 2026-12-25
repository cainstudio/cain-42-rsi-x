"""Second-level search: find a better search policy. One call is one generation of the improver.

    current policy + what is known about changing policies -> children -> races on fresh development variants -> one candidate

It never adopts. The caller fixes the candidate, lets the ledger draw an exam from another random stream, and asks for approval.
Failed children are used too: a change that lost points away from itself. What is known is kept per kind of knowledge, and
none of it reaches the first-level search except through an adopted policy.
"""
from __future__ import annotations
import math, statistics
from dataclasses import dataclass
from typing import Dict, Tuple
from . import policy as P

STAGES = ((32, 9), (10, 18), (4, 45))        # (children kept, variants per child); each stage uses new variants
SCHEMA = "rsix.meta_knowledge.v1"
KINDS = ("few", "many", "trend", "onward", "away")   # change 2 or 6 settings, follow the trend of all earlier children, repeat, or reverse
STALL = 2                                   # generations without an adoption until the changes become wider


def empty() -> Dict:
    return {"schema": SCHEMA, "generations": 0, "stalled": 0, "kinds": {k: [0, 0.0] for k in KINDS},
            "genes": {g: [0.0, 0.0, 0.0] for g in P.GENES}, "failed": [], "worked": []}


def check(k) -> Dict:
    """Strict: fixed fields, finite numbers, bounded size. It cannot carry a permission, a task or a solver."""
    number = lambda x: type(x) in (int, float) and math.isfinite(x) and abs(x) < 1e9
    count = lambda x: type(x) is int and 0 <= x < 10 ** 6
    ok = (isinstance(k, dict) and set(k) == set(empty()) and k["schema"] == SCHEMA and count(k["generations"]) and count(k["stalled"])
          and isinstance(k["kinds"], dict) and set(k["kinds"]) == set(KINDS) and all(len(v) == 2 and all(map(number, v)) for v in k["kinds"].values())
          and isinstance(k["genes"], dict) and set(k["genes"]) == set(P.GENES) and all(len(v) == 3 and all(map(number, v)) for v in k["genes"].values())
          and all(isinstance(k[n], list) and len(k[n]) <= 6 and all(isinstance(m, list) and len(m) == len(P.GENES) and all(number(x) and abs(x) <= 1 for x in m)
                                                                   for m in k[n]) for n in ("failed", "worked")))
    if not ok:
        raise ValueError("bad_meta_knowledge")
    return k


@dataclass(frozen=True)
class Style:
    """How a lineage searches for better policies. Each style is one hypothesis; `Style()` is what the governed engine uses."""
    stages: Tuple = STAGES          # (children kept, variants per child)
    kinds: Tuple = KINDS            # kinds of change that may be used
    width: float = 1.0              # size of the changes
    carry: bool = True              # keep the knowledge from one generation to the next
    archive: int = 0                # so many good but not adopted policies also have children
    random: bool = False            # control: policies drawn at random instead of children


def chances(k, kinds=KINDS):
    """Probability of each kind of change. A kind that cannot be used has probability 0. Order comes from KINDS, never from the data."""
    usable = {"trend": any(v[2] for v in k["genes"].values()), "onward": bool(k["worked"]), "away": bool(k["failed"])}
    tried, gained = sum(k["kinds"][n][0] for n in KINDS), sum(k["kinds"][n][1] for n in KINDS)
    average = (gained + .01) / (tried + 4)
    raw = [(.25 * average + (k["kinds"][n][1] + 4 * average) / (k["kinds"][n][0] + 4)) if n in kinds and usable.get(n, True) else 0.0 for n in KINDS]
    if not sum(raw) > 0:
        raise ValueError("no_usable_kind")
    return [x / sum(raw) for x in raw]


def child(policy, k, rng, style=Style(), base=None):
    """(new policy, kind, change). Settings whose change mattered are changed more often; every setting keeps a chance."""
    own = P.vector(policy); base = own if base is None else base
    if style.random:
        new = P.make({g: rng.random() for g in P.GENES}, policy["generation"] + 1, P.sha(policy))
        return new, "random", [b - a for a, b in zip(own, P.vector(new))]
    width = .16 * style.width * (1.6 if k["stalled"] >= STALL else 1.0)
    kind = rng.choices(KINDS, chances(k, style.kinds))[0]
    if kind in ("few", "many"):
        weights = [.5 + (abs(s) + 1e-4) / (n + 2) * 200 for n, s, _ in (k["genes"][g] for g in P.GENES)]   # by name: a stored copy has its keys in another order
        pool, change = list(range(len(base))), [0.0] * len(base)
        for _ in range(2 if kind == "few" else 6):
            i = rng.choices(pool, [weights[j] for j in pool])[0]; pool.remove(i)
            change[i] = rng.gauss(0, width)
    elif kind == "trend":
        trend = [d / (n + 2) for n, _, d in (k["genes"][g] for g in P.GENES)]
        share = rng.uniform(.5, 2.0) * width / max(map(abs, trend))
        change = [share * x + rng.gauss(0, width / 4) for x in trend]
    else:
        move = rng.choice(k["worked"] if kind == "onward" else k["failed"])
        share = rng.uniform(.4, 1.3) * (1 if kind == "onward" else -1)
        change = [share * m + (rng.gauss(0, width / 4) if rng.random() < .2 else 0.0) for m in move]
    new = P.make({g: b + c for g, b, c in zip(P.GENES, base, change)}, policy["generation"] + 1, P.sha(policy))
    return new, kind, [b - a for a, b in zip(own, P.vector(new))]


def transferred(policy, donor, rng):
    """A child that takes about half of its settings, or all of them, from a policy of another lineage."""
    share = rng.choice((.5, .5, 1.0)); a, b = P.vector(policy), P.vector(donor)
    new = P.make({g: y if rng.random() < share else x for g, x, y in zip(P.GENES, a, b)}, policy["generation"] + 1, P.sha(policy))
    return new, [y - x for x, y in zip(a, P.vector(new))]


def cost(style=Style()):
    """Searches of one generation without its exam."""
    return sum((keep + 1) * n for keep, n in style.stages)


def generation(policy, knowledge, variants, yields, rng, style=Style(), archive=(), donors=()):
    """`variants(n)` names n new development variants. `yields([(policy, variant)]) -> [quality]` runs governed searches.

    `donors`: [(name of the source, policy)] for transfer experiments; a quarter of the children then use them.
    Returns the candidate (or None), the new knowledge and a diagnosis that keeps measurements and explanations apart.
    """
    k = check(knowledge); field, searches, log, tries = [], 0, [], 0
    while len(field) < style.stages[0][0]:
        tries += 1
        if tries > 5000:
            raise RuntimeError("no_new_children")
        source = None
        if donors and rng.random() < .25:
            source, donor = rng.choice(list(donors)); new, change = transferred(policy, donor, rng); kind = "transfer"
        else:
            base = P.vector(rng.choice(list(archive))) if archive and rng.random() < .4 else None
            new, kind, change = child(policy, k, rng, style, base)
        if any(P.vector(new)[:len(P.OPERATORS)]) and new["id"] != policy["id"] and all(new["id"] != f["policy"]["id"] for f in field):
            field.append({"policy": new, "kind": kind, "change": change, "diffs": [], "source": source})
    everyone = list(field)
    for keep, n in style.stages:
        field = sorted(field, key=lambda f: -statistics.fmean(f["diffs"]) if f["diffs"] else 0.0)[:keep]
        names = variants(n)
        results = yields([(p, v) for p in (policy, *[f["policy"] for f in field]) for v in names]); searches += len(results)
        if not all(type(x) in (int, float) and 0 <= x <= 1.000001 for x in results):
            raise ValueError("invalid_quality")
        base = results[:n]
        for i, f in enumerate(field, 1):
            f["diffs"] += [a - b for a, b in zip(results[i * n:(i + 1) * n], base)]
        log.append({"children": len(field), "variants": n, "best_mean": round(max(statistics.fmean(f["diffs"]) for f in field), 6)})
    lower = lambda f: statistics.fmean(f["diffs"]) - statistics.stdev(f["diffs"]) / math.sqrt(len(f["diffs"]))
    best = max(field, key=lower)
    kinds, genes = {a: list(b) for a, b in k["kinds"].items()}, {a: list(b) for a, b in k["genes"].items()}
    first = style.stages[0][1]
    for f in everyone:
        if f["kind"] not in kinds:
            continue             # transfers and random policies are not changes this knowledge is about
        m = statistics.fmean(f["diffs"]); weight = len(f["diffs"]) / (len(f["diffs"]) + 12)    # little evidence counts little
        kinds[f["kind"]][0] += 1; kinds[f["kind"]][1] = round(kinds[f["kind"]][1] + weight * max(m, 0.0), 8)
        size = sum(abs(c) for c in f["change"]) or 1
        for g, c in zip(P.GENES, f["change"]):
            share = abs(c) / size
            genes[g] = [round(genes[g][0] + share, 6), round(genes[g][1] + weight * share * m, 8), round(genes[g][2] + weight * (1 if c > 0 else -1) * share * m, 8)]
    ranked = sorted(everyone, key=lambda f: statistics.fmean(f["diffs"]))
    small = lambda f: [round(c, 6) for c in f["change"]]
    found = lower(best) > 0
    new = {"schema": SCHEMA, "generations": k["generations"] + 1, "stalled": k["stalled"], "kinds": kinds, "genes": genes,
           "failed": ([small(f) for f in ranked[:2] if statistics.fmean(f["diffs"]) < 0] + k["failed"])[:6],
           "worked": ([small(best)] if found else []) + k["worked"]}
    new["worked"] = new["worked"][:4]
    facts = {"stages": log, "searches": searches, "children_better_in_first_look": sum(statistics.fmean(f["diffs"][:first]) > 0 for f in everyone),
             "candidate": best["policy"]["id"] if found else None, "candidate_kind": best["kind"], "candidate_source": best["source"], "development_gain": round(statistics.fmean(best["diffs"]), 6),
             "changed": {g: [round(a, 3), round(b, 3)] for g, a, b in zip(P.GENES, P.vector(policy), P.vector(best["policy"])) if abs(a - b) > .02},
             "worst_change": {g: round(c, 3) for g, c in zip(P.GENES, ranked[0]["change"]) if abs(c) > .02}, "worst_gain": round(statistics.fmean(ranked[0]["diffs"]), 6)}
    by_kind = {}
    for f in everyone:
        by_kind.setdefault(f["kind"], []).append(statistics.fmean(f["diffs"][:first]))
    facts["first_look_by_kind"] = {n: [len(x), round(statistics.fmean(x), 6)] for n, x in sorted(by_kind.items())}
    good = [f["policy"] for f in sorted(field, key=lower, reverse=True) if f is not best and statistics.fmean(f["diffs"]) > -.003]
    return {"archive": good, "candidate": best["policy"] if found else None, "knowledge": check(new), "facts": facts, "searches": searches}


def after_decision(knowledge, adopted: bool) -> Dict:
    """Only the ledger's decision changes the stall counter; a refused candidate also stops being a direction to follow."""
    worked = knowledge["worked"] if adopted else knowledge["worked"][1:]
    return check({**knowledge, "stalled": 0 if adopted else knowledge["stalled"] + 1, "worked": worked})
