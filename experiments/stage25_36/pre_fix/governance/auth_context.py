"""In-process authorization context (same-process boundary only).

NOT a defense against a malicious same-process attacker. It prevents accidental/unauthorized
direct invocation paths by requiring a verified context set by the canonical gateway.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Dict
from .receipt import AuthorizationError

@dataclass(frozen=True)
class AuthContext:
    receipt_id: str
    operation: str
    target: str
    payload_hash: str
    actor: str = ''
    generation: str = ''

_current: Optional[AuthContext] = None

def set_auth_context(ctx: AuthContext) -> None:
    global _current
    _current = ctx

def clear_auth_context() -> None:
    global _current
    _current = None

def get_auth_context() -> Optional[AuthContext]:
    return _current

def require_auth_context(*, operation: str, target: str | None = None) -> AuthContext:
    ctx = _current
    if ctx is None:
        raise AuthorizationError('AUTHORIZATION_REQUIRED_NO_CONTEXT', {'operation': operation, 'target': target})
    if ctx.operation.upper() != operation.upper():
        raise AuthorizationError('OPERATION_CONTEXT_MISMATCH', {'expected': operation, 'got': ctx.operation})
    if target is not None and ctx.target != target:
        raise AuthorizationError('TARGET_CONTEXT_MISMATCH', {'expected': target, 'got': ctx.target})
    return ctx
