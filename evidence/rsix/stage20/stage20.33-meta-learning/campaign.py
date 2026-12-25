#!/usr/bin/env python3
"""Does a lineage that improves its own search policy become a better improver? See DESIGN.md.

    python3 -B campaign.py learn --names explore --lineages 5 --generations 8 --arms learn,random --out explore.json
    python3 -B campaign.py test explore.json --variants 30 --out explore-test.json

Every search, in learning and in every arm of the test, starts from the same solver and gets the same 324 task runs.
"""
import argparse, json, math, statistics, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from improver.adaptive_improver import engine as old_engine
from improver.adaptive_improver.families import FAMILIES, rng_of, start_solver
from improver.improvement_engine.gate import GATE_V4, paired_gate
from improver.meta_improver import learn as L, policy as P, search as R, worlds as W, yields as Y


def yields(jobs):
    return [Y.quality(p, t.domain, t.name, t.split) for p, t in jobs]


def exam(new, old, salt, attempt):
    """The rule of the ledger (paired_gate.v4) on variants that no earlier step has seen."""
    rows = lambda p: [{"uid": t.uid, "domain": t.domain, "quality": Y.quality(p, t.domain, t.name, t.split)} for t in Y.suite(salt, "exam", GATE_V4["tasks_per_domain"])]
    return paired_gate(rows(new), rows(old), GATE_V4, attempt)


def random_generation(policy, variants, rng):
    """Control: 32 policies drawn at random instead of children, the same races and the same compute."""
    field = [{"policy": P.make({g: rng.random() for g in P.GENES}, policy["generation"] + 1, P.sha(policy)), "diffs": []} for _ in range(L.STAGES[0][0])]
    searches = 0
    for keep, n in L.STAGES:
        field = sorted(field, key=lambda f: -statistics.fmean(f["diffs"]) if f["diffs"] else 0.0)[:keep]
        names = variants(n); base = yields([(policy, v) for v in names]); searches += n * (len(field) + 1)
        for f in field:
            f["diffs"] += [a - b for a, b in zip(yields([(f["policy"], v) for v in names]), base)]
    best = max(field, key=lambda f: statistics.fmean(f["diffs"]) - statistics.stdev(f["diffs"]) / math.sqrt(len(f["diffs"])))
    good = statistics.fmean(best["diffs"]) - statistics.stdev(best["diffs"]) / math.sqrt(len(best["diffs"])) > 0
    return {"candidate": best["policy"] if good else None, "searches": searches, "facts": {"development_gain": round(statistics.fmean(best["diffs"]), 6)}}


def lineage(job):
    """arm: learn = keeps its knowledge about changing policies; forget = knowledge emptied before every generation; random."""
    names, number, arm, generations, knowledge = job
    policy, k, attempts, steps, searches = P.original(), knowledge or L.empty(), 0, [], 0
    for g in range(1, generations + 1):
        salt, asked = f"{names}/{number}/g{g}", [0]       # the arms of a lineage meet the same variants
        def variants(n):
            asked[0] += 1
            return Y.suite(f"{salt}|meta{asked[0]}", "dev", n // len(FAMILIES))
        rng = rng_of(names, number, "children", g)
        if arm == "random":
            out = random_generation(policy, variants, rng)
        else:
            out = L.generation(policy, L.empty() if arm == "forget" else k, variants, yields, rng)
        searches += out["searches"]; gate = None
        if out["candidate"]:
            attempts += 1; gate = exam(out["candidate"], policy, salt, attempts); searches += 2 * 3 * GATE_V4["tasks_per_domain"]
        adopted = bool(gate and gate["eligible"])
        if adopted:
            policy, attempts = out["candidate"], 0
        if arm != "random":
            k = L.after_decision(out["knowledge"], adopted)
        steps.append({"generation": g, "adopted": adopted, "policy": policy, "facts": out["facts"], "exam": gate and {x: gate[x] for x in ("mean_diff", "lower_bound", "domain_diffs", "attempt", "reason") if x in gate}})
        Y.cached.cache_clear()
    return {"lineage": number, "arm": arm, "policy": policy, "knowledge": k, "steps": steps, "searches": searches}


def run_old(learner, family, name, shift):
    return old_engine.search(start_solver(), Y.supply(family, name, "exam", shift), rng_of("search", family, name, "exam"), Y.measure, None, learner)["best"]


WORLD = [*[(f, False) for f in FAMILIES], *[(f, False) for f in W.HELD_OUT], *[(f, True) for f in FAMILIES]]


def one_variant(job):
    """All arms on one task variant. `arms`: name -> policy; results are qualities on tasks that no search used."""
    names, family, shift, i, arms = job
    name = f"{names}/test/{i}"; score = lambda s: Y.score(s, family, name, "exam", shift)
    def find(policy, runs=P.RUNS):
        return score(R.search(start_solver(), Y.supply(family, name, "exam", shift), rng_of("search", family, name, "exam"), Y.measure, policy, runs)["best"])
    out = {"start": score(start_solver()), "stage20.33 adaptive": score(run_old("adaptive", family, name, shift)), "stage20.33 frozen": score(run_old("frozen", family, name, shift)),
           "random search": score(run_old("random", family, name, shift))}
    for factor in (2, 4):
        out[f"original x{factor} compute"] = find(P.original(), factor * P.RUNS)
    seen = {}
    for arm, policy in arms.items():
        key = P.sha(policy["genes"])
        if key not in seen:
            seen[key] = find(policy)
        out[arm] = seen[key]
    Y.cached.cache_clear()
    return {"family": family, "shift": shift, "variant": i, **{a: round(q, 6) for a, q in out.items()}}


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("learn"); a.add_argument("--names", required=True); a.add_argument("--lineages", type=int, required=True); a.add_argument("--first", type=int, default=0)
    a.add_argument("--generations", type=int, required=True); a.add_argument("--arms", default="learn"); a.add_argument("--jobs", type=int, default=5); a.add_argument("--out", required=True)
    b = sub.add_parser("test"); b.add_argument("learned"); b.add_argument("--variants", type=int, required=True); b.add_argument("--jobs", type=int, default=5); b.add_argument("--out", required=True)
    args = ap.parse_args(); t = time.time()
    with ProcessPoolExecutor(args.jobs) as pool:
        if args.cmd == "learn":
            jobs = [(args.names, i, arm, args.generations, None) for i in range(args.first, args.first + args.lineages) for arm in args.arms.split(",")]
            rows, extra = list(pool.map(lineage, jobs)), {"names": args.names, "generations": args.generations}
        else:
            data = json.loads(Path(args.learned).read_text()); arms = {"original": P.original()}
            for x in data["rows"]:
                arms[f"{x['arm']}:{x['lineage']}"] = x["policy"]
                if x["arm"] == "learn":
                    arms[f"scrambled:{x['lineage']}"] = P.scrambled(x["policy"], rng_of(data["names"], "scramble", x["lineage"]))
                    for s in x["steps"][:-1]:
                        arms[f"g{s['generation']}:{x['lineage']}"] = s["policy"]
            rows, extra = list(pool.map(one_variant, [(data["names"], f, s, i, arms) for f, s in WORLD for i in range(args.variants)])), {"names": data["names"]}
    Path(args.out).write_text(json.dumps({**extra, "seconds": round(time.time() - t), "rows": rows}, separators=(",", ":")) + "\n")
    print(args.out, len(rows), "rows", round(time.time() - t), "s")


if __name__ == "__main__":
    main()
