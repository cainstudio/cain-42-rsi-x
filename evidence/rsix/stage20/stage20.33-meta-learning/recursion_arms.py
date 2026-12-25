#!/usr/bin/env python3
"""Recursion with all control arms, and three separate questions. Same machinery as recursion.py.

One generation, equal for every arm: 324 looks at candidate policies (one look = 6 whole searches), then an exam on 180 new variants
against the policy adopted last (paired_gate.v4, attempts counted). Only a policy that passes is adopted.

  arm               who steers the search        where the search starts
  recursive         the policy adopted last      the policy adopted last
  fixed             the original policy          the policy adopted last
  no inheritance    the policy adopted last      the original policy
  frozen parent     the original policy          the original policy
  scrambled         last policy, settings mixed  the policy adopted last
  random            blind proposals only         the policy adopted last

A  better at solving:   the adopted policy finds better solvers than the original from the same start with the same compute
B  better at improving: used to search for a new improver from the original start, it finds a better one than the original does
C  growing:             B rises from generation to generation, and recursive ends above fixed
A does not imply B, and B does not imply C.

Run `explore-arms`, fixed before it started: 16 lineages, 6 generations, new names. recursion.py had just given recursive minus fixed
+0.0040 [+0.0001, +0.0080] with 10 lineages, so little above 0 that it may be chance. It counts as repeated only if in this run
recursive minus fixed after generation 6 has a plain 95% interval above 0. The two runs are reported side by side, never only the better one.
The control that decides about learning is `random`: recursive must also end above it, and in B above the blind proposals.

    python3 -B recursion_arms.py run  NAME --lineages 10 --generations 5 [--jobs 5]    writes NAME.json (one run, everything kept)
    python3 -B recursion_arms.py show NAME                                             recomputes every number from NAME.json
"""
import argparse, json, statistics as S, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[3]))
from campaign import FAMILIES, P, R, WORLD, Y, rng_of
from improver.meta_improver import lineages as M
from stats import interval, interval_many, show

ARMS, BLOCK, FRESH, POWER = ("recursive", "fixed", "no inheritance", "frozen parent", "scrambled", "random"), 2, 10, 4
BLIND = P.make({**P.original()["genes"], **{f"op_{o}": float(o == "fresh") for o in P.OPERATORS}}, 0, None)


def improve(start, steer, name, rng):
    """One search for a better policy; returns the policy found and the number of whole searches."""
    at, known = [0], {}
    def blocks(n):
        at[0] += n
        return [[(f, f"{name}/look{i}/{j}") for f in FAMILIES for j in range(BLOCK)] for i in range(at[0] - n, at[0])]
    def measure(candidate, tasks):
        for block in tasks:
            for f, v in block:
                if (candidate["id"], f, v) not in known:
                    known[candidate["id"], f, v] = Y.quality(candidate, f, v, "develop")
        return [S.fmean(known[candidate["id"], f, v] for f, v in block) for block in tasks]
    out = R.search(start, blocks, rng, measure, steer, P.RUNS, R.Policies); Y.cached.cache_clear()
    return out["best"], 6 * out["task_runs"]


def lineage(args):
    names, arm, number, generations = args; name = f"{names}/{number}"; policy, attempts, steps = P.original(), 0, []
    for g in range(1, generations + 1):
        steer = {"fixed": P.original(), "frozen parent": P.original(), "random": BLIND, "scrambled": P.scrambled(policy, rng_of(name, "scramble", g))}.get(arm, policy)
        start = P.original() if arm in ("no inheritance", "frozen parent") else policy
        new, searches = improve(start, steer, f"{name}/g{g}", rng_of(name, g)); gate = None
        if new["genes"] != policy["genes"]:
            new = P.make(new["genes"], policy["generation"] + 1, P.sha(policy)); attempts += 1; gate = M.exam(new, policy, f"{name}/g{g}", attempts); Y.cached.cache_clear()
        adopted = bool(gate and gate["eligible"])
        if adopted:
            policy, attempts = new, 0
        steps.append({"generation": g, "adopted": adopted, "steer": steer["id"], "start": start["id"], "candidate": new["id"] if gate else None, "searches": searches + (M.EXAM if gate else 0),
                      "exam": gate and {k: round(gate[k], 6) if isinstance(gate[k], float) else gate[k] for k in ("mean_diff", "lower_bound", "attempt", "reason") if k in gate}, "policy": policy})
    return {"arm": arm, "lineage": number, "steps": steps}


def solving(args):
    """A: every policy of a lineage on the same fresh variant."""
    names, number, family, shift, i, policies = args; v = f"{names}/{number}/fresh{i}"
    def one(p, runs=P.RUNS):
        return Y.score(R.search(R.solver_of([0.0] * 16), Y.supply(family, v, "exam", shift), rng_of("search", family, v, "exam"), Y.measure, p, runs)["best"], family, v, "exam", shift)
    out = {k: round(one(p), 6) for k, p in policies.items()}; out.update({f"original x{f} compute": round(one(P.original(), f * P.RUNS), 6) for f in (2, 4)}); Y.cached.cache_clear()
    return out


def improving(args):
    """B: the policy searches for an improver from the original start; the value is how good its find is (6 variants per group)."""
    names, number, repeat, policy = args; name = f"{names}/{number}/power{repeat}"; found, _ = improve(P.original(), policy, name, rng_of(name)); gain = []
    for f, shift in WORLD:
        for i in range(6):
            v = f"{name}/fresh{i}"
            a, b = (Y.score(R.search(R.solver_of([0.0] * 16), Y.supply(f, v, "exam", shift), rng_of("search", f, v, "exam"), Y.measure, p)["best"], f, v, "exam", shift) for p in (found, P.original()))
            gain.append(a - b)
    Y.cached.cache_clear(); return round(S.fmean(gain), 6)


def run(a):
    path = HERE / f"{a.name}.json"
    if path.exists():
        raise SystemExit("this run exists; results are never overwritten")
    began = time.time()
    with ProcessPoolExecutor(a.jobs) as pool:
        rows = list(pool.map(lineage, [(a.name, arm, n, a.generations) for n in range(a.lineages) for arm in ARMS])); print("lineages", round(time.time() - began), "s", flush=True)
        ps = {n: {"original": P.original(), **{s["policy"]["id"]: s["policy"] for r in rows if r["lineage"] == n for s in r["steps"]}} for n in range(a.lineages)}
        a_jobs = [(a.name, n, f, s, i, ps[n]) for n in range(a.lineages) for f, s in WORLD for i in range(FRESH)]
        a_rows = [{"lineage": j[1], "family": j[2], "shift": j[3], "variant": j[4], "quality": q} for j, q in zip(a_jobs, pool.map(solving, a_jobs, chunksize=2))]; print("A", round(time.time() - began), "s", flush=True)
        steered = {n: {"original": P.original(), "blind": BLIND, **{s["policy"]["id"]: s["policy"] for r in rows if r["lineage"] == n and r["arm"] in ("recursive", "fixed") for s in r["steps"]}} for n in range(a.lineages)}
        b_jobs = [(n, k, x, p) for n in range(a.lineages) for k, p in steered[n].items() for x in range(POWER)]
        b_rows = [{"lineage": n, "policy": k, "repeat": x, "gain": g} for (n, k, x, _), g in zip(b_jobs, pool.map(improving, [(a.name, n, x, p) for n, k, x, p in b_jobs]))]
    path.write_text(json.dumps({"name": a.name, "lineages": a.lineages, "generations": a.generations, "arms": ARMS, "rows": rows, "A": a_rows, "B": b_rows}, separators=(",", ":")) + "\n"); print("done", round(time.time() - began), "s"); report(json.loads(path.read_text()))


def analyze(d):
    N, G = range(d["lineages"]), range(d["generations"]); steps = {(r["arm"], r["lineage"]): r["steps"] for r in d["rows"]}
    kind = {"seen": lambda r: r["family"] in FAMILIES and not r["shift"], "held-out": lambda r: r["family"] not in FAMILIES, "harder": lambda r: r["shift"], "all": lambda r: True}
    def value(n, key, group="all"):
        return S.fmean(r["quality"][key] - r["quality"]["original"] for r in d["A"] if r["lineage"] == n and kind[group](r))
    at = lambda arm, n, g: steps[arm, n][g]["policy"]["id"] if steps[arm, n][g]["policy"]["generation"] else "original"
    curve = {arm: [[value(n, at(arm, n, g)) for g in G] for n in N] for arm in d["arms"]}; last = d["generations"] - 1
    power = {}
    for r in d["B"]:
        power.setdefault((r["lineage"], r["policy"]), []).append(r["gain"])
    power = {k: S.fmean(v) for k, v in power.items()}; own = {arm: [[power[n, "original"]] + [power[n, at(arm, n, g)] for g in G] for n in N] for arm in ("recursive", "fixed")}
    slope = lambda ys: sum((x - (len(ys) - 1) / 2) * y for x, y in enumerate(ys)) / sum((x - (len(ys) - 1) / 2) ** 2 for x in range(len(ys)))
    out = {"A_gain_by_generation": {arm: [interval([c[g] for c in curve[arm]]) for g in G] for arm in d["arms"]},
           "A_step_by_generation": [interval([c[g] - (c[g - 1] if g else 0) for c in curve["recursive"]]) for g in G],
           "A_final_by_group": {t: {arm: interval([value(n, at(arm, n, last), t) for n in N]) for arm in d["arms"]} for t in kind},
           "A_compute": {f"original x{f} compute": interval([value(n, f"original x{f} compute") for n in N]) for f in (2, 4)},
           "recursive_minus_control_final": {arm: interval_many([a[-1] - b[-1] for a, b in zip(curve["recursive"], curve[arm])], len(d["arms"]) - 1) for arm in d["arms"] if arm != "recursive"},
           "recursive_minus_compute": {f"x{f}": interval([c[-1] - value(n, f"original x{f} compute") for n, c in zip(N, curve["recursive"])]) for f in (2, 4)},
           "B_power_by_generation": {arm: [interval([c[g] for c in own[arm]]) for g in range(d["generations"] + 1)] for arm in own},
           "B_final_minus_original": {arm: interval([c[-1] - c[0] for c in own[arm]]) for arm in own}, "B_recursive_final_minus_blind": interval([c[-1] - power[n, "blind"] for n, c in zip(N, own["recursive"])]),
           "C_slope_of_power": interval([slope(c) for c in own["recursive"]]), "C_power_final_minus_generation_1": interval([c[-1] - c[1] for c in own["recursive"]]),
           "leave_one_out_recursive_minus_fixed": [round(S.fmean(a[-1] - b[-1] for i, (a, b) in enumerate(zip(curve["recursive"], curve["fixed"])) if i != k), 6) for k in N],
           "adoptions": {arm: [sum(s["adopted"] for s in steps[arm, n]) for n in N] for arm in d["arms"]}, "exams": {arm: sum(s["exam"] is not None for n in N for s in steps[arm, n]) for arm in d["arms"]},
           "adopted_by_generation": {arm: [sum(steps[arm, n][g]["adopted"] for n in N) for g in G] for arm in d["arms"]},
           "searches_per_lineage": {arm: round(S.fmean(sum(s["searches"] for s in steps[arm, n]) for n in N)) for arm in d["arms"]}}
    out["A_gain_per_million_task_runs"] = {arm: round(S.fmean(c[-1] for c in curve[arm]) / (out["searches_per_lineage"][arm] * P.RUNS / 1e6), 5) for arm in d["arms"]}
    return out


def report(d):
    r = analyze(d); line = lambda name, xs: print(f"  {name:16}", "  ".join(show(x) for x in xs))
    print("A, gain over the original after each generation"); [line(k, v) for k, v in r["A_gain_by_generation"].items()]; line("recursive steps", r["A_step_by_generation"])
    print("A, last generation by group"); [print(f"  {t}:", {k: show(v) for k, v in g.items()}) for t, g in r["A_final_by_group"].items()]
    for key in ("A_compute", "recursive_minus_control_final", "recursive_minus_compute"):
        print(key, {k: show(v) for k, v in r[key].items()})
    print("B, value of the successor each generation finds from the original start (first: original)"); [line(k, v) for k, v in r["B_power_by_generation"].items()]
    print("B, last minus original", {k: show(v) for k, v in r["B_final_minus_original"].items()}, "| minus blind", show(r["B_recursive_final_minus_blind"]))
    print("C, slope per generation", show(r["C_slope_of_power"]), "| last minus generation 1", show(r["C_power_final_minus_generation_1"]))
    for key in ("leave_one_out_recursive_minus_fixed", "adoptions", "exams", "adopted_by_generation", "searches_per_lineage", "A_gain_per_million_task_runs"):
        print(key, r[key])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("run"); s.add_argument("name"); s.add_argument("--lineages", type=int, required=True); s.add_argument("--generations", type=int, required=True); s.add_argument("--jobs", type=int, default=5)
    sub.add_parser("show").add_argument("name"); a = ap.parse_args()
    run(a) if a.cmd == "run" else report(json.loads((HERE / f"{a.name}.json").read_text()))
