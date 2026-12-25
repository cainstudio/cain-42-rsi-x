"""The comparison fixed in COMPARISON_RULE.md. usage: PYTHONHASHSEED=0 python3 -B compare.py FIRST LAST OUT.json"""
import functools, hashlib, json, os, random, statistics, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
import run_rsix
from improver.evaluation_engine import evaluator as ev
from improver.improvement_engine import engine, memory
from improver.improvement_engine.gate import GATE, GATE_V2, paired_gate
from improver.invention_engine.sandbox import compile_program, run_choose_arm
compiled = functools.lru_cache(64)(compile_program)


def play(m, tasks, seed, pairing):
    rows = []
    for t in tasks:
        if m["kind"] != "program":
            q = ev.solve_task(t, m, seed, pairing)["quality"]
        else:
            o, rng = ev.make_oracle(t, seed, m["id"], pairing)
            q = t.qualities[o.real(run_choose_arm(compiled(m["code"]), n_arms=t.n, budget=t.budget, pull=o.pull, rng_seed=rng.randrange(2**31)))]
        rows.append({"uid": t.uid, "domain": t.domain, "quality": q})
    return rows


def evaluate(m, tasks, seeds):
    try:
        rows, failed = play(m, tasks, seeds[0], ev.PAIRED), []
    except Exception as exc:
        rows, failed = [], [type(exc).__name__]
    return {"n_failures": len(failed), "failure_reasons": failed, "execution_receipt": {"result": {"rows": rows}}}


def lineage(k):
    name = f"stage20.32|{k}"
    fresh = ev.make_task_suite(f"{name}|measure", "final", 300, 32)
    score = lambda m: statistics.fmean(r["quality"] for r in play(m, fresh, 0, ev.PAIRED))
    out = {}
    for arm in ("exam", "small gate"):
        m, mem, quality, attempt, log = dict(run_rsix.BASELINE_MECHANISM), memory.empty(), None, 0, []
        quality = score(m); path = [quality]
        for g in range(1, 7):
            rng = random.Random(hashlib.sha256(f"gen{g}|{name}".encode()).hexdigest())
            found = engine.discover(m, rng, f"{name}|G{g}", evaluate, memory=mem, oracle_budget=32)
            mem, new = found["memory"], found["best"]
            if new is not m:
                attempt += 1
                gate, per, pairing = (GATE_V2, 240, ev.PAIRED) if arm == "exam" else (GATE, 20, None)
                tasks = ev.make_task_suite(f"{name}|{arm}|G{g}", "exam", per, 32)
                try:
                    verdict = paired_gate(play(new, tasks, 0, pairing), play(m, tasks, 0, pairing), gate, attempt)
                except Exception as exc:
                    verdict = {"eligible": False, "reason": type(exc).__name__}
                if verdict["eligible"]:
                    before, m, attempt = quality, new, 0
                    quality = score(m); log.append([g, before, quality])
            path.append(quality)
        out[arm] = {"quality": path, "adoptions": log, "program": m.get("code")}
    return k, out


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("set PYTHONHASHSEED=0")
    start = time.time()
    with ProcessPoolExecutor(5) as pool:
        result = dict(pool.map(lineage, range(int(sys.argv[1]), int(sys.argv[2]))))
    Path(sys.argv[3]).write_text(json.dumps(result, indent=1) + "\n")
    print(len(result), "lineages", round(time.time() - start), "s")
