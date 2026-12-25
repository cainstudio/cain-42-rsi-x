#!/usr/bin/env python3
"""Can the improver build better search moves than its authors listed? Exploratory (names `explore-operators`).

Written before the run. Three arms, equal in everything but what the learner may change; every search is steered by the original policy:
  settings    the 18 known settings
  operators   the same 18 and three made operators of nine numbers each (improver/operator_language)
  blind       like operators, but candidates are drawn blindly around the start
All start as the original policy, bit for bit the same search. 10 lineages, 4 generations: 324 looks of 6 whole searches, then the exam
paired_gate.v4 on 180 new variants. The last policy of each arm is scored on 20 fresh variants of each of 9 groups, the same for all arms.
Question: operators minus settings on the held-out families, by lineage, 95% interval above 0? Second: operators minus blind.
One run, everything kept. It can suggest, not confirm.

    python3 -B operators.py [run|show]        writes explore-operators.json
"""
import json, statistics as S, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[3]))
from campaign import FAMILIES, P, R, WORLD, Y, rng_of
from improver import operator_language as O
from improver.improvement_engine.gate import GATE_V4, paired_gate
from recursion_arms import BLIND
from stats import interval, show

NAME, LINEAGES, GENERATIONS, BLOCK, FRESH, ARMS = "explore-operators", 10, 4, 2, 20, ("settings", "operators", "blind")


def value(policy, family, v, split="develop", shift=False):
    kind = O.search if policy["schema"] == O.SCHEMA else R.search
    return Y.score(kind(R.solver_of([0.0] * 16), Y.supply(family, v, split, shift), rng_of("search", family, v, split), Y.measure, policy)["best"], family, v, split, shift)


def lineage(args):
    arm, number = args; space, make, sha, policy = (R.Policies, P.make, P.sha, P.original()) if arm == "settings" else (O.Space, O.make, O.sha, O.original()); attempts, steps = 0, []
    for g in range(1, GENERATIONS + 1):
        name, at, known = f"{NAME}/{number}/g{g}", [0], {}
        def blocks(n):
            at[0] += n; return [[(f, f"{name}/look{i}/{j}") for f in FAMILIES for j in range(BLOCK)] for i in range(at[0] - n, at[0])]
        def measure(candidate, tasks):
            for block in tasks:
                for f, v in block:
                    if (candidate["id"], f, v) not in known: known[candidate["id"], f, v] = value(candidate, f, v)
            return [S.fmean(known[candidate["id"], f, v] for f, v in block) for block in tasks]
        out = R.search(policy, blocks, rng_of(name, arm), measure, BLIND if arm == "blind" else P.original(), P.RUNS, space); new, gate = out["best"], None; Y.cached.cache_clear()
        if new["genes"] != policy["genes"]:
            new = make(new["genes"], policy["generation"] + 1, sha(policy)); attempts += 1
            rows = lambda p: [{"uid": t.uid, "domain": t.domain, "quality": value(p, t.domain, t.name, t.split)} for t in Y.suite(name, "exam", GATE_V4["tasks_per_domain"])]
            gate = paired_gate(rows(new), rows(policy), GATE_V4, attempts); Y.cached.cache_clear()
        if gate and gate["eligible"]: policy, attempts = new, 0
        steps.append({"generation": g, "adopted": bool(gate and gate["eligible"]), "exam_difference": gate and round(gate["mean_diff"], 6), "looks": out["task_runs"], "policy": policy})
    return {"arm": arm, "lineage": number, "steps": steps}


def test(args):
    number, f, shift, i, policies = args; v = f"{NAME}/{number}/fresh{i}"; out = {k: round(value(p, f, v, "exam", shift), 6) for k, p in policies.items()}; Y.cached.cache_clear()
    return {"lineage": number, "family": f, "shift": shift, "variant": i, "quality": out}


def report(d):
    kinds = {"held-out": lambda r: r["family"] not in FAMILIES, "seen": lambda r: r["family"] in FAMILIES and not r["shift"], "harder": lambda r: r["shift"]}
    for title, chosen in kinds.items():
        m = {a: [S.fmean(r["quality"][a] - r["quality"]["original"] for r in d["test"] if r["lineage"] == n and chosen(r)) for n in range(LINEAGES)] for a in ARMS}
        print(f"{title:9}", "  ".join(f"{a} {show(interval(x))}" for a, x in m.items())); print("          operators minus settings", show(interval([a - b for a, b in zip(m["operators"], m["settings"])])), " minus blind", show(interval([a - b for a, b in zip(m["operators"], m["blind"])])))
    for a in ARMS:
        last = [r["steps"][-1]["policy"] for r in d["rows"] if r["arm"] == a]; print(f"{a:9} adoptions", [sum(s["adopted"] for s in r["steps"]) for r in d["rows"] if r["arm"] == a], *(["shares of made operators", [round(sum(p["genes"][f"made{k}_share"] for k in range(O.MADE)), 2) for p in last]] if a != "settings" else []))


if __name__ == "__main__":
    path = HERE / f"{NAME}.json"
    if sys.argv[1:] == ["show"]:
        report(json.loads(path.read_text())); raise SystemExit
    if path.exists(): raise SystemExit("this run exists; results are never overwritten")
    with ProcessPoolExecutor(5) as pool:
        rows = list(pool.map(lineage, [(a, n) for n in range(LINEAGES) for a in ARMS])); last = {(r["arm"], r["lineage"]): r["steps"][-1]["policy"] for r in rows}
        tests = list(pool.map(test, [(n, f, s, i, {"original": P.original(), **{a: last[a, n] for a in ARMS}}) for n in range(LINEAGES) for f, s in WORLD for i in range(FRESH)], chunksize=2))
    path.write_text(json.dumps({"rows": rows, "test": tests}, separators=(",", ":")) + "\n"); report(json.loads(path.read_text()))
