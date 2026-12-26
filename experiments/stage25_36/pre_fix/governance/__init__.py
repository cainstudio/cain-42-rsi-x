"""CAIN-42 RSI-X governance layer.

Default-deny authorization. No authorization -> no execution.
"""
from .receipt import (
    AuthorizationError,
    Proposal,
    Policy,
    canonical_json,
    sha256_bytes,
    sha256_file,
    sign_payload,
    verify_signature,
    build_receipt,
    verify_receipt,
    build_proposal,
    default_policy,
    load_trusted_key,
    load_revocations,
    check_emergency_stop,
)
from .ledger import AuditLedger, verify_chain, merkle_root, merkle_proof, verify_merkle_proof
from .gateway import ExecutionGateway, require_gateway_authorization, load_receipt

__all__ = [
    "AuthorizationError","Proposal","Policy","canonical_json","sha256_bytes","sha256_file",
    "sign_payload","verify_signature","build_receipt","verify_receipt","build_proposal","default_policy",
    "load_trusted_key","load_revocations","check_emergency_stop",
    "AuditLedger","verify_chain","merkle_root","merkle_proof","verify_merkle_proof",
    "ExecutionGateway","require_gateway_authorization","load_receipt",
]
