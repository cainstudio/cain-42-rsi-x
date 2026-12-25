#!/usr/bin/env python3
"""The improver applied to itself: does a better improver of solvers also find better improvers? Exploratory (names `explore-self`).

Written before the run. One policy X steers a search for a better policy Y (search.Policies), starting from the original policy.
One look at a candidate is the mean over 6 whole searches (2 variants per seen family); every X gets 324 looks = 1,944 searches.
Y is then scored on 20 fresh variants of each of 9 groups (3 seen, 3 held-out, 3 harder) as gain over the original policy.
X = original policy; the 5 policies learned in explore-A; each of them scrambled; pure random proposals. 8 repeats, shared variants.
Question: is the mean gain of Y larger for learned X than for original X? Unit: the 5 lineages (each averaged over 8 repeats).
One run, everything kept. The policies come from an exploratory campaign, so this can suggest second-order gain, not confirm it.

    python3 -B self_application.py            writes explore-self.json
"""
import json, statistics as S, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[3]))
from campaign import FAMILIES, P, R, WORLD, Y, rng_of
from stats import interval

REPEATS, BLOCK, FRESH = 8, 2, 20


def job(args):
    label, x, repeat = args; at = [0]; name = f"explore-self/{repeat}"
    def blocks(n):
        at[0] += n
        return [[(f, f"{name}/look{i}/{j}") for f in FAMILIES for j in range(BLOCK)] for i in range(at[0] - n, at[0])]
    known = {}
    def measure(policy, tasks):
        out = []
        for block in tasks:
            for f, v in block:
                if (policy["id"], f, v) not in known:
                    known[policy["id"], f, v] = Y.quality(policy, f, v, "develop")
            out.append(S.fmean(known[policy["id"], f, v] for f, v in block))
        return out
    found = R.search(P.original(), blocks, rng_of("self", repeat), measure, x, P.RUNS, R.Policies)
    def value(policy, f, shift, i):
        v = f"{name}/fresh{i}"; best = R.search(R.solver_of([0.0] * 16), Y.supply(f, v, "exam", shift), rng_of("search", f, v, "exam"), Y.measure, policy)["best"]
        return Y.score(best, f, v, "exam", shift)
    gains = {f"{f}{'+' if s else ''}": round(S.fmean(value(found["best"], f, s, i) - value(P.original(), f, s, i) for i in range(FRESH)), 6) for f, s in WORLD}
    return {"x": label, "repeat": repeat, "looks": found["task_runs"], "steps_won": sum(r["won"] for r in found["records"]), "steps": len(found["records"]), "found": found["best"], "gains": gains}


def main():
    learned = {r["lineage"]: r["policy"] for r in json.loads((HERE / "explore-A.json").read_text())["rows"]}
    blind = P.make({**P.original()["genes"], **{f"op_{o}": float(o == "fresh") for o in P.OPERATORS}}, 0, None)
    xs = {"original": P.original(), "random proposals": blind, **{f"learned:{i}": p for i, p in learned.items()},
          **{f"scrambled:{i}": P.scrambled(p, rng_of("scoutA", "scramble", i)) for i, p in learned.items()}}
    with ProcessPoolExecutor(5) as pool:
        rows = list(pool.map(job, [(n, x, r) for r in range(REPEATS) for n, x in xs.items()]))
    score = {(r["x"], r["repeat"]): S.fmean(r["gains"].values()) for r in rows}; mean = lambda x: S.fmean(score[x, r] for r in range(REPEATS))
    result = {"gain_of_found_improver_over_original": {x: interval([score[x, r] for r in range(REPEATS)]) for x in xs},
              "learned_minus_original_by_lineage": interval([mean(f"learned:{i}") - mean("original") for i in learned]),
              "learned_minus_original_by_repeat": interval([S.fmean(score[f"learned:{i}", r] for i in learned) - score["original", r] for r in range(REPEATS)]),
              "learned_minus_scrambled_by_lineage": interval([mean(f"learned:{i}") - mean(f"scrambled:{i}") for i in learned]), "rows": rows}
    (HERE / "explore-self.json").write_text(json.dumps(result, separators=(",", ":")) + "\n")
    for k, v in result.items():
        if k != "rows":
            print(k, json.dumps(v, indent=1) if "mean" in v else "\n".join(f"  {a:18} {i['mean']:+.4f} [{i['low']:+.4f}, {i['high']:+.4f}]" for a, i in v.items()))


if __name__ == "__main__":
    main()
