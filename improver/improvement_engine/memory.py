"""What earlier generations learned about where to search.

Memory changes only which candidates are proposed. It holds no threshold, score or
permission, so a wrong or hostile memory can waste budget but cannot adopt anything.
"""
from __future__ import annotations
import hashlib, math
from improver.invention_engine.invent import GRAMMAR, validate_program

SHRINK = 4.0        # pseudo-observations pulling a template's credit to zero
TEMPERATURE = 0.05  # quality units
FLOOR = 0.04        # every template keeps at least this sampling share
ARCHIVE = 6


def empty():
    return {"schema": "rsix.search_memory.v1", "templates": {}, "archive": [], "failures": {}, "generations": 0}


def clean(memory):
    """Fail closed to an empty memory on any malformed field."""
    try:
        if not memory:
            return empty()
        if memory["schema"] != "rsix.search_memory.v1":
            raise ValueError("schema")
        out = empty()
        for name, (n, total) in memory["templates"].items():
            n, total = int(n), float(total)
            if name not in GRAMMAR or n < 0 or not math.isfinite(total) or abs(total) > n:
                raise ValueError("template")
            out["templates"][name] = [n, total]
        for item in memory["archive"][:ARCHIVE]:
            if not validate_program(item["code"])[0]:
                raise ValueError("archive")
            out["archive"].append({"id": str(item["id"]), "kind": "program", "code": item["code"],
                                   "template": str(item["template"]), "score": float(item["score"])})
        out["failures"] = {str(k): int(v) for k, v in memory["failures"].items()}
        out["generations"] = int(memory["generations"])
        return out
    except (KeyError, TypeError, ValueError, AttributeError):
        return empty()


def weights(memory):
    credit = {}
    for name in GRAMMAR:
        n, total = memory["templates"].get(name, (0, 0.0))
        credit[name] = total / (n + SHRINK)
    raw = {name: math.exp(value / TEMPERATURE) for name, value in credit.items()}
    scale = sum(raw.values())
    spare = 1 - FLOOR * len(GRAMMAR)
    return {name: FLOOR + spare * value / scale for name, value in raw.items()}


def learn(memory, first_round, finalists, failures):
    """first_round: [(template, quality)] on shared tasks. finalists: [(candidate, quality)]."""
    out = clean(memory)
    known = [(t, q) for t, q in first_round if t in GRAMMAR]
    if known:
        centre = sum(q for _, q in known) / len(known)
        for template, quality in known:
            n, total = out["templates"].get(template, (0, 0.0))
            out["templates"][template] = [n + 1, total + quality - centre]
    pool = {hashlib.sha256(item["code"].encode()).hexdigest(): item for item in out["archive"]}
    for cand, quality in finalists:
        if cand.get("kind") == "program":
            pool[hashlib.sha256(cand["code"].encode()).hexdigest()] = {
                "id": cand["id"], "kind": "program", "code": cand["code"],
                "template": cand.get("template", "mutated"), "score": quality}
    out["archive"] = sorted(pool.values(), key=lambda item: (-item["score"], item["id"]))[:ARCHIVE]
    for failure in failures:
        key = f"{failure['origin']}:{failure['reason']}"
        out["failures"][key] = out["failures"].get(key, 0) + 1
    out["generations"] += 1
    return out
