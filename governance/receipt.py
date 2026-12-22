from __future__ import annotations

import hashlib
import json
import os
import secrets
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_APPROVERS = frozenset({
    "", "agent", "self", "research_agent", "ai", "bot", "auto", "autonomous",
    "system", "unknown", "none", "null", "improver",
})

PROTECTED_OPERATIONS = frozenset({
    "RUN_EXPERIMENT", "MODIFY_STATE", "MODIFY_POLICY", "MODIFY_GOVERNANCE",
    "PROMOTE_GENERATION", "INHERIT_GENERATION", "ACCESS_TRANSFER_HOLDOUT",
    "MODIFY_EVALUATOR", "MODIFY_BASELINE", "PUBLISH_EVIDENCE", "ROLLBACK",
    "CHANGE_PERMISSIONS", "EXECUTE_RUNNER", "WRITE_EVIDENCE",
})


class AuthorizationError(PermissionError):
    """Fail-closed authorization error."""

    def __init__(self, reason: str, details: Optional[Dict[str, Any]] = None):
        self.reason = reason
        self.details = details or {}
        payload = {"ok": False, "authorized": False, "error": reason, **self.details}
        super().__init__(json.dumps(payload, sort_keys=True))


def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    p = Path(path)
    if not p.is_file():
        raise AuthorizationError("payload_file_not_found", {"path": str(p)})
    return sha256_bytes(p.read_bytes())


def _is_inside_repo(path: Path) -> bool:
    try:
        path.resolve().relative_to(REPO_ROOT.resolve())
        return True
    except ValueError:
        return False


def load_revocations(rev_path: Optional[str] = None) -> set[str]:
    """A missing list is an error: otherwise deleting the file would silently un-revoke receipts."""
    p_str = (rev_path or os.environ.get("CAIN42_AUTH_REVOCATION_LIST", "/etc/cain42_auth_revocations.json")).strip()
    p = Path(p_str) if p_str else None
    if p is None or not p.is_file():
        raise AuthorizationError("revocation_list_missing_fail_closed", {"path": p_str})
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        ids = data.get("revoked_receipt_ids", data.get("revoked_auth_ids", []))
        if not isinstance(ids, list):
            raise ValueError("revocation list not a list")
        return {str(x) for x in ids}
    except Exception as exc:
        raise AuthorizationError("revocation_list_corrupt_fail_closed", {"error_type": type(exc).__name__})


def check_emergency_stop(stop_path: Optional[str] = None) -> None:
    p = (stop_path or os.environ.get("CAIN42_EMERGENCY_STOP_FILE", "/etc/cain42_emergency_stop")).strip()
    if p and Path(p).exists():
        raise AuthorizationError("emergency_shutdown_active", {"stop_file": p})


@dataclass(frozen=True)
class Policy:
    policy_id: str
    version: str
    default_deny: bool = True
    allowed_operations: List[str] = field(default_factory=list)
    protected_operations: List[str] = field(default_factory=lambda: sorted(PROTECTED_OPERATIONS))
    max_budget: float = 0.0
    max_duration_seconds: int = 0
    require_external_approver: bool = True
    require_payload_hash: bool = True
    require_receipt: bool = True
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @property
    def policy_hash(self) -> str:
        return sha256_bytes(canonical_json(self.to_dict()))


def default_policy() -> Policy:
    return Policy(
        policy_id="cain42-rsix-governance",
        version="1.0.0",
        default_deny=True,
        allowed_operations=sorted(PROTECTED_OPERATIONS),
        protected_operations=sorted(PROTECTED_OPERATIONS),
        max_budget=0.0,
        max_duration_seconds=0,
        require_external_approver=True,
        require_payload_hash=True,
        require_receipt=True,
        notes="Default-deny. Every protected action requires an externally signed, exact-scope receipt.",
    )


@dataclass(frozen=True)
class Proposal:
    proposal_id: str
    actor: str
    generation: str
    operation: str
    target: str
    payload_hash: str
    requested_permissions: List[str]
    resource_limits: Dict[str, Any]
    environment: Dict[str, Any]
    dependencies: List[str]
    evidence: Dict[str, Any]
    created_at_utc: float
    nonce: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def digest(self) -> str:
        return sha256_bytes(canonical_json(self.to_dict()))


def build_proposal(
    *,
    actor: str,
    generation: str,
    operation: str,
    target: str,
    payload_hash: str,
    requested_permissions: List[str],
    resource_limits: Dict[str, Any],
    environment: Optional[Dict[str, Any]] = None,
    dependencies: Optional[List[str]] = None,
    evidence: Optional[Dict[str, Any]] = None,
    created_at_utc: Optional[float] = None,
    nonce: Optional[str] = None,
    proposal_id: Optional[str] = None,
) -> Proposal:
    created = float(time.time() if created_at_utc is None else created_at_utc)
    n = nonce or secrets.token_urlsafe(24)
    pid = proposal_id or f"prop-{sha256_bytes((actor + generation + operation + target + payload_hash + n).encode())[:24]}"
    return Proposal(
        proposal_id=pid,
        actor=actor,
        generation=generation,
        operation=operation.strip().upper(),
        target=target,
        payload_hash=payload_hash,
        requested_permissions=sorted(set(requested_permissions)),
        resource_limits=dict(resource_limits),
        environment=dict(environment or {}),
        dependencies=list(dependencies or []),
        evidence=dict(evidence or {}),
        created_at_utc=created,
        nonce=n,
    )


REQUIRED_RECEIPT_FIELDS = (
    "receipt_id", "proposal_id", "actor", "generation_identity", "operation", "target",
    "payload_hash", "policy_id", "policy_version", "policy_hash", "granted_permissions",
    "resource_limits", "issued_at_utc", "expires_at_utc", "nonce", "external_approver",
    "signature_alg", "signature", "status", "evidence_refs", "decision",
    "receipt_version", "execution_id", "ledger_id", "signer_key_id", "proposal_digest",
)

RECEIPT_TYPE = "cain42.execution_receipt.v2"
RECEIPT_VERSION = 2
SIGNATURE_ALG = "Ed25519"


def build_receipt(
    *,
    proposal: Proposal,
    policy: Policy,
    approved: bool,
    external_approver: str,
    signing_key_path: str | Path,
    ledger_id: str,
    execution_id: Optional[str] = None,
    granted_permissions: Optional[List[str]] = None,
    resource_limits: Optional[Dict[str, Any]] = None,
    issued_at_utc: Optional[float] = None,
    expires_at_utc: Optional[float] = None,
    evidence_refs: Optional[List[str]] = None,
    receipt_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Sign a receipt for exactly one execution, usable with exactly one ledger."""
    from . import signing
    if not approved:
        raise AuthorizationError("build_receipt_called_for_unapproved_proposal")
    approver = str(external_approver).strip()
    if approver.lower() in FORBIDDEN_APPROVERS:
        raise AuthorizationError("invalid_external_approver", {"approver": approver})
    if proposal.actor.strip().lower() == approver.lower():
        raise AuthorizationError("self_approval_forbidden")
    issued = float(time.time() if issued_at_utc is None else issued_at_utc)
    expires = float(issued + 3600 if expires_at_utc is None else expires_at_utc)
    if expires <= issued:
        raise AuthorizationError("invalid_expiry")
    perms = sorted(set(granted_permissions if granted_permissions is not None else proposal.requested_permissions))
    # fail closed: cannot grant permissions not requested
    requested = set(proposal.requested_permissions)
    extra = [p for p in perms if p not in requested]
    if extra:
        raise AuthorizationError("cannot_grant_unrequested_permissions", {"extra": extra})
    limits = dict(resource_limits if resource_limits is not None else proposal.resource_limits)
    rid = receipt_id or f"rcpt-{sha256_bytes((proposal.proposal_id + approver + str(issued) + proposal.nonce).encode())[:24]}"
    body: Dict[str, Any] = {
        "receipt_id": rid,
        "proposal_id": proposal.proposal_id,
        "actor": proposal.actor,
        "generation_identity": proposal.generation,
        "operation": proposal.operation,
        "target": proposal.target,
        "payload_hash": proposal.payload_hash,
        "policy_id": policy.policy_id,
        "policy_version": policy.version,
        "policy_hash": policy.policy_hash,
        "granted_permissions": perms,
        "resource_limits": limits,
        "issued_at_utc": issued,
        "expires_at_utc": expires,
        "nonce": proposal.nonce,
        "external_approver": approver,
        "receipt_version": RECEIPT_VERSION,
        "execution_id": execution_id or f"exec-{secrets.token_hex(16)}",
        "ledger_id": ledger_id,
        "signature_alg": SIGNATURE_ALG,
        "signer_key_id": signing.key_id(signing.public_key(signing_key_path)),
        "status": "ISSUED",
        "evidence_refs": list(evidence_refs or []),
        "decision": "APPROVED",
        "proposal_digest": proposal.digest(),
    }
    return {**body, "signature": signing.sign(RECEIPT_TYPE, body, signing_key_path)}


def _require_fields(receipt: Dict[str, Any]) -> None:
    if receipt.get("signature_alg") != SIGNATURE_ALG or receipt.get("receipt_version") != RECEIPT_VERSION:
        # Includes every HMAC receipt issued before Stage 25.36: anyone able to verify one could forge one.
        raise AuthorizationError("unsupported_receipt_version_or_algorithm")
    missing = [f for f in REQUIRED_RECEIPT_FIELDS if f not in receipt]
    if missing:
        raise AuthorizationError("missing_required_fields", {"missing": missing})
    if set(receipt) != set(REQUIRED_RECEIPT_FIELDS):
        raise AuthorizationError("unexpected_receipt_fields")


def verify_receipt(
    receipt: Dict[str, Any],
    *,
    trust: Any,
    policy: Optional[Policy] = None,
    now_utc: Optional[float] = None,
    revoked_ids: Optional[set[str]] = None,
    expected_operation: Optional[str] = None,
    expected_target: Optional[str] = None,
    expected_payload_hash: Optional[str] = None,
    expected_actor: Optional[str] = None,
    expected_generation: Optional[str] = None,
    expected_execution_id: Optional[str] = None,
    expected_ledger_id: Optional[str] = None,
    historical: bool = False,
    require_status: str = "ISSUED",
) -> Dict[str, Any]:
    """Check authenticity and scope. Success means "genuine", not "may execute": see ExecutionGateway."""
    if not isinstance(receipt, dict):
        raise AuthorizationError("receipt_not_dict")
    _require_fields(receipt)

    approver = str(receipt.get("external_approver", "")).strip()
    if approver.lower() in FORBIDDEN_APPROVERS:
        raise AuthorizationError("invalid_external_approver")
    actor = str(receipt.get("actor", "")).strip()
    if actor and actor.lower() == approver.lower():
        raise AuthorizationError("self_approval_forbidden")
    if receipt.get("decision") != "APPROVED":
        raise AuthorizationError("receipt_not_approved")

    status = str(receipt.get("status", ""))
    if require_status and status != require_status:
        raise AuthorizationError("invalid_receipt_status", {"status": status, "required": require_status})

    sig = receipt.get("signature")
    body = {k: v for k, v in receipt.items() if k != "signature"}
    now = float(time.time() if now_utc is None else now_utc)
    trust.verify(RECEIPT_TYPE, body, sig, receipt["signer_key_id"], role="receipt",
                 at_utc=float(receipt["issued_at_utc"]) if historical else now,
                 operation=str(receipt["operation"]), principal=approver, historical=historical)

    if policy is not None:
        if receipt.get("policy_id") != policy.policy_id:
            raise AuthorizationError("policy_id_mismatch")
        if receipt.get("policy_version") != policy.version:
            raise AuthorizationError("policy_version_mismatch")
        if receipt.get("policy_hash") != policy.policy_hash:
            raise AuthorizationError("policy_hash_mismatch")

    try:
        issued = float(receipt["issued_at_utc"])
        expires = float(receipt["expires_at_utc"])
    except Exception:
        raise AuthorizationError("invalid_time_fields")
    if expires <= issued:
        raise AuthorizationError("invalid_expiry_window")
    if now < issued - 300:  # small clock skew allowance
        raise AuthorizationError("receipt_not_yet_valid")
    if now > expires:
        raise AuthorizationError("receipt_expired")

    rid = str(receipt.get("receipt_id", ""))
    revoked = set() if revoked_ids is None else revoked_ids
    if rid in revoked:
        raise AuthorizationError("receipt_revoked", {"receipt_id": rid})

    if expected_operation and str(receipt.get("operation", "")).upper() != expected_operation.upper():
        raise AuthorizationError("operation_mismatch", {"expected": expected_operation, "got": receipt.get("operation")})
    if expected_target and str(receipt.get("target")) != str(expected_target):
        raise AuthorizationError("target_mismatch", {"expected": expected_target, "got": receipt.get("target")})
    if expected_payload_hash and str(receipt.get("payload_hash")) != str(expected_payload_hash):
        raise AuthorizationError("payload_hash_mismatch")
    if expected_actor and str(receipt.get("actor")) != str(expected_actor):
        raise AuthorizationError("actor_mismatch")
    if expected_generation and str(receipt.get("generation_identity")) != str(expected_generation):
        raise AuthorizationError("generation_mismatch")

    if expected_execution_id is not None and receipt["execution_id"] != expected_execution_id:
        raise AuthorizationError("execution_identity_mismatch")
    if expected_ledger_id is not None and receipt["ledger_id"] != expected_ledger_id:
        raise AuthorizationError("ledger_identity_mismatch")

    return {"ok": True, "receipt_id": rid, "proposal_id": receipt.get("proposal_id"), "operation": receipt.get("operation"), "target": receipt.get("target")}
