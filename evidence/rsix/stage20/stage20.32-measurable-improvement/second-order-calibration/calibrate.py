"""EXPLORATORY calibration for a second-order test: how much does its endpoint vary? It decides nothing about RSI.

A donor lineage runs six generations. A fresh lineage then makes ONE generation of discovery (600 task runs in every arm)
from the baseline, with the same random stream and the same tasks in every arm:
  empty     nothing learned
  process   only the donor's learned template weights ("where to search")
  shuffled  the same weights, given to the wrong templates (placebo)
  full      weights and the donor's program archive
  copy      nothing learned, but the donor's best program is the starting point (an inherited solution, not a better improver)
Endpoint: quality of the program found, on 600 fresh tasks with paired rewards; and on two task families never used in search.
usage: PYTHONHASHSEED=0 python3 -B calibrate.py FIRST LAST OUT.json
"""
import hashlib, json, os, random, statistics, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compare import ev, engine, evaluate, memory, play, run_rsix

ARMS = ("empty", "process", "shuffled", "full", "copy")


def pair(k):
    name = f"stage20.32-calibration|{k}"
    stream = lambda what: random.Random(hashlib.sha256(f"{name}|{what}".encode()).hexdigest())
    base = dict(run_rsix.BASELINE_MECHANISM)
    m, mem = base, memory.empty()
    for g in range(1, 7):
        found = engine.discover(m, stream(f"donor{g}"), f"{name}|donor|G{g}", evaluate, memory=mem, oracle_budget=32)
        m, mem = found["best"], found["memory"]
    names = sorted(mem["templates"]); turned = names[1:] + names[:1]
    process = {**mem, "archive": []}
    state = {"empty": (base, memory.empty()), "process": (base, process), "full": (base, mem), "copy": (m, memory.empty()),
             "shuffled": (base, {**process, "templates": {a: mem["templates"][b] for a, b in zip(names, turned)}})}
    seen = ev.make_task_suite(f"{name}|measure", "final", 200, 32)
    unseen = ev.make_transfer_task_suite(f"{name}|measure", "final", 150, 32)
    out = {}
    for arm, (start, learned) in state.items():
        found = engine.discover(start, stream("recipient"), f"{name}|recipient", evaluate, memory=learned, oracle_budget=32)
        out[arm] = [statistics.fmean(r["quality"] for r in play(found["best"], t, 0, ev.PAIRED)) for t in (seen, unseen)] + [found["task_runs"]]
    return k, out


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("set PYTHONHASHSEED=0")
    start = time.time()
    with ProcessPoolExecutor(4) as pool:
        result = dict(pool.map(pair, range(int(sys.argv[1]), int(sys.argv[2]))))
    Path(sys.argv[3]).write_text(json.dumps(result, indent=1) + "\n")
    print(len(result), "pairs", round(time.time() - start), "s")
