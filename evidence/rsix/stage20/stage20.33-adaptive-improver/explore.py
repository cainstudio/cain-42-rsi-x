#!/usr/bin/env python3
"""M3 exploration: does learned search knowledge help another lineage search? See EXPLORATION_PLAN.md.

    python3 explore.py run --names dev-A --pairs 40 --out dev-A.json --jobs 5
    python3 explore.py analyze dev-A.json
"""
import argparse, json, math, statistics, sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from improver.adaptive_improver import engine as E, state as S
from improver.adaptive_improver.families import FAMILIES, make_item_task, play, rng_of, start_solver

make_item_task = lru_cache(maxsize=4000)(make_item_task)   # the arms of a pair share their tasks
DONORS = ("PACK", "JOBS")          # knowledge is never learned on LINK
GENERATIONS, FRESH = 12, 150
ARMS = ("frozen", "empty", "learned", "shuffled", "random", "solver_only")


def supply(family, variant, split):
    """Consecutive fresh tasks; every arm of a pair gets the same ones in the same order."""
    at = [0]
    def tasks(n):
        at[0] += n
        return [make_item_task(family, variant, split, i) for i in range(at[0] - n, at[0])]
    return tasks


def measure(solver, tasks):
    return [play(t, solver) for t in tasks]


def donor(names, number):
    """One lineage over several generations: a new variant each time, solver and knowledge both carried on."""
    knowledge, solver = S.Knowledge(), start_solver()
    for g in range(GENERATIONS):
        family = DONORS[(number + g) % len(DONORS)]
        out = E.search(solver, supply(family, f"{names}/donor{number}/g{g}", "dev"), rng_of(names, "donor", number, g), measure, knowledge)
        solver, knowledge = out["best"], out["knowledge"]
    return solver, knowledge


def pair(job):
    names, family, number = job
    start = start_solver()
    solver, learned = donor(names, FAMILIES.index(family) * 10 ** 6 + number)
    variant = f"{names}/recipient{number}"
    fresh = [make_item_task(family, variant, "fresh", i) for i in range(FRESH)]
    quality = lambda s: statistics.fmean(measure(s, fresh))
    result = {"family": family, "pair": number, "start": quality(start), "donor_solver": quality(solver), "knowledge": learned.dump()}
    arms = {"frozen": (start, None, "frozen"), "empty": (start, None, "adaptive"), "learned": (start, learned, "adaptive"),
            "shuffled": (start, learned.permuted(rng_of(names, "shuffle", family, number)), "adaptive"),
            "random": (start, None, "random"), "solver_only": (solver, None, "adaptive")}
    for arm, (first, knowledge, learner) in arms.items():
        out = E.search(first, supply(family, variant, "dev"), rng_of(names, "search", family, number), measure, knowledge, learner)
        result[arm] = quality(out["best"]); result[arm + "_runs"] = out["task_runs"]
    return result


def t975(df):
    """Two-sided 95% point of Student's t (Cornish-Fisher; error below 0.001 from 10 degrees on)."""
    z = 1.959963984540054
    return z + (z**3 + z) / (4*df) + (5*z**5 + 16*z**3 + 3*z) / (96*df**2) + (3*z**7 + 19*z**5 + 17*z**3 - 15*z) / (384*df**3)


def interval(xs):
    m, e = statistics.fmean(xs), statistics.stdev(xs) / math.sqrt(len(xs))
    h = t975(len(xs) - 1) * e
    return m, m - h, m + h, m / statistics.stdev(xs) if statistics.stdev(xs) else 0.0


def analyze(rows):
    lines = []
    groups = {"PACK and JOBS": [r for r in rows if r["family"] in DONORS], "LINK (unseen family)": [r for r in rows if r["family"] == "LINK"]}
    groups.update({f: [r for r in rows if r["family"] == f] for f in DONORS})
    for name, g in groups.items():
        if len(g) < 3:
            continue
        lines.append(f"{name}: {len(g)} pairs")
        lines.append("  mean quality: " + ", ".join(f"{a} {statistics.fmean(r[a] for r in g):.4f}" for a in ("start", "donor_solver", *ARMS)))
        for a, b in (("learned", "empty"), ("learned", "shuffled"), ("learned", "frozen"), ("empty", "frozen"), ("learned", "random"), ("empty", "random"), ("solver_only", "learned")):
            m, lo, hi, d = interval([r[a] - r[b] for r in g])
            lines.append(f"  {a} - {b}: {m:+.4f} [{lo:+.4f}, {hi:+.4f}], effect size {d:+.2f}")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run"); run.add_argument("--names", required=True); run.add_argument("--pairs", type=int, required=True)
    run.add_argument("--out", required=True); run.add_argument("--jobs", type=int, default=5); run.add_argument("--first", type=int, default=0)
    look = sub.add_parser("analyze"); look.add_argument("files", nargs="+")
    a = ap.parse_args()
    if a.cmd == "run":
        if Path(a.out).exists():
            raise SystemExit("refusing to overwrite results")
        jobs = [(a.names, f, n) for n in range(a.first, a.first + a.pairs) for f in FAMILIES]
        with ProcessPoolExecutor(a.jobs) as pool:
            rows = list(pool.map(pair, jobs, chunksize=1))
        Path(a.out).write_text(json.dumps({"names": a.names, "engine_sha256": {p.name: __import__("hashlib").sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / "improver/adaptive_improver").glob("*.py"))}, "rows": rows}, indent=0) + "\n")
        print(analyze(rows))
    else:
        print(analyze([r for f in a.files for r in json.loads(Path(f).read_text())["rows"]]))
