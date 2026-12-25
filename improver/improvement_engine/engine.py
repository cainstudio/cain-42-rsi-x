"""Race many distinct programs under the same oracle budget the original loop uses.

Original loop: 24 candidates x 12 tasks x 2 seeds, plus the incumbent = 600 task runs.
This engine: three rounds on fresh shared tasks, at most TASK_RUNS runs in total.
Parameter candidates are skipped when they provably cannot differ (see param_space_inert).
"""
from __future__ import annotations
import ast, hashlib, random, statistics
from improver.evaluation_engine.evaluator import make_task_suite
from improver.invention_engine.invent import GRAMMAR, _sample_params, crossover_programs, mutate_program, validate_program
from . import memory as mem

TASK_RUNS = 600
SEED = 7
# (candidates entering, tasks per domain, survivors)
ROUNDS = ((18, 3, 6), (12, 5, 4), (4, 15, 1))


def param_space_inert(tasks):
    """With warmup >= 1 every param mechanism pulls each arm once before its strategy acts.
    If no task has more pulls than arms, all param mechanisms are the same solver."""
    return all(t.budget <= t.n for t in tasks)


def _program(name, rng, salt):
    params = _sample_params(name, rng)
    code = GRAMMAR[name].format(**params)
    ok, reason = validate_program(code)
    if not ok:
        return None
    digest = hashlib.sha256(code.encode()).hexdigest()
    return {"id": "inv_" + hashlib.sha256((digest + salt).encode()).hexdigest()[:10], "kind": "program",
            "origin": "invention_engine", "template": name, "params": params, "code": code, "code_sha256": digest,
            "validated": True, "validation": reason,
            "provenance": {"generator": "improvement_engine.v1", "grammar_template": name, "salt": salt}}


def _fingerprint(cand):
    return ast.dump(ast.parse(cand["code"]))


class _Pool:
    """Distinct candidates only; duplicates are rejected before they cost an execution."""
    def __init__(self, incumbent):
        self.seen = {_fingerprint(incumbent)} if incumbent.get("kind") == "program" else set()
        self.duplicates = 0

    def take(self, cand):
        if cand is None:
            return False
        key = _fingerprint(cand)
        if key in self.seen:
            self.duplicates += 1
            return False
        self.seen.add(key)
        return True


def _refine(parents, count, rng, salt, pool):
    out, attempts = [], 0
    while parents and len(out) < count and attempts < count * 8:
        attempts += 1
        parent = rng.choice(parents)
        if len(parents) > 1 and rng.random() < 0.2:
            cand = crossover_programs(parent, rng.choice(parents), rng, salt=salt)
        else:
            cand = mutate_program(parent, rng, salt=salt)
        if pool.take(cand):
            out.append(cand)
    return out


def _templates(count, weights, rng, salt, pool):
    out, attempts, names = [], 0, list(GRAMMAR)
    while len(out) < count and attempts < count * 20:
        attempts += 1
        # without learned weights, cycle so every template is tried equally often
        name = rng.choices(names, [weights[n] for n in names])[0] if weights else names[len(out) % len(names)]
        cand = _program(name, rng, f"{salt}|{attempts}")
        if pool.take(cand):
            out.append(cand)
    return out


class CandidateFailed(Exception):
    """The program crashed, timed out or returned an invalid arm inside the worker."""


def rows_for(evaluate, mechanism, tasks, seed):
    """Per-task rows, read from the receipt. evaluate() is the caller's governed evaluator."""
    result = evaluate(mechanism, tasks, [seed])
    if result["n_failures"]:
        raise CandidateFailed(result["failure_reasons"][0])
    return result["execution_receipt"]["result"]["rows"]


def _quality(rows):
    return statistics.fmean(row["quality"] for row in rows)


def discover(incumbent, rng: random.Random, salt, evaluate, *, memory=None, oracle_budget=16):
    """Return the strongest candidate found, or the incumbent. Never adopts anything.

    A candidate that fails in the worker is recorded and cannot win. Isolation and authorization
    errors propagate and stop the generation.
    """
    memory = mem.clean(memory)
    learned = memory["generations"] > 0
    pool, history, failures = _Pool(incumbent), [], []
    runs, order = 0, rng.sample(range(10**6), len(ROUNDS))
    suites = [make_task_suite(f"{salt}|race{i}|{order[i]}", "dev", per, budget=oracle_budget)
              for i, (_, per, _) in enumerate(ROUNDS)]

    field = []
    if learned:
        field += _refine(memory["archive"], 6, rng, salt, pool)
    if incumbent.get("kind") == "program":
        field += _refine([incumbent], 4, rng, salt, pool)
    field += _templates(ROUNDS[0][0] - len(field), mem.weights(memory) if learned else None, rng, salt, pool)

    scores, first_round, incumbent_scores = {}, [], []
    for index, (size, _, keep) in enumerate(ROUNDS):
        tasks = suites[index]
        if index == 1:
            field += _refine(field[:3], size - len(field), rng, salt, pool)
        inc_rows = rows_for(evaluate, incumbent, tasks, SEED)
        runs += len(tasks)
        incumbent_scores.append((_quality(inc_rows), len(tasks)))
        alive = []
        for cand in field[:size]:
            runs += len(tasks)  # a failed run still used its budget
            record = {"round": index, "candidate_id": cand["id"], "origin": cand["origin"], "kind": cand["kind"],
                      "template": cand.get("template"), "code_sha256": cand["code_sha256"]}
            try:
                quality = _quality(rows_for(evaluate, cand, tasks, SEED))
            except CandidateFailed as exc:
                failures.append({**record, "reason": str(exc)})
                history.append({**record, "dev_score": None, "accepted": False, "failure": str(exc)})
                continue
            if index < 2:
                scores[cand["id"]] = [(quality, len(tasks))]
            else:
                scores[cand["id"]].append((quality, len(tasks)))
            if index == 0:
                first_round.append((cand.get("template"), quality))
            total = sum(n for _, n in scores[cand["id"]])
            mean = sum(q * n for q, n in scores[cand["id"]]) / total
            base = incumbent_scores[1:] if index == 2 else incumbent_scores[index:]
            reference = sum(q * n for q, n in base) / sum(n for _, n in base)
            alive.append((mean, mean - reference, cand))
            history.append({**record, "dev_score": mean, "delta_vs_incumbent": mean - reference, "accepted": False})
        alive.sort(key=lambda item: (-item[0], item[2]["id"]))
        finalists = alive
        field = [cand for _, _, cand in alive[:keep]]
        if not field:
            break
    if runs > TASK_RUNS:
        raise RuntimeError("discovery_budget_exceeded")
    best, gain = (finalists[0][2], finalists[0][1]) if finalists else (incumbent, 0.0)
    if gain <= 0:
        best = incumbent
    for record in history:
        record["accepted"] = record["candidate_id"] == best["id"] and record["round"] == len(ROUNDS) - 1
    return {"best": best, "dev_gain": max(gain, 0.0), "history": history, "failures": failures, "task_runs": runs,
            "duplicates_rejected": pool.duplicates,
            "param_candidates_skipped": param_space_inert([t for s in suites for t in s]),
            "memory": mem.learn(memory, first_round, [(c, q) for q, _, c in finalists], failures)}
