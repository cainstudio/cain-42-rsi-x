"""The opt-in engine `meta` for run_rsix.py: the governed loop one level up. What is improved is the improver's search policy.

Candidate = a search policy. Exam = whole searches, all from the frozen start solver with equal compute, on 180 task variants
that the ledger draws after the policy is fixed. Search memory = knowledge about changing search policies.
"""
from __future__ import annotations
from improver.meta_improver import learn, policy as P, yields as Y

RULE = "paired_gate.v4"


def first_mechanism():
    return Y.config(P.original())


def discover(incumbent, rng, salt, evaluate, *, memory, oracle_budget=1):
    """Same interface as the other engines. Every measurement goes through the caller's governed evaluator."""
    parent, asked = incumbent[Y.KIND], [0]

    def variants(n):
        asked[0] += 1
        return Y.suite(f"{salt}|meta{asked[0]}", "dev", n // len(Y.FAMILIES))

    def yields(jobs):
        order, groups = [], {}
        for policy, task in jobs:
            groups.setdefault(policy["id"], (policy, []))[1].append(task); order.append(policy["id"])
        Y.prepare([p for p, _ in groups.values()], [t for t in next(iter(groups.values()))[1]])
        rows = {}
        for name, (policy, tasks) in groups.items():
            result = evaluate(Y.config(policy), tasks, [0])
            if result["n_failures"]:
                raise RuntimeError("policy_evaluation_failed")
            rows[name] = iter([r["quality"] for r in result["execution_receipt"]["result"]["rows"]])
        return [next(rows[name]) for name in order]

    out = learn.generation(parent, memory, variants, yields, rng)
    best = Y.config(out["candidate"]) if out["candidate"] else incumbent
    history = [{"candidate_id": best["id"], "origin": "meta_improver", "kind": "param", "accepted": best is not incumbent}]
    return {"best": best, "dev_gain": out["facts"]["development_gain"], "history": history, "failures": [], "task_runs": out["searches"] * P.RUNS,
            "duplicates_rejected": 0, "param_candidates_skipped": False, "memory": out["knowledge"],
            "after_decision": lambda adopted: learn.after_decision(out["knowledge"], adopted), "diagnosis_facts": out["facts"]}


def diagnosis(facts, gate, adopted, knowledge):
    """Measurements and explanations kept apart. An explanation is a hypothesis and never changes a measurement."""
    guesses = []
    if adopted:
        guesses.append("The changed settings use the same compute better; which of them matters is not separated here.")
    elif facts["candidate"] is None:
        guesses.append("No child was clearly better in development: changes too small, too many, or little room left.")
    elif gate and gate.get("mean_diff", 0) < facts["development_gain"] / 2:
        guesses.append("The development gain was mostly luck of choosing the best of 24 children.")
    else:
        guesses.append("The gain may be real but is too small for an exam of this size.")
    return {"facts": {**facts, "exam": {k: gate[k] for k in ("mean_diff", "lower_bound", "domain_diffs", "attempt", "reason") if k in (gate or {})},
                      "adopted": adopted, "generations_without_adoption": knowledge["stalled"], "stagnation": knowledge["stalled"] >= learn.STALL},
            "hypotheses": guesses}
