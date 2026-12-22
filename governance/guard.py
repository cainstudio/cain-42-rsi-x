"""Governance boundary guard for legacy/unguarded entrypoints.

This is a defense-in-depth control, NOT a complete security boundary.
A same-user malicious process can still modify code or unset env vars.
Real enforcement requires OS-level isolation + trusted execution path.
"""
from __future__ import annotations
import os, sys

def governance_required() -> bool:
    return os.environ.get("RSIX_REQUIRE_GOVERNANCE", "") == "1"

def require_governance_context(action: str) -> None:
    if governance_required():
        raise SystemExit(
            f"BLOCKED: {action} requires CAIN-42 governance authorization (RSIX_REQUIRE_GOVERNANCE=1). "
            f"Use governance/governed_runner.py or provide an authorized governed execution context."
        )
