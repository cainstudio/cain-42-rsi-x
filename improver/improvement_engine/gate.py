"""Frozen, paired eligibility gate.

Its constants are module-level on purpose: no policy, candidate or search memory
can supply them, and the ledger fixes which gate applies when it is created.
Eligibility is not authorization: the ledger runs this gate again on the stored receipts and
still needs an adoption approval.
"""
from __future__ import annotations
import hashlib, json, math, statistics

GATE = {"id": "paired-task-gate-v1", "tasks_per_domain": 20, "min_tasks": 30, "z_one_sided": 1.645,
        "max_domain_loss": 0.10, "unit": "task", "seeds_per_task": 1}

# Version 2 is an exam. The ledger fixes the candidate first and only then draws the seed of the exam's tasks, so tasks
# cannot be known, chosen or left out. The n-th exam against the same parent may err with probability alpha / (n (n+1));
# these add up to at most alpha, so trying many candidates does not wear the gate down. Size and pull budget are fixed.
GATE_V2 = {"id": "paired-exam-gate-v2", "domains": ["REPAIR", "MATH", "CAUSAL"], "tasks_per_domain": 240, "pulls": 32,
           "seeds": [0], "alpha": 0.05, "spending": "alpha/(n*(n+1))", "max_domain_loss": 0.05, "unit": "task",
           "seeds_per_task": 1, "pairing": "paired.v1"}
# Stage 20.33: the same exam on the new families. Tasks have no noise and one seed; the solver is data, not a program.
GATE_V3 = {**GATE_V2, "id": "paired-exam-gate-v3", "domains": ["PACK", "JOBS", "LINK"], "tasks_per_domain": 150, "pulls": 1}
# Exam for improvers: one unit is a complete search from the frozen start solver on its own task variant.
GATE_V4 = {**GATE_V2, "id": "paired-policy-gate-v4", "domains": ["PACK", "JOBS", "LINK"], "tasks_per_domain": 60, "pulls": 1, "max_domain_loss": 0.01}
GATES = {"paired_gate.v1": GATE, "paired_gate.v2": GATE_V2, "paired_gate.v3": GATE_V3, "paired_gate.v4": GATE_V4}


def gate_hash(gate):
    return hashlib.sha256(json.dumps(gate, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def required_z(gate, attempt):
    if "alpha" not in gate:
        return gate["z_one_sided"]
    if type(attempt) is not int or attempt < 1:
        raise ValueError("bad_attempt")
    return statistics.NormalDist().inv_cdf(1 - gate["alpha"] / (attempt * (attempt + 1)))


def paired_gate(candidate_rows, incumbent_rows, gate=GATE, attempt=1):
    """Compare rows task by task. Refuses unpaired, short or non-finite evidence."""
    refused = {"gate_sha256": gate_hash(gate), "eligible": False}
    if [r["uid"] for r in candidate_rows] != [r["uid"] for r in incumbent_rows]:
        return {**refused, "reason": "unpaired_evidence"}
    if len({r["uid"] for r in candidate_rows}) != len(candidate_rows):
        return {**refused, "reason": "repeated_task"}
    if "domains" in gate:
        if [r["domain"] for r in candidate_rows] != [d for d in gate["domains"] for _ in range(gate["tasks_per_domain"])]:
            return {**refused, "reason": "wrong_task_count"}
    elif len(candidate_rows) < gate["min_tasks"]:
        return {**refused, "reason": "too_few_tasks"}
    pairs = [(c["domain"], c["quality"] - i["quality"]) for c, i in zip(candidate_rows, incumbent_rows)]
    diffs = [d for _, d in pairs]
    if not all(math.isfinite(d) for d in diffs):
        return {**refused, "reason": "nonfinite_evidence"}
    mean, se = statistics.fmean(diffs), statistics.stdev(diffs) / math.sqrt(len(diffs))
    domains = {name: statistics.fmean(d for n, d in pairs if n == name) for name in sorted({n for n, _ in pairs})}
    z = required_z(gate, attempt)
    result = {**refused, "attempt": attempt, "z": z, "n_tasks": len(diffs), "mean_diff": mean, "se": se,
              "lower_bound": mean - z * se, "domain_diffs": domains}
    if result["lower_bound"] <= 0:
        return {**result, "reason": "improvement_not_distinguishable_from_noise"}
    if min(domains.values()) < -gate["max_domain_loss"]:
        return {**result, "reason": "domain_regression"}
    return {**result, "eligible": True, "reason": "eligible"}
