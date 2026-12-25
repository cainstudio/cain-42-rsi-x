#!/usr/bin/env python3
"""Generations 2 and 3 of the trial run, measured again. The rules below were written before this program was run.

A. The same policies on fresh variants (names `explore-recheck`): 300 variants per seen family, 100 per held-out family and per
   family with harder tasks. Compared task variant by task variant with the original policy, equal compute, 95% intervals.
   G3 "holds" if its interval on the seen families lies above 0. G2 "was a chance find" if its interval includes or lies below 0.
B. The step that produced them, repeated 15 times each from the same parent and knowledge with new random streams and new
   variants: development gain against the gain on 60 fresh variants per family. The difference is the price of choosing the best child.
One run, all results kept. It re-uses the policies of an exploratory run, so it is a check of that run, not a confirmation of RSI.

    python3 -B reexamine_trial.py > /dev/null      (writes trial/reexamined.json)
"""
import gzip, json, statistics, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[3]))
from campaign import FAMILIES, L, P, W, Y, one_variant, rng_of
from stats import interval

OLD_STAGES = ((24, 6), (8, 12), (3, 24))


def again(job):
    which, i, parent, knowledge = job
    name, asked = f"explore-recheck-{which}/{i}", [0]
    def variants(n):
        asked[0] += 1
        return Y.suite(f"{name}|meta{asked[0]}", "dev", n // len(FAMILIES))
    yields = lambda jobs: [Y.quality(p, t.domain, t.name, t.split) for p, t in jobs]
    out = L.generation(parent, knowledge, variants, yields, rng_of(name), L.Style(stages=OLD_STAGES, kinds=("few", "many", "onward", "away")))
    row = {"step": which, "repeat": i, "found": out["candidate"] is not None, "development_gain": out["facts"]["development_gain"]}
    if out["candidate"]:
        tasks = Y.suite(name, "exam", 60)
        row["fresh_gain"] = round(statistics.fmean(a - b for a, b in zip(yields([(out["candidate"], t) for t in tasks]), yields([(parent, t) for t in tasks]))), 6)
    Y.cached.cache_clear()
    return row


def main():
    export = json.loads(gzip.decompress((HERE / "trial/ledger.json.gz").read_bytes()))
    policies = json.loads((HERE / "trial/policies.json").read_text())     # found again by verification/replay_meta.py
    arms = {"original": P.original(), "G2 (refused)": policies["G2"], "G3 (adopted)": policies["G3"], "G5 (refused)": policies["G5"]}
    world = [*[(f, False, 300) for f in FAMILIES], *[(f, False, 100) for f in W.HELD_OUT], *[(f, True, 100) for f in FAMILIES]]
    memory = {}
    for a in export["adoptions"]:
        p = json.loads(a["proposal_json"])
        if p["kind"] == "SEARCH_MEMORY":
            old = p["candidate"]     # the trial did not know the kind `trend`; it gets an empty count and is not used
            memory[p["generation"]] = {**old, "kinds": {**old["kinds"], "trend": [0, 0.0]}}
    steps = [(f"g{g}", i, P.original(), memory[g - 1]) for g in (2, 3) for i in range(15)]
    with ProcessPoolExecutor(5) as pool:
        rows = list(pool.map(one_variant, [("explore-recheck", f, s, i, arms) for f, s, n in world for i in range(n)], chunksize=4))
        repeats = list(pool.map(again, steps))
    result = {"measured_again": {}, "repeated_steps": {}, "rows": rows, "repeats": repeats}
    for title, chosen in (("seen families", lambda r: r["family"] in FAMILIES and not r["shift"]), ("held-out families", lambda r: r["family"] in W.HELD_OUT), ("harder tasks", lambda r: r["shift"])):
        rs = [r for r in rows if chosen(r)]
        result["measured_again"][title] = {a: interval([r[a] - r["original"] for r in rs]) for a in rs[0] if a not in ("family", "shift", "variant", "original")}
    for g in ("g2", "g3"):
        rs = [r for r in repeats if r["step"] == g and r["found"]]
        result["repeated_steps"][g] = {"repeats": 15, "found": len(rs), "development_gain": interval([r["development_gain"] for r in rs]), "fresh_gain": interval([r["fresh_gain"] for r in rs]),
                                       "too_good_by": interval([r["development_gain"] - r["fresh_gain"] for r in rs])}
    (HERE / "trial/reexamined.json").write_text(json.dumps(result, separators=(",", ":")) + "\n")
    print(json.dumps({k: result[k] for k in ("measured_again", "repeated_steps")}, indent=1))


if __name__ == "__main__":
    main()
