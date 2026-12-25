#!/usr/bin/env python3
"""Speed of the compiled player against the original one, in three separate categories, several repetitions, same results required.

  play     the search alone; its tasks are already made
  tasks    making the tasks alone (400 tasks and their exact optima)
  whole    one fresh search from a name to a scored solver, including making its tasks: what a campaign really pays

    python3 -B benchmark.py [repetitions, default 10]      (writes benchmark.json; run it on an idle machine)
"""
import json, os, platform, resource, statistics as S, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from improver.adaptive_improver.families import FAMILIES, play, rng_of, start_solver
from improver.meta_improver import policy as P, search as R, worlds as W, yields as Y
import hashlib


class Original:
    def __init__(self, t): self.t = t


KINDS = {"original": (Original, lambda s, ts: [play(x.t, s) for x in ts]), "compiled": (Y.player(), Y.measure)}


def supply(tasks):
    at = [0]
    def take(k):
        at[0] += k; return tasks[at[0] - k:at[0]]
    return take


def once(i, label):
    kind, measure = KINDS[label]; family = (*FAMILIES, *W.HELD_OUT)[i % 6]; clock = {}
    def timed(name, work):
        wall, cpu = time.perf_counter(), time.process_time(); out = work(); clock[name] = (time.process_time() - cpu, time.perf_counter() - wall); return out
    make = lambda n, start=0: [kind(W.make_task(family, f"bench{i}", "develop", j)) if kind is Original else kind.make(family, f"bench{i}", "develop", j, False) for j in range(start, start + n)]
    tasks = timed("tasks", lambda: make(400))
    found = timed("play", lambda: R.search(start_solver(), supply(tasks), rng_of("bench", i), measure, P.original())["best"])
    def whole():
        made = make(400); best = R.search(start_solver(), supply(made), rng_of("bench", i), measure, P.original())["best"]; return S.fmean(measure(best, make(60, 100000)))
    value = timed("whole", whole); return found, value, clock


def main(n):
    if Y.player().__name__ != "CompiledPlayer":
        raise SystemExit("no compiled player on this machine: nothing to compare")
    once(0, "original"); once(0, "compiled"); times = {k: {x: [] for x in KINDS} for k in ("play", "tasks", "whole")}; same = 0
    for i in range(n):
        got = {x: once(i, x) for x in (KINDS if i % 2 else reversed(KINDS))}; same += got["original"][:2] == got["compiled"][:2]
        for x in KINDS:
            for k, t in got[x][2].items(): times[k][x].append(t)
    stat = lambda xs: {"mean": round(S.fmean(xs) * 1000, 3), "median": round(S.median(xs) * 1000, 3), "sd": round(S.stdev(xs) * 1000, 3)}
    out = {k: {"cpu_ms": {x: stat([a for a, _ in t[x]]) for x in KINDS}, "wall_ms": {x: stat([b for _, b in t[x]]) for x in KINDS},
               "times_faster_cpu": round(S.fmean(a for a, _ in t["original"]) / S.fmean(a for a, _ in t["compiled"]), 1), "slowest_pair": round(min(a[0] / b[0] for a, b in zip(t["original"], t["compiled"])), 1)} for k, t in times.items()}
    cc = subprocess.run(["cc", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    result = {"repetitions": n, "same_solver_and_score": same, "categories": out, "peak_memory_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024), "load_before": os.getloadavg()[0],
              "machine": {"python": platform.python_version(), "compiler": cc, "flags": "-O3 -march=native -fno-builtin-pow -fno-math-errno -ffp-contract=off", "cpus": os.cpu_count(), "architecture": platform.machine()},
              "implementation_sha256": {p: hashlib.sha256((HERE.parents[3] / "improver/meta_improver" / p).read_bytes()).hexdigest() for p in ("player.c", "fast.py")},
              "note": "Same results were checked on this machine only. On other processors the compiled player checks itself at start and the slower original is used if it differs"}
    (HERE / "benchmark.json").write_text(json.dumps(result, indent=1) + "\n")
    for k, v in out.items(): print(f"{k:6} original {v['cpu_ms']['original']['mean']:8.1f} ms  compiled {v['cpu_ms']['compiled']['mean']:7.2f} ms  {v['times_faster_cpu']}x (slowest pair {v['slowest_pair']}x)")
    print("same solver and score:", same, "of", n); raise SystemExit(same != n)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
