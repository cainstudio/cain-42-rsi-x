#!/usr/bin/env python3
"""Is the fast player the same as the original one? Exact comparison (==, no tolerance) of families.play, fast.Player and the compiled player.

    python3 -B player_equivalence.py [tasks per family and difficulty, default 150]      (writes player_equivalence.json)
"""
import copy, json, platform, resource, statistics, sys, time
from dataclasses import asdict, replace
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from improver.adaptive_improver.families import D, FAMILIES, ItemTask, optimum, play, rng_of, start_solver
from improver.meta_improver import fast, search as R, policy as P, worlds as W, yields as Y

solver = lambda w: {**start_solver(), "weights": list(w)}


def solvers(r):
    """Dense, sparse, one feature only, very large, very small, whole numbers (many ties) and equal weights."""
    one = [0.0] * D; one[r.randrange(D)] = r.choice((-1.0, 1.0))
    return [solver([r.gauss(0, 1) for _ in range(D)]), solver([r.gauss(0, 1) * (r.random() < .3) for _ in range(D)]), solver(one), solver([r.uniform(-100, 100) for _ in range(D)]),
            solver([r.gauss(0, 1) * 1e-12 for _ in range(D)]), solver([r.randint(-1, 1) for _ in range(D)]), solver([r.choice((-1.0, 1.0))] * D), start_solver()]


def edges():
    base = ItemTask("e", "PACK", [5.0, 5.0, 5.0], [2, 2, 2], [2, 2, 2], [10 ** 6] * 3, [], 4, 4, 10.0)      # ties everywhere
    return [base, replace(base, values=[5.0], cost_a=[2], cost_b=[2], due=[10 ** 6]), replace(base, limit_a=1), replace(base, limit_a=0, limit_b=0),
            replace(base, links=[[1, 0], [2, 0], [2, 1]]), replace(base, due=[2, 4, 4]), replace(base, due=[1, 1, 1]), replace(base, values=[1e-9, 1e9, 1.0]),
            replace(base, values=[5.0] * 32, cost_a=[1] * 32, cost_b=[1] * 32, due=[40] * 32, limit_a=20, limit_b=20, links=[[i, j] for i in range(32) for j in range(i) if (i + j) % 5 == 0])]


def refused(player, s):
    try:
        player.play(s)
    except (ValueError, TypeError) as exc:
        return str(exc)
    return "accepted"


def compare(count):
    compiled = Y.player(); r = rng_of("equivalence"); plays = different = changed = failing = optima = 0; per = {}
    for family in (*FAMILIES, *W.HELD_OUT, "EDGES"):
        tasks = edges() if family == "EDGES" else [W.make_task(family, f"equivalence{i // 3}", "develop", i, shift) for shift in (False, True) for i in range(count)]
        for t in tasks:
            optima += compiled.best(t) != (W.exact(t) if t.domain not in FAMILIES else optimum(t)) if family != "EDGES" and compiled is not fast.Player else 0
            before = copy.deepcopy(asdict(t)); players = [fast.Player(t), compiled(t)]
            for s in solvers(r):
                want, given = play(t, s), list(s["weights"])
                for p in players:
                    different += p.play(s) != want or p.play(s) != want          # twice: no hidden state
                different += players[1].play_all(s, [players[1]] * 2) != [want] * 2
                changed += s["weights"] != given; plays += 1; failing += want == 0.0
            changed += asdict(t) != before
        per[family] = len(tasks)
    bad = [solver([float("nan")] * D), solver([float("inf")] * D), solver([0.0] * 3), solver([101.0] * D), {"solver": "x"}, None, solver(["1"] * D)]
    t = edges()[0]; refusals = [(refused(type("O", (), {"play": lambda self, s: play(t, s)})(), s), refused(fast.Player(t), s), refused(compiled(t), s)) for s in bad]
    return {"plays_compared": plays, "different": different, "different_optima": optima, "tasks_or_solvers_changed": changed, "plays_with_result_zero": failing, "tasks": per,
            "bad_solvers_refused_alike": all(a == b == c != "accepted" for a, b, c in refusals), "compiled": compiled is not fast.Player}


def searches(n=12):
    """Whole searches with the original and the compiled player: same solver found, and the time for each."""
    same, seconds, making = 0, {"original": 0.0, "fast": 0.0}, {"original": 0.0, "fast": 0.0}
    class Slow:
        def __init__(self, t): self.t = t
    for i in range(n):
        family, found = (*FAMILIES, *W.HELD_OUT)[i % 6], {}
        for label, kind, measure in (("original", Slow, lambda s, ts: [play(x.t, s) for x in ts]), ("fast", Y.player(), Y.measure)):
            t0 = time.process_time(); at = [0]; tasks = [kind(W.make_task(family, f"speed{i}", "develop", j)) if kind is Slow else kind.make(family, f"speed{i}", "develop", j, False) for j in range(400)]
            making[label] += time.process_time() - t0; t0 = time.process_time()
            def take(k):
                at[0] += k
                return tasks[at[0] - k:at[0]]
            found[label] = R.search(start_solver(), take, rng_of("speed", i), measure, P.original())["best"]
            seconds[label] += time.process_time() - t0
        same += found["original"] == found["fast"]
    return {"searches": n, "same_solver_found": same, "cpu_seconds": {k: round(v, 3) for k, v in seconds.items()}, "times_faster": round(seconds["original"] / seconds["fast"], 1),
            "task_runs_per_cpu_second": {k: round(n * P.RUNS / v) for k, v in seconds.items()}, "making_400_tasks_cpu_seconds": {k: round(v, 3) for k, v in making.items()}, "making_tasks_times_faster": round(making["original"] / making["fast"], 1),
            "note": "CPU time of 12 searches on 12 variants. The 384 tasks of a variant are made once and used by all policies compared on it"}


if __name__ == "__main__":
    result = {"python": platform.python_version(), **compare(int(sys.argv[1]) if len(sys.argv) > 1 else 150), "whole_searches": searches(),
              "peak_memory_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)}
    ok = result["different"] == result["different_optima"] == result["tasks_or_solvers_changed"] == 0 and result["bad_solvers_refused_alike"] and result["whole_searches"]["same_solver_found"] == 12
    (HERE / "player_equivalence.json").write_text(json.dumps({**result, "equal": ok}, indent=1) + "\n"); print(json.dumps({**result, "equal": ok}, indent=1))
    raise SystemExit(not ok)
