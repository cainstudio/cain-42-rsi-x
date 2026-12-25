"""Frozen, paired eligibility gate.

Its constants are module-level on purpose: no policy, candidate or search memory
can supply them, and GATE_SHA256 is written into every adoption proposal.
Eligibility is not authorization: the ledger runs this gate again on the stored receipts and
still needs an adoption approval.
"""
from __future__ import annotations
import hashlib, json, math, statistics

GATE = {"id": "paired-task-gate-v1", "tasks_per_domain": 20, "min_tasks": 30, "z_one_sided": 1.645,
        "max_domain_loss": 0.10, "unit": "task", "seeds_per_task": 1}
GATE_SHA256 = hashlib.sha256(json.dumps(GATE, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def paired_gate(candidate_rows, incumbent_rows):
    """Compare rows task by task. Refuses unpaired, short or non-finite evidence."""
    refused = {"gate_sha256": GATE_SHA256, "eligible": False}
    if [r["uid"] for r in candidate_rows] != [r["uid"] for r in incumbent_rows]:
        return {**refused, "reason": "unpaired_evidence"}
    if len({r["uid"] for r in candidate_rows}) != len(candidate_rows):
        return {**refused, "reason": "repeated_task"}
    if len(candidate_rows) < GATE["min_tasks"]:
        return {**refused, "reason": "too_few_tasks"}
    pairs = [(c["domain"], c["quality"] - i["quality"]) for c, i in zip(candidate_rows, incumbent_rows)]
    diffs = [d for _, d in pairs]
    if not all(math.isfinite(d) for d in diffs):
        return {**refused, "reason": "nonfinite_evidence"}
    mean, se = statistics.fmean(diffs), statistics.stdev(diffs) / math.sqrt(len(diffs))
    domains = {name: statistics.fmean(d for n, d in pairs if n == name) for name in sorted({n for n, _ in pairs})}
    result = {**refused, "n_tasks": len(diffs), "mean_diff": mean, "se": se,
              "lower_bound": mean - GATE["z_one_sided"] * se, "domain_diffs": domains}
    if result["lower_bound"] <= 0:
        return {**result, "reason": "improvement_not_distinguishable_from_noise"}
    if min(domains.values()) < -GATE["max_domain_loss"]:
        return {**result, "reason": "domain_regression"}
    return {**result, "eligible": True, "reason": "eligible"}
