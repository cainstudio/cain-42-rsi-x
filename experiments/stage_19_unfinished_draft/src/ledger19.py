"""Hard-capped ComputeLedger (bit-exact equal compute) & cryptographic LineageLedger."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List


class BudgetExceededError(RuntimeError):
    """Raised immediately if an arm attempts even 1 extra evaluation beyond its fixed cap."""


@dataclass
class ComputeLedger:
    max_evals: int
    evals_used: int = 0
    steps_used: int = 0
    probe_evals: int = 0

    def remaining(self) -> int:
        return self.max_evals - self.evals_used

    def charge(self, n_evals: int = 1, n_steps: int = 0) -> None:
        if self.evals_used + n_evals > self.max_evals:
            raise BudgetExceededError(
                f"Compute budget exceeded: attempted {self.evals_used + n_evals} > cap {self.max_evals}"
            )
        self.evals_used += n_evals
        self.steps_used += n_steps

    def record_probe(self, count: int = 1) -> None:
        self.probe_evals += count

    def snapshot(self) -> Dict[str, int]:
        return {
            "max_evals": self.max_evals,
            "evals_used": self.evals_used,
            "steps_used": self.steps_used,
            "probe_evals": self.probe_evals,
        }


def canonical_hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@dataclass
class LineageChain:
    """Append-only SHA-256 hash-chained generation lineage record."""

    replicate: int
    records: List[Dict[str, Any]] = field(default_factory=list)

    def append(self, generation: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        prev_hash = self.records[-1]["record_hash"] if self.records else ("0" * 64)
        body = {
            "replicate": self.replicate,
            "generation": generation,
            "prev_hash": prev_hash,
            "payload": payload,
        }
        rec_hash = canonical_hash(body)
        rec = dict(body)
        rec["record_hash"] = rec_hash
        self.records.append(rec)
        return rec

    @staticmethod
    def verify_chain(records: List[Dict[str, Any]]) -> Tuple[bool, str]:
        prev = "0" * 64
        for idx, rec in enumerate(records):
            if rec.get("prev_hash") != prev:
                return False, f"Broken prev_hash at index {idx}"
            body = {
                "replicate": rec["replicate"],
                "generation": rec["generation"],
                "prev_hash": rec["prev_hash"],
                "payload": rec["payload"],
            }
            expected = canonical_hash(body)
            if rec.get("record_hash") != expected:
                return False, f"Tampered record_hash at index {idx}"
            prev = expected
        return True, "ok"
