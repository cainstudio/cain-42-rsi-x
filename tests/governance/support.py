"""Throwaway keys, trust store, anchor and ledger for tests. Nothing here is a real authority."""
from pathlib import Path

from governance import AuditLedger, CheckpointAuthority, LocalAnchor, TrustStore, build_proposal, build_receipt, default_policy
from governance.receipt import PROTECTED_OPERATIONS
from governance.signing import generate_key


class Fixture:
    def __init__(self, tmp: Path, principal="human-operator"):
        self.tmp, self.principal = tmp, principal
        self.receipt_key, self.checkpoint_key = tmp / "receipt.pem", tmp / "checkpoint.pem"
        self.trust = TrustStore([])
        self.receipt_kid = self.trust.add(generate_key(self.receipt_key), role="receipt", principal=principal,
                                          operations=sorted(PROTECTED_OPERATIONS))
        self.checkpoint_kid = self.trust.add(generate_key(self.checkpoint_key), role="checkpoint", principal="anchor")
        (tmp / "anchor").mkdir()
        self.authority = CheckpointAuthority(tmp / "anchor", self.checkpoint_key)
        self.anchor = LocalAnchor(self.authority, self.trust)
        self.db = tmp / "ledger.db"
        self.ledger = AuditLedger.create(self.db, anchor=self.anchor)
        (tmp / "revocations.json").write_text('{"revoked_receipt_ids": []}')
        (tmp / "rev.json").write_text('{"revoked_receipt_ids": []}')

    def issue(self, payload_hash, target="run_rsix.py", operation="RUN_EXPERIMENT", record=True, **kw):
        prop = build_proposal(actor="improver-G1", generation="G1", operation=operation, target=target,
                              payload_hash=payload_hash, requested_permissions=[operation], resource_limits={})
        args = {"signing_key_path": self.receipt_key, "ledger_id": self.ledger.ledger_id,
                "external_approver": self.principal, **kw}
        r = build_receipt(proposal=prop, policy=default_policy(), approved=True, **args)
        if record:
            self.ledger.record_issuance(r)
        return r
