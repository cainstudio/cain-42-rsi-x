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

# Version 2 needs evidence made with pairing "paired.v1". Its size was fixed before any engine used it: with the spread
# measured on 116 pairs of engine-made programs (standard deviation 0.27 for unrelated programs, 0.33 for the worst
# tenth), 720 tasks notice a gain of 0.03 four times out of five even there. The count is exact, so it cannot be
# changed after seeing results.
GATE_V2 = {"id": "paired-task-gate-v2", "tasks_per_domain": 240, "exact": True, "z_one_sided": 1.645,
           "max_domain_loss": 0.05, "unit": "task", "seeds_per_task": 1, "pairing": "paired.v1", "smallest_gain": 0.03}
GATES = {"paired_gate.v1": GATE, "paired_gate.v2": GATE_V2}


def gate_hash(gate):
    return hashlib.sha256(json.dumps(gate, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def paired_gate(candidate_rows, incumbent_rows, gate=GATE):
    """Compare rows task by task. Refuses unpaired, short or non-finite evidence."""
    refused = {"gate_sha256": gate_hash(gate), "eligible": False}
    if [r["uid"] for r in candidate_rows] != [r["uid"] for r in incumbent_rows]:
        return {**refused, "reason": "unpaired_evidence"}
    if len({r["uid"] for r in candidate_rows}) != len(candidate_rows):
        return {**refused, "reason": "repeated_task"}
    if gate.get("exact"):
        counts = [sum(r["domain"] == d for r in candidate_rows) for d in {r["domain"] for r in candidate_rows}]
        if not counts or any(c != gate["tasks_per_domain"] for c in counts):
            return {**refused, "reason": "wrong_task_count"}
    elif len(candidate_rows) < gate["min_tasks"]:
        return {**refused, "reason": "too_few_tasks"}
    pairs = [(c["domain"], c["quality"] - i["quality"]) for c, i in zip(candidate_rows, incumbent_rows)]
    diffs = [d for _, d in pairs]
    if not all(math.isfinite(d) for d in diffs):
        return {**refused, "reason": "nonfinite_evidence"}
    mean, se = statistics.fmean(diffs), statistics.stdev(diffs) / math.sqrt(len(diffs))
    domains = {name: statistics.fmean(d for n, d in pairs if n == name) for name in sorted({n for n, _ in pairs})}
    result = {**refused, "n_tasks": len(diffs), "mean_diff": mean, "se": se,
              "lower_bound": mean - gate["z_one_sided"] * se, "domain_diffs": domains}
    if result["lower_bound"] <= 0:
        return {**result, "reason": "improvement_not_distinguishable_from_noise"}
    if min(domains.values()) < -gate["max_domain_loss"]:
        return {**result, "reason": "domain_regression"}
    return {**result, "eligible": True, "reason": "eligible"}
