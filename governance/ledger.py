"""Append-only hash-chained audit ledger with Merkle inclusion proofs.

Tamper detection: any modified, deleted, or reordered entry breaks hash chain
or Merkle verification. The ledger is the source of audit truth.
"""
from __future__ import annotations
import json, os, time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from .crypto import hash_obj, sha256_hex, canonical_json, merkle_root, merkle_proof, verify_merkle_proof

GENESIS_PREV = "0" * 64


class AuditLedger:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.entries: List[Dict[str, Any]] = []
        if self.path.exists():
            self._load()

    def _load(self):
        self.entries = []
        for line in self.path.read_text().splitlines():
            line = line.strip()
            if not line:
                continue
            self.entries.append(json.loads(line))

    def _append_line(self, entry: Dict[str, Any]):
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, sort_keys=True, ensure_ascii=False) + "\n")

    @property
    def last_hash(self) -> str:
        if not self.entries:
            return GENESIS_PREV
        return self.entries[-1]["entry_hash"]

    def append(self, event_type: str, body: Dict[str, Any], *, actor: str = "", ref: str = "") -> Dict[str, Any]:
        seq = len(self.entries)
        prev_hash = self.last_hash
        payload = {
            "schema": "cain42.rsix.ledger_entry.v1",
            "seq": seq,
            "prev_hash": prev_hash,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "event_type": event_type,
            "actor": actor,
            "ref": ref,
            "body": body,
        }
        entry_hash = hash_obj(payload)
        entry = dict(payload)
        entry["entry_hash"] = entry_hash
        self._append_line(entry)
        self.entries.append(entry)
        return entry

    def entry_hashes(self) -> List[str]:
        return [e["entry_hash"] for e in self.entries]

    def merkle_root(self) -> str:
        return merkle_root(self.entry_hashes())

    def inclusion_proof(self, seq: int) -> Dict[str, Any]:
        hashes = self.entry_hashes()
        if seq < 0 or seq >= len(hashes):
            raise IndexError("seq out of range")
        return {
            "seq": seq,
            "entry_hash": hashes[seq],
            "proof": merkle_proof(hashes, seq),
            "root": merkle_root(hashes),
            "leaf_count": len(hashes),
        }

    def verify(self) -> Tuple[bool, List[str]]:
        errors: List[str] = []
        prev = GENESIS_PREV
        for i, e in enumerate(self.entries):
            # recompute hash
            body = {k: v for k, v in e.items() if k != "entry_hash"}
            expected = hash_obj(body)
            if e.get("entry_hash") != expected:
                errors.append(f"seq {i}: entry_hash mismatch (stored={e.get('entry_hash')} expected={expected})")
            if e.get("seq") != i:
                errors.append(f"seq {i}: seq field mismatch ({e.get('seq')})")
            if e.get("prev_hash") != prev:
                errors.append(f"seq {i}: prev_hash mismatch (stored={e.get('prev_hash')} expected={prev})")
            prev = e.get("entry_hash", "BROKEN")
        # merkle root is computable (not stored per-entry, but verifiable)
        return (len(errors) == 0, errors)

    def verify_inclusion(self, proof_obj: Dict[str, Any]) -> bool:
        return verify_merkle_proof(proof_obj["entry_hash"], proof_obj["proof"], proof_obj["root"])

    def find_by_ref(self, ref: str) -> List[Dict[str, Any]]:
        return [e for e in self.entries if e.get("ref") == ref]

    def has_ref(self, ref: str, event_type: Optional[str] = None) -> bool:
        for e in self.entries:
            if e.get("ref") == ref and (event_type is None or e.get("event_type") == event_type):
                return True
        return False
