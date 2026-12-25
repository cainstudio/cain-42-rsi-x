#!/usr/bin/env python3
"""The recursive loop: in every generation the present improver searches for its own successor. Exploratory (names `explore-recursion`).

Written before the run. Two arms with the same start, task variants, random streams, compute and exam rule:
  recursive   the improver adopted last steers the search for the next one
  fixed       the original improver steers every search (its successors are adopted too, but never steer)
Both begin with the original policy. One generation: 324 looks at candidate policies, a look being the mean over 6 whole searches;
the best is examined on 180 new variants against the present policy (rule paired_gate.v4, attempts counted), adopted only if it passes.
10 lineages, 6 generations. After every generation the present policy of each arm is scored on the same 10 fresh variants of each of
9 groups (3 seen, 3 held-out, 3 harder). Everything before generation 2 is equal in both arms by construction.
Question 1 (does the improver keep improving?): score after generation 6 minus the original, by lineage, recursive arm.
Question 2 (does recursion help?): recursive minus fixed after generation 6, by lineage. Needs an interval above 0.
One run, everything kept. No claim beyond "suggests" can follow from it.

    python3 -B recursion.py            writes explore-recursion.json
"""
import json, statistics as S, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[3]))
from campaign import FAMILIES, P, R, WORLD, Y, rng_of
from improver.meta_improver import lineages as M
from stats import interval, show

LINEAGES, GENERATIONS, BLOCK, FRESH = 10, 6, 2, 10


def lineage(args):
    arm, number = args; name = f"explore-recursion/{number}"; policy, attempts, steps = P.original(), 0, []
    for g in range(1, GENERATIONS + 1):
        at, known = [0], {}
        def blocks(n):
            at[0] += n
            return [[(f, f"{name}/g{g}/look{i}/{j}") for f in FAMILIES for j in range(BLOCK)] for i in range(at[0] - n, at[0])]
        def measure(candidate, tasks):
            out = []
            for block in tasks:
                for f, v in block:
                    if (candidate["id"], f, v) not in known:
                        known[candidate["id"], f, v] = Y.quality(candidate, f, v, "develop")
                out.append(S.fmean(known[candidate["id"], f, v] for f, v in block))
            return out
        steer = policy if arm == "recursive" else P.original()
        out = R.search(policy, blocks, rng_of(name, g), measure, steer, P.RUNS, R.Policies); new, gate = out["best"], None
        if new["id"] != policy["id"]:
            new = P.make(new["genes"], policy["generation"] + 1, P.sha(policy)); attempts += 1; gate = M.exam(new, policy, f"{name}/g{g}", attempts)
        adopted = bool(gate and gate["eligible"])
        if adopted:
            policy, attempts = new, 0
        Y.cached.cache_clear()
        steps.append({"generation": g, "adopted": adopted, "steered_by": steer["id"], "exam_difference": gate and round(gate["mean_diff"], 6), "searches": 6 * out["task_runs"] + (M.EXAM if gate else 0), "policy": policy})
    return {"arm": arm, "lineage": number, "steps": steps}


def score(args):
    number, family, shift, i, policies = args; v = f"explore-recursion/{number}/fresh{i}"
    def one(p):
        return Y.score(R.search(R.solver_of([0.0] * 16), Y.supply(family, v, "exam", shift), rng_of("search", family, v, "exam"), Y.measure, p)["best"], family, v, "exam", shift)
    out = {k: one(p) for k, p in policies.items()}; Y.cached.cache_clear(); return out


def main():
    with ProcessPoolExecutor(5) as pool:
        rows = list(pool.map(lineage, [(arm, i) for i in range(LINEAGES) for arm in ("recursive", "fixed")]))
        by = {(r["arm"], r["lineage"]): r["steps"] for r in rows}; curves = {"recursive": [], "fixed": []}; groups = {}
        jobs = []
        for n in range(LINEAGES):
            ps = {"original": P.original(), **{s["policy"]["id"]: s["policy"] for arm in curves for s in by[arm, n]}}
            jobs += [(n, f, shift, i, ps) for f, shift in WORLD for i in range(FRESH)]
        scores = list(pool.map(score, jobs, chunksize=2))
    for arm in curves:
        for n in range(LINEAGES):
            mine = [(j, s) for j, s in zip(jobs, scores) if j[0] == n]
            curves[arm].append([round(S.fmean(s[step["policy"]["id"]] - s["original"] for _, s in mine), 6) for step in by[arm, n]])
            for title, chosen in (("seen", lambda j: j[1] in FAMILIES and not j[2]), ("held-out", lambda j: j[1] not in FAMILIES), ("harder", lambda j: j[2])):
                groups.setdefault(title, {}).setdefault(arm, []).append(round(S.fmean(s[by[arm, n][-1]["policy"]["id"]] - s["original"] for j, s in mine if chosen(j)), 6))
    last = {a: [c[-1] for c in curves[a]] for a in curves}
    result = {"gain_over_original_after_each_generation": {a: [interval([c[g] for c in curves[a]]) for g in range(GENERATIONS)] for a in curves},
              "step_from_one_generation_to_the_next": {a: [interval([c[g] - (c[g - 1] if g else 0) for c in curves[a]]) for g in range(GENERATIONS)] for a in curves},
              "recursive_minus_fixed": [interval([a[g] - b[g] for a, b in zip(curves["recursive"], curves["fixed"])]) for g in range(GENERATIONS)],
              "final_by_group": {t: {**{a: interval(x) for a, x in g.items()}, "recursive minus fixed": interval([a - b for a, b in zip(g["recursive"], g["fixed"])])} for t, g in groups.items()},
              "adoptions": {a: [sum(s["adopted"] for s in by[a, n]) for n in range(LINEAGES)] for a in curves}, "curves": curves, "rows": rows}
    (HERE / "explore-recursion.json").write_text(json.dumps(result, separators=(",", ":")) + "\n")
    for a in curves:
        print(a, "adoptions", result["adoptions"][a])
        for g in range(GENERATIONS):
            print(f"  after generation {g + 1}: {show(result['gain_over_original_after_each_generation'][a][g])}   step {show(result['step_from_one_generation_to_the_next'][a][g])}")
    print("recursive minus fixed:", [show(i) for i in result["recursive_minus_fixed"]])
    for t, g in result["final_by_group"].items():
        print(" ", t, {a: show(i) for a, i in g.items()})


if __name__ == "__main__":
    main()
