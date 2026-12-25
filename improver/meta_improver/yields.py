"""What a search policy is worth: the quality of the solver it finds from the frozen start with 324 task runs.

Deterministic: policy, family, name and split fix the result, so searches can run side by side and be repeated by others.
"""
from __future__ import annotations
import hashlib, os, statistics
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from improver.adaptive_improver.families import D, FAMILIES, rng_of, start_solver
from . import fast, policy as P, search as R, worlds as W

FRESH = 60              # tasks that score the found solver; no search sees them
KIND = "search_policy"


@lru_cache(maxsize=1)
def player():
    """The compiled player if this machine can build it and it repeats the Python one exactly, otherwise the Python one."""
    r = rng_of("player-check")
    solvers = [start_solver(), *({**start_solver(), "weights": [r.gauss(0, 1) * (r.random() < p) for _ in range(D)]} for p in (1, 1, .3))]
    return fast.compile_player([(f, f"check{i}", "develop", i, bool(i % 2)) for f in (*FAMILIES, *W.HELD_OUT) for i in range(6)], solvers) or fast.Player


@lru_cache(maxsize=30000)
def cached(family, name, split, idx, shift=False):
    return player().make(family, name, split, idx, shift)


def measure(solver, tasks):
    return player().play_all(solver, tasks)


@dataclass
class SearchTask:
    """One unit of an exam for improvers: a variant of a task family on which a whole search is run."""
    uid: str
    domain: str
    name: str
    split: str


def search_task(family, name, split):
    return SearchTask(hashlib.sha256(f"search|{family}|{name}|{split}".encode()).hexdigest()[:16], family, name, split)


def suite(salt, split, per_family):
    return [search_task(f, f"{salt}/{split}/{i}", "exam" if split == "exam" else "develop") for f in FAMILIES for i in range(per_family)]


def supply(family, name, split, shift=False):
    at = [0]
    def tasks(n):
        at[0] += n
        return [cached(family, name, split, i, shift) for i in range(at[0] - n, at[0])]
    return tasks


def score(solver, family, name, split="develop", shift=False, n=FRESH):
    return statistics.fmean(measure(solver, [cached(family, name, split, 100000 + i, shift) for i in range(n)]))


def quality(policy, family, name, split):
    out = R.search(start_solver(), supply(family, name, split), rng_of("search", family, name, split), measure, policy)
    return score(out["best"], family, name, split)


def _job(job):
    return quality(*job)


_known, _pool = {}, []


def config(policy) -> dict:
    """The policy in the form in which the ledger, the receipts and the evaluator handle it."""
    return {"id": P.check(policy)["id"], "kind": "param", KIND: policy}


def workers():
    return max(1, min(5, (os.cpu_count() or 2) - 1))


def prepare(policies, tasks):
    """Run missing searches side by side. Only saves time: `yield_of` gives the same number without it."""
    jobs = {(P.sha(p["genes"]), t.domain, t.name, t.split): (p, t.domain, t.name, t.split) for p in policies for t in tasks}
    jobs = {k: j for k, j in jobs.items() if k not in _known}
    if jobs:
        if not _pool:
            _pool.append(ProcessPoolExecutor(workers()))
        _known.update(zip(jobs, _pool[0].map(_job, jobs.values(), chunksize=4)))


def yield_of(mechanism, task) -> float:
    policy = P.check(mechanism[KIND]); key = (P.sha(policy["genes"]), task.domain, task.name, task.split)
    if key not in _known:
        _known[key] = quality(policy, task.domain, task.name, task.split)
    return _known[key]
