"""The opt-in engine `adaptive` for run_rsix.py: connects improver/adaptive_improver to the governed loop.

Development tasks follow from the salt and the generation, so a run can be replayed (verification/replay_adaptive.py).
The exam is drawn by the ledger afterwards from another random source and never reaches this module.
"""
from __future__ import annotations
import random
from improver.adaptive_improver import engine, state
from improver.adaptive_improver.families import FAMILIES, make_item_task

RULE = "paired_gate.v3"


def suite(salt, split, per_family):
    """Every task has its own variant of its family."""
    return [make_item_task(f, f"{salt}/{f}/{i}", split, i) for i in range(per_family) for f in FAMILIES]


def discover(incumbent, rng: random.Random, salt, evaluate, *, memory, oracle_budget=1):
    """Same interface as improvement_engine.engine.discover. `evaluate` is the caller's governed evaluator."""
    knowledge, asked = state.load(memory), [0]

    def tasks(n):
        asked[0] += 1
        return suite(f"{salt}|adaptive{asked[0]}", "dev", n // len(FAMILIES))

    def measure(solver, batch):
        result = evaluate(solver, batch, [0])
        if result["n_failures"]:
            raise RuntimeError("solver_evaluation_failed")
        return [row["quality"] for row in result["execution_receipt"]["result"]["rows"]]

    out = engine.search(incumbent, tasks, rng, measure, knowledge)
    best = out["best"]
    changed = best["weights"] != incumbent["weights"]
    history = [{"candidate_id": "w_" + p.candidate_sha256[:12], "origin": "adaptive_improver", "kind": "param", "accepted": False,
                "candidate_sha256": p.candidate_sha256, "parent_sha256": p.parent_sha256, "operator": p.operator,
                "knowledge_sha256": p.knowledge_sha256, "batch": p.batch} for p in out["provenance"]]
    for h in history:
        h["accepted"] = changed and h["candidate_sha256"] == state.sha(best["weights"])
    return {"best": best if changed else incumbent, "dev_gain": 0.0, "history": history, "failures": [], "task_runs": out["task_runs"],
            "duplicates_rejected": 0, "param_candidates_skipped": False, "memory": out["knowledge"].dump(),
            "evaluation_history": [list(e) for e in out["history"].entries], "evaluation_history_sha256": out["history"].sha256}
