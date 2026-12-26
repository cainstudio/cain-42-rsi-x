"""Fail-closed runner guard for CAIN-42 RSI-X.

NO AUTHORIZATION -> NO EXECUTION.
Call require_runner_authorization(...) before any protected compute or state mutation.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from .gateway import open_gateway
from .receipt import AuthorizationError, check_emergency_stop


def _deny(reason: str, **details: Any) -> None:
    payload = {"ok": False, "authorized": False, "executed": False, "error": reason, **details}
    print(json.dumps(payload, sort_keys=True), file=sys.stderr)
    raise SystemExit(2)


def require_runner_authorization(
    *,
    runner_id: str,
    operation: str = "RUN_EXPERIMENT",
    target: Optional[str] = None,
    argv: Optional[list[str]] = None,
) -> Dict[str, Any]:
    """Fail-closed. Requires CAIN42_RECEIPT_PATH, CAIN42_LEDGER_DB_PATH, CAIN42_EXECUTION_ID,
    CAIN42_CHECKPOINT_SOCKET and a trust store of public keys outside the repo."""
    check_emergency_stop()
    target = target or runner_id
    receipt_path = os.environ.get("CAIN42_RECEIPT_PATH", "").strip()
    ledger_db = os.environ.get("CAIN42_LEDGER_DB_PATH", "").strip()
    payload_path = os.environ.get("CAIN42_AUTH_PAYLOAD_PATH", "").strip()  # bound payload (script/config)
    actor = os.environ.get("CAIN42_ACTOR", "").strip() or None
    generation = os.environ.get("CAIN42_GENERATION", "").strip() or None

    if not receipt_path:
        _deny("AUTHORIZATION_REQUIRED_NO_RECEIPT", runner_id=runner_id, operation=operation, target=target)
    if not ledger_db:
        _deny("AUTHORIZATION_REQUIRED_NO_LEDGER", runner_id=runner_id, operation=operation, target=target)
    if not payload_path:
        # default bind to the runner file itself
        payload_path = str(Path(target).resolve()) if Path(target).exists() else ""
    if not payload_path or not Path(payload_path).is_file():
        _deny("AUTHORIZATION_REQUIRED_NO_PAYLOAD_BINDING", runner_id=runner_id, operation=operation, target=target)

    try:
        gw = open_gateway(ledger_db_path=ledger_db)
        result = gw.authorize_file(
            receipt_path,
            operation=operation,
            target=target,
            payload_path=payload_path,
            actor=actor,
            generation=generation,
            execution_id=os.environ.get("CAIN42_EXECUTION_ID", "").strip() or None,
            consume=True,
        )
        try:
            from .auth_context import AuthContext, set_auth_context
            set_auth_context(AuthContext(
                receipt_id=str(result.get('receipt_id','')),
                operation=operation,
                target=target,
                payload_hash=str(result.get('payload_hash','')),
                actor=actor or '',
                generation=generation or '',
            ))
        except Exception:
            _deny('authorization_context_set_failed', runner_id=runner_id)
        return result
    except AuthorizationError as exc:
        _deny(exc.reason, **exc.details)
    except SystemExit:
        raise
    except Exception as exc:
        _deny("authorization_internal_error_fail_closed", error_type=type(exc).__name__)
    return {}  # unreachable
