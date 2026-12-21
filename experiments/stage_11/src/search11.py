"""Stage 11 generational search.

One lineage = G generations. Each generation:
  1. weakness discovery  - the incumbent is profiled on this generation's dev suite: regret per domain
                           and a failure decomposition (coverage failure = best arm never pulled;
                           identification failure = pulled but not chosen).
  2. hypothesis          - generated from that profile: (weak domain, dominant failure mode) ->
                           which part of the program to change (S = allocation, F = final choice).
                           Recorded, then checked: did candidates built under it improve the weak domain?
  3. candidates          - K programs: mutations of the inherited elite pool (point, subtree, grow, hoist,
                           crossover, library-leaf insertion), biased by the hypothesis.
  4. dev fitness         - mean normalized quality on the dev suite (CRN; same runs for every candidate).
  5. retain/reject gate  - the dev-best candidate vs the incumbent on a FRESH validation suite, paired
                           by run: retained only if the one-sided bootstrap lower bound of the mean paired
                           difference is > 0 (alpha preregistered).
  6. library learning    - subtrees shared by >= 2 distinct top programs become named primitives
                           ("L<g>_<k>") inherited by later generations: new primitives are machine-invented.
  7. checkpoint          - state + records, hash-chained; a restarted process resumes from it and
                           reproduces the same lineage.

Arms (configs) switch individual components off for ablations; compute is identical by construction.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import random
from pathlib import Path
from typing import Any, Dict, List

import core11 as C

FEAT_W = {"m": 3, "p": 2, "w": 1, "t": 2, "r": 1, "B": 1, "n": 1, "u": 1, "ts": 1, "sd": 2}


# ----------------------------------------------------------------------------- random trees
def rand_leaf(rng, lib):
    x = rng.random()
    if lib and x < 0.15:
        return ("L", rng.choice(sorted(lib)))
    if x < 0.35:
        return ("c", round(rng.choice([rng.uniform(0, 2), rng.uniform(0, 0.3), rng.choice([0.5, 1.0, 2.0])]), 4))
    feats = [f for f, w in FEAT_W.items() for _ in range(w)]
    return ("f", rng.choice(feats))


def rand_tree(rng, d, lib):
    if d <= 1 or rng.random() < 0.3:
        return rand_leaf(rng, lib)
    op = rng.choice(C.OPS)
    return tuple([op] + [rand_tree(rng, d - 1, lib) for _ in range(C.ARITY[op])])


def paths(e, pre=()):
    yield pre
    if e[0] not in ("c", "f", "L"):
        for i, x in enumerate(e[1:], 1):
            yield from paths(x, pre + (i,))


def get(e, p):
    for i in p:
        e = e[i]
    return e


def put(e, p, v):
    if not p:
        return v
    lst = list(e)
    lst[p[0]] = put(e[p[0]], p[1:], v)
    return tuple(lst)


def mutate_expr(e, rng, lib, donors):
    ps = list(paths(e))
    p = rng.choice(ps)
    node = get(e, p)
    op = rng.choice(["point", "subtree", "grow", "hoist", "cross", "libleaf"])
    if op == "point":
        if node[0] == "c":
            v = node[1] * (2 ** rng.gauss(0, 0.7)) if node[1] else rng.uniform(0, 1)
            new = ("c", round(v, 4))
        elif node[0] == "f":
            new = rand_leaf(rng, {})
        elif node[0] == "L":
            new = ("L", rng.choice(sorted(lib))) if lib else rand_leaf(rng, {})
        else:
            same = [o for o in C.OPS if C.ARITY[o] == C.ARITY[node[0]]]
            new = tuple([rng.choice(same)] + list(node[1:]))
    elif op == "subtree":
        new = rand_tree(rng, rng.randint(1, 3), lib)
    elif op == "grow":
        o = rng.choice(C.BINARY)
        other = rand_tree(rng, 2, lib)
        new = (o, node, other) if rng.random() < 0.5 else (o, other, node)
    elif op == "hoist":
        new = rng.choice(node[1:]) if node[0] not in ("c", "f", "L") else rand_leaf(rng, lib)
    elif op == "cross" and donors:
        d = rng.choice(donors)
        new = get(d, rng.choice(list(paths(d))))
    else:  # libleaf (or cross without donors)
        new = ("L", rng.choice(sorted(lib))) if lib else rand_tree(rng, 2, lib)
    out = put(e, p, new)
    if C.size(out) > C.MAX_NODES or C.depth(out) > C.MAX_DEPTH:
        return e, "rejected_size"
    return out, op


def lib_closure(prog_exprs, lib):
    """Library definitions a program needs (transitively), so each program is self-contained."""
    need, stack = {}, list(prog_exprs)
    while stack:
        e = stack.pop()
        if e[0] == "L":
            if e[1] not in need:
                need[e[1]] = lib[e[1]]
                stack.append(lib[e[1]])
        elif e[0] not in ("c", "f"):
            stack.extend(e[1:])
    return need


def make_prog(S, F, lib, origin, parent):
    p = {"kind": "dsl", "S": S, "F": F, "origin": origin, "parent": parent}
    p["lib_used"] = lib_closure([S, F], lib)
    p["id"] = C.program_id(p)
    return p


# ----------------------------------------------------------------------------- weakness + hypotheses
def profile(rows):
    by = {}
    for dom, uid, s, v, d in rows:
        b = by.setdefault(dom, {"n": 0, "regret": 0.0, "coverage_fail": 0, "ident_fail": 0})
        b["n"] += 1
        b["regret"] += 1 - v
        b["coverage_fail"] += d["coverage_fail"]
        b["ident_fail"] += d["ident_fail"]
    return {k: {"mean_regret": b["regret"] / b["n"], "coverage_fail_rate": b["coverage_fail"] / b["n"],
                "ident_fail_rate": b["ident_fail"] / b["n"], "n": b["n"]} for k, b in sorted(by.items())}


def hypothesis(prof):
    weak = max(prof, key=lambda d: prof[d]["mean_regret"])
    w = prof[weak]
    mode = "coverage" if w["coverage_fail_rate"] >= w["ident_fail_rate"] else "identification"
    target = "S" if mode == "coverage" else "F"
    return {"weak_domain": weak, "failure_mode": mode, "edit_target": target,
            "statement": f"In {weak}, regret {w['mean_regret']:.3f} is driven mainly by {mode} failures "
                         f"(coverage {w['coverage_fail_rate']:.2f}, identification {w['ident_fail_rate']:.2f}); "
                         f"editing {'the allocation rule S' if target == 'S' else 'the final-choice rule F'} should reduce it."}


def domain_mean(rows, dom):
    v = [r[3] for r in rows if r[0] == dom]
    return sum(v) / len(v)


# ----------------------------------------------------------------------------- statistics
def paired_lower_bound(diffs, alpha, n_boot, seed):
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return means[int(alpha * n_boot)]


# ----------------------------------------------------------------------------- lineage
ARMS = {
    "S11":       {"library": True,  "targeting": True,  "gate": "stat",  "proposal": "mutate"},
    "NOLIB":     {"library": False, "targeting": True,  "gate": "stat",  "proposal": "mutate"},
    "NOTARGET":  {"library": True,  "targeting": False, "gate": "stat",  "proposal": "mutate"},
    "NOGATE":    {"library": True,  "targeting": True,  "gate": "naive", "proposal": "mutate"},
    "RAND":      {"library": False, "targeting": False, "gate": "stat",  "proposal": "random"},
}


def _h(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def _jsonable(prog):
    q = dict(prog)
    q["S"], q["F"] = C.canon(prog["S"]), C.canon(prog["F"])
    q["lib_used"] = {k: C.canon(v) for k, v in prog.get("lib_used", {}).items()}
    return q


def _from_jsonable(q):
    p = dict(q)
    p["S"], p["F"] = C.from_json(q["S"]), C.from_json(q["F"])
    p["lib_used"] = {k: C.from_json(v) for k, v in q.get("lib_used", {}).items()}
    return p


def run_generation(cfg, arm, rep, gen, state):
    A = ARMS[arm]
    rng = random.Random(C._seed_int("gen", cfg["search_salt"], arm, rep, gen))
    lib = {k: C.from_json(v) for k, v in state["library"].items()}
    inc = _from_jsonable(state["incumbent"])
    elites = [_from_jsonable(e) for e in state["elites"]]
    dev = C.suite(f"{cfg['search_salt']}|{arm}|{rep}|g{gen}", "dev", C.ORIG_DOMAINS, cfg["dev_per_domain"], cfg["budget"])
    val = C.suite(f"{cfg['search_salt']}|{arm}|{rep}|g{gen}", "val", C.ORIG_DOMAINS, cfg["val_per_domain"], cfg["budget"])
    seeds = cfg["dev_seeds"]
    comp = {"dev_candidate_evals": 0, "dev_runs": 0, "val_runs": 0, "oracle_calls": 0}

    inc_dev = C.evaluate(inc, dev, seeds, with_diag=True)
    comp["dev_runs"] += inc_dev["n_runs"]; comp["oracle_calls"] += inc_dev["oracle_calls"]
    prof = profile(inc_dev["rows"])
    hyp = hypothesis(prof) if A["targeting"] else {"note": "targeting disabled (ablation)"}

    donors = [e["S"] for e in elites] + [e["F"] for e in elites]
    cands, seen = [], {inc["id"]}
    tries = 0
    while len(cands) < cfg["K"] and tries < cfg["K"] * 20:
        tries += 1
        parent = max(rng.sample(elites, min(3, len(elites))), key=lambda e: e["_fit"]) if elites else inc
        if A["proposal"] == "random":
            S = C.from_json(C.canon(rand_tree(rng, rng.randint(2, 5), {})))
            F = ("f", "m") if rng.random() < 0.5 else rand_tree(rng, 3, {})
            origin = "random"
        else:
            if A["targeting"]:
                target = hyp["edit_target"] if rng.random() < cfg["target_bias"] else ("F" if hyp["edit_target"] == "S" else "S")
            else:
                target = "S" if rng.random() < 0.5 else "F"
            S, F = parent["S"], parent["F"]
            if target == "S":
                S, origin = mutate_expr(S, rng, lib, donors)
            else:
                F, origin = mutate_expr(F, rng, lib, donors)
            if origin == "rejected_size":
                continue
            origin = f"{target}:{origin}"
        p = make_prog(S, F, lib, origin, parent["id"])
        if p["id"] in seen:
            continue
        seen.add(p["id"])
        cands.append(p)

    recs = []
    for p in cands:
        ev = C.evaluate(p, dev, seeds, with_diag=A["targeting"])
        comp["dev_candidate_evals"] += 1; comp["dev_runs"] += ev["n_runs"]; comp["oracle_calls"] += ev["oracle_calls"]
        p["_fit"] = ev["mean"]
        r = {"id": p["id"], "origin": p["origin"], "parent": p["parent"], "dev": ev["mean"], "size_S": C.size(p["S"]), "size_F": C.size(p["F"]),
             "uses_library": bool(p["lib_used"])}
        if A["targeting"]:
            r["weak_domain_dev"] = domain_mean(ev["rows"], hyp["weak_domain"])
        recs.append(r)
    inc["_fit"] = inc_dev["mean"]

    # hypothesis check: candidates built under the hypothesis vs the others, on the weak domain
    hyp_check = None
    if A["targeting"]:
        base_w = domain_mean(inc_dev["rows"], hyp["weak_domain"])
        on = [r["weak_domain_dev"] - base_w for r in recs if r["origin"].startswith(hyp["edit_target"] + ":")]
        off = [r["weak_domain_dev"] - base_w for r in recs if not r["origin"].startswith(hyp["edit_target"] + ":")]
        hyp_check = {"incumbent_weak_domain_dev": base_w, "n_on": len(on), "n_off": len(off),
                     "mean_gain_on": sum(on) / len(on) if on else None, "mean_gain_off": sum(off) / len(off) if off else None,
                     "frac_on_improving": sum(1 for x in on if x > 0) / len(on) if on else None}

    best = max(cands, key=lambda p: p["_fit"])
    # gate
    vi = C.evaluate(inc, val, cfg["val_seeds"]); vb = C.evaluate(best, val, cfg["val_seeds"])
    comp["val_runs"] += vi["n_runs"] + vb["n_runs"]; comp["oracle_calls"] += vi["oracle_calls"] + vb["oracle_calls"]
    diffs = [b - a for a, b in zip(vi["scores"], vb["scores"])]
    mean_d = sum(diffs) / len(diffs)
    lb = paired_lower_bound(diffs, cfg["alpha"], cfg["n_boot"], C._seed_int("boot", arm, rep, gen))
    if A["gate"] == "stat":
        retain = lb > 0
    else:
        retain = vb["mean"] > vi["mean"]
    gate = {"candidate": best["id"], "dev_best": best["_fit"], "dev_incumbent": inc["_fit"], "val_incumbent": vi["mean"], "val_candidate": vb["mean"],
            "mean_paired_diff": mean_d, "lower_bound": lb, "rule": A["gate"], "retained": retain, "n_pairs": len(diffs)}
    new_inc = best if retain else inc

    # elites (inherited as next generation's parents): top-E of this generation's candidates + incumbent, all on THIS dev suite
    pool = {p["id"]: p for p in cands}
    pool[inc["id"]] = inc
    ranked = sorted(pool.values(), key=lambda p: -p["_fit"])
    new_elites = ranked[:cfg["E"]]
    if new_inc["id"] not in {e["id"] for e in new_elites}:
        new_elites = [new_inc] + new_elites[:-1]

    # library learning
    added = {}
    if A["library"]:
        top = ranked[:cfg["lib_top"]]
        counts = {}
        for p in top:
            subs = set()
            for e in (p["S"], p["F"]):
                for pa in paths(e):
                    s = get(e, pa)
                    if 3 <= C.size(s) <= 9 and "('f'" in repr(s):
                        subs.add(json.dumps(C.canon(s)))
            for s in subs:
                counts[s] = counts.get(s, 0) + 1
        known = {json.dumps(C.canon(v)) for v in lib.values()}
        shared = sorted((s for s, c in counts.items() if c >= 2 and s not in known), key=lambda s: (-counts[s], len(s), s))
        for k, s in enumerate(shared[:cfg["lib_add"]]):
            name = f"L{gen}_{k}"
            lib[name] = C.from_json(json.loads(s))
            added[name] = {"expr": C.to_str(lib[name]), "shared_by": counts[s]}

    for p in new_elites:
        p.setdefault("_fit", 0.0)
    new_state = {"incumbent": _jsonable({k: v for k, v in new_inc.items() if k != "_fit"}),
                 "elites": [dict(_jsonable({k: v for k, v in e.items() if k != "_fit"}), _fit=e["_fit"]) for e in new_elites],
                 "library": {k: C.canon(v) for k, v in lib.items()}}
    record = {"generation": gen, "profile": prof, "hypothesis": hyp, "hypothesis_check": hyp_check, "gate": gate,
              "library_added": added, "library_size": len(lib), "candidates": recs, "compute": comp,
              "incumbent_after": {"id": new_inc["id"], "S": C.to_str(new_inc["S"]), "F": C.to_str(new_inc["F"]),
                                  "lib_used": sorted(new_inc.get("lib_used", {}))}}
    return new_state, record


def initial_state(cfg):
    seed = C.SEED_PROGRAMS[cfg["start_program"]]
    s = _jsonable(seed)
    return {"incumbent": s, "elites": [dict(s, _fit=0.0)], "library": {}}


def run_lineage(cfg, arm, rep, outdir: Path, kill_after_gen=None):
    """Resumable: generation g is skipped if its checkpoint exists and chains correctly."""
    d = outdir / arm / f"rep{rep}"
    d.mkdir(parents=True, exist_ok=True)
    state, prev = initial_state(cfg), "GENESIS:" + _h(cfg)
    for g in range(cfg["G"]):
        ck = d / f"G{g}.json"
        if ck.exists():
            c = json.loads(ck.read_text())
            body = {k: v for k, v in c.items() if k != "hash"}
            if c["prev_hash"] != prev or _h(body) != c["hash"]:
                raise SystemExit(f"checkpoint chain broken at {ck}")
            state, prev = c["state"], c["hash"]
            continue
        state, rec = run_generation(cfg, arm, rep, g, state)
        body = {"arm": arm, "rep": rep, "generation": g, "prev_hash": prev, "state": state, "record": rec}
        body["hash"] = _h(body)
        tmp = ck.with_suffix(".tmp")
        tmp.write_text(json.dumps(body, sort_keys=True))
        os.replace(tmp, ck)
        prev = body["hash"]
        if kill_after_gen is not None and g == kill_after_gen:
            os.kill(os.getpid(), 9)
    final = {"arm": arm, "rep": rep, "final_hash": prev, "incumbent": state["incumbent"], "library": state["library"]}
    (d / "FINAL.json").write_text(json.dumps(final, sort_keys=True, indent=1))
    return final
