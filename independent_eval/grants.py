"""Scoped, expiring, single-use authorizations signed by an authority key the services never hold.

The Stage 25.12+ receipts use HMAC, so anyone able to verify one can also forge one. Grants use
Ed25519: the custodian holds only the authority's public key.
"""
from __future__ import annotations

import secrets
import time
from pathlib import Path
from typing import Any, Dict

from governance.receipt import FORBIDDEN_APPROVERS

from .common import Denied, sign_record, verify_record

MODE = "TEST_FIXTURE"  # the only mode this stage implements; any other mode is refused
MAX_LIFETIME = 24 * 3600
SKEW = 5
OPS = {
    # operation: (role allowed to present it, bindings that must match exactly)
    "SEAL_DATASET": ("custodian", {"dataset_config_sha256"}),
    "EVALUATE_HOLDOUT": ("executor", {"registry_sha256", "evaluator_code_sha256", "rules_sha256",
                                      "dataset_root", "seeds"}),
    "READ_SCORING_INPUTS": ("scorer", {"session", "scorer", "rules_sha256"}),
    "RELEASE_HOLDOUT": ("operator", {"session", "dataset_root", "analysis_sha256"}),
    "EXPORT_BACKUP": ("operator", {"dataset_root"}),
}
FIELDS = {"grant_id", "op", "mode", "target", "actor", "approver", "issued_at", "expires_at", "bindings"}


def issue(key: Path, *, op: str, target: str, actor: str, approver: str, bindings: Dict[str, Any],
          lifetime: float = 600, issued_at: float | None = None, mode: str = MODE) -> Dict[str, Any]:
    now = time.time() if issued_at is None else issued_at
    return sign_record("grant", {
        "grant_id": "g" + secrets.token_hex(16), "op": op, "mode": mode, "target": target, "actor": actor,
        "approver": approver, "issued_at": now, "expires_at": now + lifetime, "bindings": bindings,
    }, "authority", key)


def revoke(key: Path, grant_id: str, reason: str) -> Dict[str, Any]:
    return sign_record("revocation", {"grant_id": grant_id, "reason": reason, "ts": time.time()}, "authority", key)


def check(rec: Any, trust: Dict[str, str], *, op: str, target: str, expected: Dict[str, Any]) -> Dict[str, Any]:
    """Validate everything about a grant except single use and revocation (custodian state)."""
    if op not in OPS:
        raise Denied("operation_not_defined")
    g = verify_record(rec, "grant", "authority", trust)
    if set(g) != FIELDS or not isinstance(g["bindings"], dict):
        raise Denied("malformed_grant")
    if g["mode"] != MODE:
        raise Denied("mode_not_enabled", mode=g["mode"])
    if g["op"] != op:
        raise Denied("grant_scope_operation_mismatch")
    if g["target"] != target:
        raise Denied("grant_scope_target_mismatch")
    role, required = OPS[op]
    if g["actor"] != role:
        raise Denied("grant_actor_mismatch")
    approver = str(g["approver"]).strip().lower()
    if approver in FORBIDDEN_APPROVERS or approver in {r for r, _ in OPS.values()} | {"generator", "candidate"}:
        raise Denied("invalid_approver")
    if set(g["bindings"]) != required or set(expected) != required:
        raise Denied("grant_bindings_incomplete")
    for k in sorted(required):
        if g["bindings"][k] != expected[k]:
            raise Denied("grant_binding_mismatch", binding=k)
    check_time(g)
    return g


def check_time(g: Dict[str, Any]) -> None:
    now, start, end = time.time(), float(g["issued_at"]), float(g["expires_at"])
    if not (0 < end - start <= MAX_LIFETIME):
        raise Denied("invalid_grant_lifetime")
    if now < start - SKEW:
        raise Denied("grant_not_yet_valid")
    if not now < end:
        raise Denied("grant_expired")
