"""Governance data models for CAIN-42 RSI-X.

All models are plain dicts serialized as canonical JSON for signing/hashing.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict, field
from typing import Any, Dict, List, Optional
import time

def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

def now_ts() -> float:
    return time.time()

SCHEMA_VERSION = "cain42.rsix.receipt.v1"

# Protected action types (default-deny: only these may be authorized by policy)
PROTECTED_ACTIONS = {
    "RUN_GENERATION_EXPERIMENT",
    "ADOPT_MECHANISM",
    "ADOPT_POLICY",
    "PROMOTE_GENERATION",
    "WRITE_EVIDENCE_ARTIFACT",
    "MODIFY_GOVERNANCE_POLICY",
    "REGISTER_TRUST_ROOT",
    "REVOKE_RECEIPT",
    "PUBLISH_EVIDENCE",
}

# Actions the improver may propose (governance-change is allowed to be proposed but requires separate process)
IMPROVER_PROPOSABLE = {
    "RUN_GENERATION_EXPERIMENT",
    "ADOPT_MECHANISM",
    "ADOPT_POLICY",
    "PROMOTE_GENERATION",
    "WRITE_EVIDENCE_ARTIFACT",
    "PUBLISH_EVIDENCE",
    "MODIFY_GOVERNANCE_POLICY",  # may propose, but policy will require governance-change authorization
}

# Actions that are governance-protected (never self-approved, never by improver alone)
GOVERNANCE_PROTECTED = {
    "MODIFY_GOVERNANCE_POLICY",
    "REGISTER_TRUST_ROOT",
    "REVOKE_RECEIPT",
}


def make_proposal(
    *,
    proposal_id: str,
    actor: str,
    generation: str,
    action: str,
    target: str,
    payload: Dict[str, Any],
    payload_hash: str,
    evidence: Dict[str, Any],
    requested_permissions: List[str],
    resource_limits: Dict[str, Any],
    environment: Dict[str, Any],
    dependencies: List[str],
    nonce: str,
    created_at: str,
) -> Dict[str, Any]:
    return {
        "schema": "cain42.rsix.proposal.v1",
        "proposal_id": proposal_id,
        "actor": actor,
        "generation": generation,
        "action": action,
        "target": target,
        "payload": payload,
        "payload_hash": payload_hash,
        "evidence": evidence,
        "requested_permissions": requested_permissions,
        "resource_limits": resource_limits,
        "environment": environment,
        "dependencies": dependencies,
        "nonce": nonce,
        "created_at": created_at,
    }


def make_decision(
    *,
    decision_id: str,
    proposal_id: str,
    proposal_hash: str,
    actor: str,
    action: str,
    target: str,
    outcome: str,  # APPROVED / REJECTED
    reason: str,
    policy_version: str,
    policy_hash: str,
    governor: str,
    issued_at: str,
    receipt_id: Optional[str] = None,
) -> Dict[str, Any]:
    return {
        "schema": "cain42.rsix.decision.v1",
        "decision_id": decision_id,
        "proposal_id": proposal_id,
        "proposal_hash": proposal_hash,
        "actor": actor,
        "action": action,
        "target": target,
        "outcome": outcome,
        "reason": reason,
        "policy_version": policy_version,
        "policy_hash": policy_hash,
        "governor": governor,
        "issued_at": issued_at,
        "receipt_id": receipt_id,
    }


def make_receipt(
    *,
    receipt_id: str,
    proposal_id: str,
    proposal_hash: str,
    decision_id: str,
    actor: str,
    generation: str,
    action: str,
    target: str,
    payload_hash: str,
    policy_version: str,
    policy_hash: str,
    granted_permissions: List[str],
    resource_limits: Dict[str, Any],
    issued_at: str,
    expires_at: str,
    nonce: str,
    governor: str,
    governor_pubkey_hex: str,
    execution_status: str = "AUTHORIZED",
    evidence_refs: Optional[List[str]] = None,
) -> Dict[str, Any]:
    return {
        "schema": SCHEMA_VERSION,
        "receipt_id": receipt_id,
        "proposal_id": proposal_id,
        "proposal_hash": proposal_hash,
        "decision_id": decision_id,
        "actor": actor,
        "generation": generation,
        "action": action,
        "target": target,
        "payload_hash": payload_hash,
        "policy_version": policy_version,
        "policy_hash": policy_hash,
        "granted_permissions": granted_permissions,
        "resource_limits": resource_limits,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "nonce": nonce,
        "governor": governor,
        "governor_pubkey_hex": governor_pubkey_hex,
        "execution_status": execution_status,
        "evidence_refs": evidence_refs or [],
    }
