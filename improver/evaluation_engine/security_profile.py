"""Security profile / execution receipt helpers (stdlib-only).

Profiles are evidence-derived, not configuration-claimed.
"""
from __future__ import annotations
import hashlib, hmac, json, os, time
from pathlib import Path
from typing import Any, Dict, Optional

SCHEMA_VERSION = "rsix.execution_receipt.v1"
PROFILE_VERSION = "rsix.security_profile.v1"

PROFILES = [
    "VALIDATION_ONLY",
    "RESTRICTED_SUBPROCESS",
    "OS_ISOLATED",
    "OS_ISOLATED_UNPRIVILEGED",
    "OS_ISOLATED_UNPRIVILEGED_SECCOMP",
]

RANK = {p:i for i,p in enumerate(PROFILES)}


def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_obj(obj: Any) -> str:
    return sha256_bytes(canonical_json(obj))


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def profile_satisfies(actual: str, required: str) -> bool:
    return RANK.get(actual, -1) >= RANK.get(required, 999)


def derive_actual_profile(*, bwrap_used: bool, uid: Optional[int], gid: Optional[int], seccomp_applied: bool, no_new_privs: bool) -> str:
    if not bwrap_used:
        return "RESTRICTED_SUBPROCESS"
    if uid == 65534 and gid == 65534 and seccomp_applied and no_new_privs:
        return "OS_ISOLATED_UNPRIVILEGED_SECCOMP"
    if uid == 65534 and gid == 65534:
        return "OS_ISOLATED_UNPRIVILEGED"
    return "OS_ISOLATED"


def sign_receipt_hash(receipt_hash: str) -> Dict[str, Any]:
    """Local-development signing only when key is explicitly provided via env.
    No key is generated or stored.
    """
    key = os.environ.get("RSIX_RECEIPT_SIGNING_KEY")
    if not key:
        return {"status": "NOT_CONFIGURED", "mode": "local_hmac_sha256", "trust": "NOT_INDEPENDENT"}
    sig = hmac.new(key.encode(), receipt_hash.encode(), hashlib.sha256).hexdigest()
    key_id = sha256_bytes(key.encode())[:16]
    return {"status": "SIGNED_LOCAL_DEV", "mode": "local_hmac_sha256", "key_id": key_id, "signature": sig, "trust": "NOT_INDEPENDENT"}


def verify_signature(receipt_hash: str, sig_obj: Dict[str, Any], key: Optional[str] = None) -> Dict[str, Any]:
    status = sig_obj.get("status")
    if status == "NOT_CONFIGURED":
        return {"ok": True, "status": "NOT_CONFIGURED"}
    if status != "SIGNED_LOCAL_DEV":
        return {"ok": False, "status": "UNSUPPORTED"}
    if not key:
        return {"ok": False, "status": "KEY_REQUIRED"}
    expected = hmac.new(key.encode(), receipt_hash.encode(), hashlib.sha256).hexdigest()
    ok = hmac.compare_digest(expected, str(sig_obj.get("signature", "")))
    return {"ok": ok, "status": "VERIFIED" if ok else "INVALID"}


def make_receipt(*, candidate: Dict[str, Any], task_spec: Dict[str, Any], generation: Any, parent_generation: Any,
                 evaluator_commit: str, worker_commit: str, policy: Dict[str, Any], required_profile: str,
                 actual_profile: str, controls: Dict[str, Any], execution: Dict[str, Any], result: Dict[str, Any],
                 rejection_reason: Optional[str] = None) -> Dict[str, Any]:
    body = {
        "schema": SCHEMA_VERSION,
        "profile_schema": PROFILE_VERSION,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "candidate": {
            "id": candidate.get("id"),
            "kind": candidate.get("kind"),
            "code_sha256": sha256_bytes((candidate.get("code") or "").encode()) if candidate.get("kind") == "program" else None,
            "mechanism_sha256": sha256_obj({k:v for k,v in candidate.items() if k != "code"}),
        },
        "task": task_spec,
        "generation": generation,
        "parent_generation": parent_generation,
        "evaluator_commit": evaluator_commit,
        "worker_commit": worker_commit,
        "policy": {
            "id": policy.get("id"),
            "sha256": sha256_obj(policy),
        },
        "isolation": {
            "required_profile": required_profile,
            "actual_profile": actual_profile,
            "satisfies_required": profile_satisfies(actual_profile, required_profile),
            "controls": controls,
        },
        "execution": execution,
        "result": result,
        "rejection_reason": rejection_reason,
    }
    receipt_hash = sha256_obj(body)
    body["receipt_hash"] = receipt_hash
    body["signature"] = sign_receipt_hash(receipt_hash)
    return body
