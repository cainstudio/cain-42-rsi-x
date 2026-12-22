"""What happened to a receipt? Every answer except UNUSED requires a new authorization to act again."""
from __future__ import annotations

from typing import Any, Dict

from .execution_state import get_execution
from .ledger import AuditLedger


def recover(ledger: AuditLedger, receipt_id: str) -> Dict[str, Any]:
    """COMPLETED, FAILED, REVOKED, UNUSED or INDETERMINATE. Raises if the ledger itself cannot be trusted."""
    state, ex = ledger.status(receipt_id), None
    if state == "CONSUMED":
        xid = next(e["execution_id"] for e in ledger.read_log() if e.get("receipt_id") == receipt_id)
        ex = get_execution(ledger.db_path, xid)
        outcome = {"COMPLETED": "COMPLETED", "FAILED": "FAILED", "REJECTED": "FAILED"}.get((ex or {}).get("state"), "INDETERMINATE")
    else:
        outcome = {"ISSUED": "UNUSED", "REVOKED": "REVOKED"}.get(state, "INDETERMINATE")
    return {"receipt_id": receipt_id, "outcome": outcome, "ledger_state": state,
            "execution_state": (ex or {}).get("state"), "new_authorization_required": outcome != "UNUSED",
            "manual_inspection_required": outcome == "INDETERMINATE"}
