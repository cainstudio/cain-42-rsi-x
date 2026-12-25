"""Security profile / execution receipt helpers (stdlib-only).

Profiles are evidence-derived, not configuration-claimed.
Receipts are hash-bound evidence objects; signature is local-dev HMAC only when
an explicit key is provided (NOT an external trust anchor).
"""
from __future__ import annotations
import hashlib, hmac, json, os, platform, sys, time, uuid
from pathlib import Path
from typing import Any, Dict, Optional

SCHEMA_VERSION = "rsix.execution_receipt.v1"
PROFILE_VERSION = "rsix.security_profile.v1"
ATTESTED_SCHEMA = "rsix.worker_run.v3"  # v2: Stage 20.24, whose worker held the task values
REPOSITORY = "https://github.com/cainstudio/cain-42-rsi-x"

PROFILES = [
    "VALIDATION_ONLY",
    "RESTRICTED_SUBPROCESS",
    "OS_ISOLATED",
    "OS_ISOLATED_UNPRIVILEGED",
    "OS_ISOLATED_UNPRIVILEGED_SECCOMP",
]

RANK = {p: i for i, p in enumerate(PROFILES)}


def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str).encode()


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


def _git_commit(repo_root: Optional[Path] = None) -> str:
    """Best-effort git commit capture; returns '' when unavailable."""
    try:
        import subprocess
        root = str(repo_root or Path(__file__).resolve().parents[2])
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, timeout=2)
        if r.returncode == 0:
            return r.stdout.strip()
    except Exception:
        pass
    return ""


def make_receipt(*, candidate: Dict[str, Any], task_spec: Dict[str, Any], generation: Any, parent_generation: Any,
                 evaluator_commit: str = "", worker_commit: str = "", policy: Dict[str, Any], required_profile: str,
                 actual_profile: str, controls: Dict[str, Any], execution: Dict[str, Any], result: Dict[str, Any],
                 rejection_reason: Optional[str] = None, repo_root: Optional[Path] = None,
                 created_at: Optional[str] = None, kind: Optional[str] = None) -> Dict[str, Any]:
    """Build a hash-bound execution receipt.

    Backward compatible with v1 schema. Additive fields improve provenance.
    This is NOT an external trust anchor and NOT a governance authorization record.
    """
    code = candidate.get("code") or ""
    cand_body = {k: v for k, v in candidate.items() if k != "code" or candidate.get("kind") != "program"}
    evaluator_commit = evaluator_commit or _git_commit(repo_root)
    worker_commit = worker_commit or evaluator_commit
    created = created_at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    env = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "pid": os.getpid(),
        "uid": os.getuid() if hasattr(os, "getuid") else None,
        "gid": os.getgid() if hasattr(os, "getgid") else None,
    }
    body = {
        "schema": SCHEMA_VERSION,
        "profile_schema": PROFILE_VERSION,
        "receipt_id": uuid.uuid4().hex,
        "created_at": created,
        "candidate": {
            "id": candidate.get("id"),
            "kind": kind or candidate.get("kind"),
            "origin": candidate.get("origin"),
            "code_sha256": sha256_bytes(code.encode()) if candidate.get("kind") == "program" else None,
            "mechanism_sha256": sha256_obj(cand_body),
        },
        "task": {
            **task_spec,
            "task_spec_sha256": sha256_obj(task_spec),
        },
        "generation": generation,
        "parent_generation": parent_generation,
        "evaluator_commit": evaluator_commit,
        "worker_commit": worker_commit,
        "policy": {
            "id": policy.get("id") if isinstance(policy, dict) else None,
            "sha256": sha256_obj(policy) if isinstance(policy, dict) else None,
        },
        "isolation": {
            "required_profile": required_profile,
            "actual_profile": actual_profile,
            "satisfies_required": profile_satisfies(actual_profile, required_profile),
            "controls": controls,
            "controls_sha256": sha256_obj(controls),
        },
        "execution": execution,
        "result": result,
        "result_sha256": sha256_obj(result),
        "environment": env,
        "rejection_reason": rejection_reason,
    }
    receipt_hash = sha256_obj(body)
    body["receipt_hash"] = receipt_hash
    body["signature"] = sign_receipt_hash(receipt_hash)
    return body


def make_attested_receipt(evidence: Dict[str, Any], request: Dict[str, Any], rows: list) -> Dict[str, Any]:
    """Create a receipt for one worker run, only after the parent has verified the worker exchange."""
    body = {
        "schema": ATTESTED_SCHEMA, "profile_schema": PROFILE_VERSION, 
        "repository": REPOSITORY, "receipt_id": request["execution_id"],
        "candidate": {"id": request["mechanism_id"], "code_sha256": evidence["receipt"]["source_sha256"]},
        "tasks": [{"uid": task["uid"], "definition_sha256": sha256_obj(task)} for task in request["tasks"]],
        "generation": request["generation"], "parent_generation": request["parent_generation"],
        "adoption": None, "execution": evidence, **({"pairing": request["pairing"]} if request.get("pairing") else {}), "result": {"rows_sha256": sha256_obj(rows), "rows": len(rows)},
    }
    receipt_hash = sha256_obj(body)
    return {**body, "receipt_hash": receipt_hash, "signature": sign_receipt_hash(receipt_hash)}
