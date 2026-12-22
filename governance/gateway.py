from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from .checkpoint import SocketAnchor
from .ledger import AuditLedger
from .receipt import (
    AuthorizationError,
    Policy,
    check_emergency_stop,
    default_policy,
    load_revocations,
    sha256_file,
    verify_receipt,
)
from .signing import TrustStore


class ExecutionGateway:
    """Default-deny execution gateway.

    No valid, unexpired, unrevoked, unconsumed, scope-matching receipt => no execution.
    There is no mode without a ledger, and none without an anchor: both would allow undetected replay.
    """

    def __init__(
        self,
        *,
        policy: Optional[Policy] = None,
        ledger: Optional[AuditLedger] = None,
        trust: Optional[TrustStore] = None,
        revocation_path: Optional[str] = None,
        emergency_stop_path: Optional[str] = None,
    ):
        self.policy = policy or default_policy()
        self.ledger = ledger
        self.trust = trust
        self.revocation_path = revocation_path
        self.emergency_stop_path = emergency_stop_path

    def _revocations(self) -> set[str]:
        return load_revocations(self.revocation_path)

    def _check_stop(self) -> None:
        check_emergency_stop(self.emergency_stop_path)

    def authorize(
        self,
        receipt: Dict[str, Any],
        *,
        operation: str,
        target: str,
        payload_hash: str,
        actor: Optional[str] = None,
        generation: Optional[str] = None,
        execution_id: Optional[str] = None,
        now_utc: Optional[float] = None,
        consume: bool = True,
        evidence_hash: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Validate a receipt and use it up for the one execution it names. Fail closed.

        consume=False only validates: the result then has authorized=False and permits nothing.
        """
        self._check_stop()
        if self.trust is None:
            raise AuthorizationError("AUTHORIZATION_REQUIRED_NO_TRUST_STORE")
        if self.ledger is None:
            raise AuthorizationError("AUTHORIZATION_REQUIRED_NO_LEDGER")
        if self.ledger.anchor is None:
            raise AuthorizationError("AUTHORIZATION_REQUIRED_NO_CHECKPOINT_ANCHOR")
        op = operation.strip().upper()
        if self.policy.default_deny and op not in set(self.policy.allowed_operations):
            raise AuthorizationError("operation_not_allowed_by_policy", {"operation": op})

        revoked = self._revocations()
        verified = verify_receipt(
            receipt,
            trust=self.trust,
            policy=self.policy,
            now_utc=now_utc,
            revoked_ids=revoked,
            expected_operation=op,
            expected_target=target,
            expected_payload_hash=payload_hash,
            expected_actor=actor,
            expected_generation=generation,
            expected_execution_id=execution_id,
            expected_ledger_id=self.ledger.ledger_id,
            require_status="ISSUED",
        )

        # Enforce resource limits are present (gateway can check basic bounds; callers enforce runtime)
        limits = receipt.get("resource_limits")
        if not isinstance(limits, dict):
            raise AuthorizationError("missing_resource_limits")

        rid = str(receipt["receipt_id"])
        ledger_status = self.ledger.status(rid)  # also checks the whole ledger against its checkpoint
        if ledger_status is None:
            raise AuthorizationError("receipt_not_recorded_in_ledger", {"receipt_id": rid})
        if ledger_status != "ISSUED":
            raise AuthorizationError("receipt_not_issuable", {"receipt_id": rid, "ledger_status": ledger_status})
        if consume:
            if not execution_id:
                raise AuthorizationError("AUTHORIZATION_REQUIRED_NO_EXECUTION_ID")
            self.ledger.consume(receipt, execution_id=execution_id, evidence_hash=evidence_hash)

        return {
            "ok": True,
            "authorized": bool(consume),
            "validated": True,
            "consumed": bool(consume),
            "execution_id": receipt["execution_id"],
            "receipt_id": rid,
            "proposal_id": receipt.get("proposal_id"),
            "operation": op,
            "target": target,
            "payload_hash": payload_hash,
            "policy_hash": self.policy.policy_hash,
            "ledger_status_after": "CONSUMED" if consume else ledger_status,
        }

    def authorize_file(
        self,
        receipt_path: str | Path,
        *,
        operation: str,
        target: str,
        payload_path: str | Path,
        actor: Optional[str] = None,
        generation: Optional[str] = None,
        execution_id: Optional[str] = None,
        now_utc: Optional[float] = None,
        consume: bool = True,
        evidence_hash: Optional[str] = None,
    ) -> Dict[str, Any]:
        p = Path(receipt_path)
        if not p.is_file():
            raise AuthorizationError("receipt_file_not_found", {"path": str(p)})
        try:
            receipt = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            raise AuthorizationError("malformed_receipt_file", {"path": str(p)})
        payload_hash = sha256_file(payload_path)
        return self.authorize(
            receipt,
            operation=operation,
            target=target,
            payload_hash=payload_hash,
            actor=actor,
            generation=generation,
            execution_id=execution_id,
            now_utc=now_utc,
            consume=consume,
            evidence_hash=evidence_hash,
        )


def load_receipt(path: str | Path) -> Dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        raise AuthorizationError("receipt_file_not_found", {"path": str(p)})
    try:
        obj = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        raise AuthorizationError("malformed_receipt_file")
    if not isinstance(obj, dict):
        raise AuthorizationError("receipt_not_dict")
    return obj


def open_gateway(*, ledger_db_path: str = "", trust_store_path: str = "", checkpoint_socket: str = "",
                 policy: Optional[Policy] = None) -> ExecutionGateway:
    """The gateway used by real runs: public keys from the trust store, ledger anchored in another process."""
    lp = ledger_db_path or os.environ.get("CAIN42_LEDGER_DB_PATH", "").strip()
    if not lp:
        raise AuthorizationError("AUTHORIZATION_REQUIRED_NO_LEDGER")
    trust = TrustStore.load(trust_store_path or os.environ.get("CAIN42_TRUST_STORE_PATH", "/etc/cain42/trust_store.json").strip())
    sock = checkpoint_socket or os.environ.get("CAIN42_CHECKPOINT_SOCKET", "").strip()
    if not sock:
        raise AuthorizationError("AUTHORIZATION_REQUIRED_NO_CHECKPOINT_ANCHOR")
    return ExecutionGateway(policy=policy or default_policy(), trust=trust,
                            ledger=AuditLedger(lp, anchor=SocketAnchor(sock, trust)))


def require_gateway_authorization(
    *,
    runner_id: str,
    operation: str,
    target: str,
    payload_path: str,
    receipt_path: str = "",
    ledger_db_path: str = "",
    policy: Optional[Policy] = None,
    actor: Optional[str] = None,
    generation: Optional[str] = None,
    execution_id: str = "",
    consume: bool = True,
) -> Dict[str, Any]:
    """Fail-closed entrypoint guard. No receipt => no execution."""
    check_emergency_stop()
    rp = receipt_path or os.environ.get("CAIN42_RECEIPT_PATH", "").strip()
    if not rp:
        raise AuthorizationError("AUTHORIZATION_REQUIRED_NO_RECEIPT", {"runner_id": runner_id, "operation": operation, "target": target})
    gw = open_gateway(ledger_db_path=ledger_db_path, policy=policy)
    return gw.authorize_file(
        rp,
        operation=operation,
        target=target,
        payload_path=payload_path,
        actor=actor,
        generation=generation,
        execution_id=execution_id or os.environ.get("CAIN42_EXECUTION_ID", "").strip() or None,
        consume=consume,
    )
