"""Execution gateway (MCPGate-style enforcement point for RSI-X).

NO AUTHORIZATION -> NO EXECUTION.
The gateway validates signed receipts, enforces scope/limits, and records outcomes.
It does NOT hold the governor private key.
"""
from __future__ import annotations
import json, os, signal, time, resource, traceback
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from .crypto import hash_obj, verify_obj, pub_from_hex
from .ledger import AuditLedger


class GatewayError(Exception):
    pass


class AuthorizationError(GatewayError):
    pass


def _parse_iso(ts: str) -> float:
    # Parse "YYYY-MM-DDTHH:MM:SSZ"
    return time.mktime(time.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")) - time.timezone


class ExecutionGateway:
    def __init__(self, *, gateway_id: str, trusted_governor_pubkeys: Dict[str, str],
                 ledger: AuditLedger, revocations_path: Path):
        """
        trusted_governor_pubkeys: mapping governor_id -> pubkey_hex (trust roots).
        The gateway refuses receipts signed by unknown governors.
        """
        self.gateway_id = gateway_id
        self.trusted_governor_pubkeys = dict(trusted_governor_pubkeys)
        self.ledger = ledger
        self.revocations_path = Path(revocations_path)
        self.nonces_path = Path(revocations_path).with_name("used_nonces.json")
        self._used_receipt_nonces: set = set(self._load_used_nonces())

    def _load_used_nonces(self) -> list:
        if not self.nonces_path.exists():
            # best-effort: recover from ledger so nonce replay protection survives process restart
            nonces = []
            for e in getattr(self.ledger, "entries", []):
                if e.get("event_type") in ("EXECUTION_STARTED", "EXECUTION_DENIED"):
                    body = e.get("body") or {}
                    # no nonce stored historically; keep empty
            return []
        try:
            data = json.loads(self.nonces_path.read_text())
            return list(data.get("used_nonces", []))
        except Exception:
            raise AuthorizationError("DENY: nonce state unreadable (fail closed)")

    def _persist_nonce(self, nonce: str) -> None:
        used = set(self._load_used_nonces())
        used.add(nonce)
        self.nonces_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.nonces_path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"used_nonces": sorted(used)}, indent=2) + "\n")
        tmp.replace(self.nonces_path)

    def _load_revocations(self) -> set:
        if not self.revocations_path.exists():
            return set()
        try:
            data = json.loads(self.revocations_path.read_text())
            return set(data.get("revoked_receipt_ids", []))
        except Exception:
            # fail closed on unreadable revocation state
            raise AuthorizationError("DENY: revocation state unreadable (fail closed)")

    def validate_receipt(self, receipt: Dict[str, Any], *, action: str, target: str, payload: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate receipt for an exact action/target/payload. Fail closed."""
        if not isinstance(receipt, dict):
            return False, "DENY: receipt is not an object"
        required = ["schema","receipt_id","proposal_id","proposal_hash","decision_id","actor","generation",
                    "action","target","payload_hash","policy_version","policy_hash","granted_permissions",
                    "resource_limits","issued_at","expires_at","nonce","governor","governor_pubkey_hex",
                    "execution_status","signature"]
        missing = [k for k in required if k not in receipt]
        if missing:
            return False, f"DENY: receipt missing fields: {missing}"

        if receipt.get("schema") != "cain42.rsix.receipt.v1":
            return False, "DENY: unknown receipt schema"
        if receipt.get("execution_status") != "AUTHORIZED":
            return False, f"DENY: receipt execution_status is {receipt.get('execution_status')!r}, not AUTHORIZED"

        # Trust root: governor must be known and pubkey must match
        gov = receipt.get("governor")
        pub_hex = receipt.get("governor_pubkey_hex")
        trusted = self.trusted_governor_pubkeys.get(gov)
        if not trusted:
            return False, f"DENY: untrusted governor {gov!r}"
        if trusted != pub_hex:
            return False, "DENY: governor pubkey does not match trusted root"

        # Signature verification
        receipt_body = {k: v for k, v in receipt.items() if k != "signature"}
        try:
            pub = pub_from_hex(pub_hex)
        except Exception:
            return False, "DENY: invalid governor public key"
        if not verify_obj(pub, receipt_body, receipt.get("signature", "")):
            return False, "DENY: invalid receipt signature"

        # Expiration
        try:
            exp = _parse_iso(receipt["expires_at"])
        except Exception:
            return False, "DENY: invalid expires_at"
        now = time.time()
        # issued_at sanity
        try:
            issued = _parse_iso(receipt["issued_at"])
        except Exception:
            return False, "DENY: invalid issued_at"
        if now > exp:
            return False, "DENY: receipt expired"
        if issued > now + 60:
            return False, "DENY: receipt issued in the future (clock skew/replay defense)"

        # Revocation
        revoked = self._load_revocations()
        if receipt["receipt_id"] in revoked:
            return False, "DENY: receipt revoked"

        # Replay (nonce) - in-memory + durable
        if receipt["nonce"] in self._used_receipt_nonces:
            return False, "DENY: receipt nonce already used (replay)"
        try:
            if receipt["nonce"] in set(self._load_used_nonces()):
                return False, "DENY: receipt nonce already used (replay durable)"
        except Exception:
            return False, "DENY: nonce state unreadable (fail closed)"

        # Exact scope binding
        if receipt.get("action") != action:
            return False, f"DENY: action mismatch (receipt={receipt.get('action')!r} requested={action!r})"
        if receipt.get("target") != target:
            return False, f"DENY: target mismatch (receipt={receipt.get('target')!r} requested={target!r})"

        actual_payload_hash = hash_obj(payload)
        if receipt.get("payload_hash") != actual_payload_hash:
            return False, "DENY: payload_hash mismatch (payload substitution detected)"

        # Permission check
        granted = receipt.get("granted_permissions") or []
        expected_perm = f"{action}:{target}"
        if expected_perm not in granted and f"{action}:*" not in granted:
            return False, f"DENY: action not in granted permissions: {granted!r}"

        return True, "ALLOW: receipt valid"

    def execute(self, *, receipt: Dict[str, Any], action: str, target: str, payload: Dict[str, Any],
                fn: Callable[[], Any]) -> Dict[str, Any]:
        """Validate receipt then execute fn. Fail closed. Records outcome."""
        ok, reason = self.validate_receipt(receipt, action=action, target=target, payload=payload)
        if not ok:
            self.ledger.append("EXECUTION_DENIED", {
                "receipt_id": receipt.get("receipt_id") if isinstance(receipt, dict) else None,
                "action": action, "target": target,
                "payload_hash": hash_obj(payload) if isinstance(payload, dict) else None,
                "reason": reason,
            }, actor=self.gateway_id, ref=f"exec-denied:{receipt.get('receipt_id') if isinstance(receipt, dict) else 'none'}")
            raise AuthorizationError(reason)

        # Mark nonce used before execution to prevent replay race (durable + in-memory)
        if receipt["nonce"] in self._used_receipt_nonces or receipt["nonce"] in set(self._load_used_nonces()):
            self.ledger.append("EXECUTION_DENIED", {
                "receipt_id": receipt["receipt_id"], "action": action, "target": target,
                "payload_hash": receipt.get("payload_hash"), "reason": "DENY: receipt nonce already used (replay durable check)",
            }, actor=self.gateway_id, ref=f"exec-denied:{receipt['receipt_id']}")
            raise AuthorizationError("DENY: receipt nonce already used (replay durable check)")
        self._used_receipt_nonces.add(receipt["nonce"])
        self._persist_nonce(receipt["nonce"])

        limits = receipt.get("resource_limits") or {}
        max_runtime = int(limits.get("max_runtime_seconds", 300))
        max_runtime = max(1, min(max_runtime, 3600))

        start = time.time()
        start_ru = resource.getrusage(resource.RUSAGE_SELF)
        exec_ref = f"exec:{receipt['receipt_id']}:{int(start*1000)}"
        self.ledger.append("EXECUTION_STARTED", {
            "receipt_id": receipt["receipt_id"], "action": action, "target": target,
            "payload_hash": receipt["payload_hash"], "max_runtime_seconds": max_runtime,
        }, actor=self.gateway_id, ref=exec_ref)

        # Enforce wall-clock timeout (POSIX main thread). Fail closed on timeout.
        def _alarm_handler(signum, frame):
            raise TimeoutError(f"resource limit exceeded: max_runtime_seconds={max_runtime}")
        old_handler = signal.signal(signal.SIGALRM, _alarm_handler)
        signal.alarm(max_runtime)
        status = "EXECUTED"
        result = None
        error = None
        try:
            result = fn()
        except Exception as e:
            status = "FAILED"
            error = {"type": type(e).__name__, "message": str(e), "traceback": traceback.format_exc(limit=20)}
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old_handler)

        end = time.time()
        end_ru = resource.getrusage(resource.RUSAGE_SELF)
        usage = {
            "wall_seconds": round(end - start, 6),
            "cpu_user_seconds": round(end_ru.ru_utime - start_ru.ru_utime, 6),
            "cpu_sys_seconds": round(end_ru.ru_stime - start_ru.ru_stime, 6),
            "max_rss_kb": int(end_ru.ru_maxrss),
        }

        # Enforce runtime after the fact too (defense in depth)
        if usage["wall_seconds"] > max_runtime + 1:
            status = "FAILED_LIMIT"
            error = {"type": "ResourceLimitExceeded", "message": f"wall_seconds {usage['wall_seconds']} > {max_runtime}"}

        self.ledger.append("EXECUTION_COMPLETED", {
            "receipt_id": receipt["receipt_id"], "action": action, "target": target,
            "payload_hash": receipt["payload_hash"], "status": status,
            "resource_usage": usage, "error": error,
        }, actor=self.gateway_id, ref=exec_ref)

        return {
            "status": status,
            "receipt_id": receipt["receipt_id"],
            "action": action,
            "target": target,
            "resource_usage": usage,
            "result": result,
            "error": error,
        }
