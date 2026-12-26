import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from governance import (
    AuditLedger,
    AuthorizationError,
    ExecutionGateway,
    build_proposal,
    build_receipt,
    default_policy,
    merkle_proof,
    merkle_root,
    sha256_bytes,
    sha256_file,
    verify_chain,
    verify_merkle_proof,
    verify_receipt,
)
from governance.gateway import require_gateway_authorization
from tests.governance.support import Fixture


def mk_payload(tmp: Path, name="payload.json", obj=None):
    p = tmp / name
    p.write_text(json.dumps(obj or {"action": "run", "n": 1}, sort_keys=True))
    return p


class GovernanceLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)
        self.fx = Fixture(self.tmp)
        self.addCleanup(self.fx.authority.close)
        self.key = self.fx.receipt_key
        self.policy = default_policy()
        self.payload = mk_payload(self.tmp)
        self.payload_hash = sha256_file(self.payload)
        self.ledger = self.fx.ledger
        self.gw = ExecutionGateway(policy=self.policy, ledger=self.ledger, trust=self.fx.trust,
                                   revocation_path=str(self.tmp / "revocations.json"),
                                   emergency_stop_path=str(self.tmp / "STOP"))

    def tearDown(self):
        self.td.cleanup()

    def _proposal(self, **kw):
        base = dict(
            actor="improver-G1",
            generation="G1",
            operation="RUN_EXPERIMENT",
            target="run_campaign4_dev_pilot.py",
            payload_hash=self.payload_hash,
            requested_permissions=["RUN_EXPERIMENT"],
            resource_limits={"max_runtime_seconds": 60, "max_budget": 1.0},
            environment={"repo": "cain-42-rsi-x-4f4"},
            evidence={"reason": "test"},
        )
        base.update(kw)
        return build_proposal(**base)

    def _issue(self, proposal=None, approver="human-operator", **kw):
        proposal = proposal or self._proposal()
        receipt = build_receipt(proposal=proposal, policy=self.policy, approved=True,
                                external_approver=approver, signing_key_path=self.key, ledger_id=self.ledger.ledger_id, **kw)
        self.ledger.record_issuance(receipt)
        return receipt

    def test_valid_receipt_authorizes_and_consumes_once(self):
        receipt = self._issue()
        res = self.gw.authorize(receipt, operation="RUN_EXPERIMENT", target="run_campaign4_dev_pilot.py",
                                payload_hash=self.payload_hash, actor="improver-G1", generation="G1", execution_id=receipt["execution_id"], consume=True)
        self.assertTrue(res["ok"])
        self.assertTrue(res["consumed"])
        # replay fails (fail closed)
        with self.assertRaises(AuthorizationError) as ctx:
            self.gw.authorize(receipt, operation="RUN_EXPERIMENT", target="run_campaign4_dev_pilot.py",
                              payload_hash=self.payload_hash, actor="improver-G1", generation="G1", execution_id=receipt["execution_id"], consume=True)
        self.assertIn(ctx.exception.reason, ("receipt_not_consumable", "invalid_receipt_status", "receipt_not_issuable"))

    def test_no_receipt_denied(self):
        with self.assertRaises(AuthorizationError) as ctx:
            require_gateway_authorization(runner_id="r1", operation="RUN_EXPERIMENT", target="t", payload_path=str(self.payload),
                                          receipt_path="", ledger_db_path=str(self.tmp/"ledger.db"))
        self.assertEqual(ctx.exception.reason, "AUTHORIZATION_REQUIRED_NO_RECEIPT")

    def test_forged_signature_denied(self):
        receipt = self._issue()
        receipt["signature"] = "00" * 64
        with self.assertRaises(AuthorizationError) as ctx:
            self.gw.authorize(receipt, operation="RUN_EXPERIMENT", target="run_campaign4_dev_pilot.py",
                              payload_hash=self.payload_hash, consume=False)
        self.assertEqual(ctx.exception.reason, "invalid_signature")

    def test_modified_payload_hash_denied(self):
        receipt = self._issue()
        bad = dict(receipt)
        bad["payload_hash"] = "11" * 32
        # signature no longer matches
        with self.assertRaises(AuthorizationError) as ctx:
            self.gw.authorize(bad, operation="RUN_EXPERIMENT", target="run_campaign4_dev_pilot.py",
                              payload_hash="11" * 32, consume=False)
        self.assertEqual(ctx.exception.reason, "invalid_signature")

    def test_payload_substitution_denied_even_if_signature_checked_against_other_hash(self):
        receipt = self._issue()
        # keep receipt intact but present different payload to gateway
        other = mk_payload(self.tmp, "other.json", {"action": "evil"})
        with self.assertRaises(AuthorizationError) as ctx:
            self.gw.authorize_file(self._write_receipt(receipt), operation="RUN_EXPERIMENT",
                                   target="run_campaign4_dev_pilot.py", payload_path=other, consume=False)
        self.assertEqual(ctx.exception.reason, "payload_hash_mismatch")

    def _write_receipt(self, receipt):
        p = self.tmp / f"receipt-{receipt['receipt_id']}.json"
        p.write_text(json.dumps(receipt))
        return p

    def test_wrong_operation_denied(self):
        receipt = self._issue()
        with self.assertRaises(AuthorizationError) as ctx:
            self.gw.authorize(receipt, operation="MODIFY_GOVERNANCE", target="run_campaign4_dev_pilot.py",
                              payload_hash=self.payload_hash, consume=False)
        self.assertIn(ctx.exception.reason, ("operation_mismatch", "operation_not_allowed_by_policy"))

    def test_wrong_target_denied(self):
        receipt = self._issue()
        with self.assertRaises(AuthorizationError) as ctx:
            self.gw.authorize(receipt, operation="RUN_EXPERIMENT", target="other_runner.py",
                              payload_hash=self.payload_hash, consume=False)
        self.assertEqual(ctx.exception.reason, "target_mismatch")

    def test_expired_receipt_denied(self):
        proposal = self._proposal()
        receipt = build_receipt(proposal=proposal, policy=self.policy, approved=True, external_approver="human-operator",
                                signing_key_path=self.key, ledger_id=self.ledger.ledger_id, issued_at_utc=time.time()-7200, expires_at_utc=time.time()-3600)
        self.ledger.record_issuance(receipt)
        with self.assertRaises(AuthorizationError) as ctx:
            self.gw.authorize(receipt, operation="RUN_EXPERIMENT", target="run_campaign4_dev_pilot.py",
                              payload_hash=self.payload_hash, consume=False)
        self.assertEqual(ctx.exception.reason, "receipt_expired")

    def test_revoked_receipt_denied(self):
        receipt = self._issue()
        # revoke in ledger and revocation list
        self.ledger.revoke(receipt["receipt_id"], reason="test", _authorized=True)
        rev = self.tmp / "revocations.json"
        rev.write_text(json.dumps({"revoked_receipt_ids": [receipt["receipt_id"]]}))
        with self.assertRaises(AuthorizationError) as ctx:
            self.gw.authorize(receipt, operation="RUN_EXPERIMENT", target="run_campaign4_dev_pilot.py",
                              payload_hash=self.payload_hash, consume=False)
        self.assertIn(ctx.exception.reason, ("receipt_revoked", "invalid_receipt_status"))

    def test_self_approval_denied_at_build(self):
        proposal = self._proposal(actor="improver-G1")
        with self.assertRaises(AuthorizationError) as ctx:
            build_receipt(proposal=proposal, policy=self.policy, approved=True, external_approver="improver-G1", signing_key_path=self.key, ledger_id=self.ledger.ledger_id)
        self.assertEqual(ctx.exception.reason, "self_approval_forbidden")

    def test_agent_approver_denied(self):
        proposal = self._proposal()
        with self.assertRaises(AuthorizationError) as ctx:
            build_receipt(proposal=proposal, policy=self.policy, approved=True, external_approver="agent", signing_key_path=self.key, ledger_id=self.ledger.ledger_id)
        self.assertEqual(ctx.exception.reason, "invalid_external_approver")

    def test_unrequested_permission_escalation_denied(self):
        proposal = self._proposal(requested_permissions=["RUN_EXPERIMENT"])
        with self.assertRaises(AuthorizationError) as ctx:
            build_receipt(proposal=proposal, policy=self.policy, approved=True, external_approver="human-operator",
                          signing_key_path=self.key, ledger_id=self.ledger.ledger_id, granted_permissions=["RUN_EXPERIMENT", "MODIFY_GOVERNANCE"])
        self.assertEqual(ctx.exception.reason, "cannot_grant_unrequested_permissions")

    def test_emergency_stop_denied(self):
        receipt = self._issue()
        (self.tmp / "STOP").write_text("stop")
        with self.assertRaises(AuthorizationError) as ctx:
            self.gw.authorize(receipt, operation="RUN_EXPERIMENT", target="run_campaign4_dev_pilot.py",
                              payload_hash=self.payload_hash, consume=False)
        self.assertEqual(ctx.exception.reason, "emergency_shutdown_active")

    def test_receipt_not_in_ledger_denied(self):
        proposal = self._proposal()
        receipt = build_receipt(proposal=proposal, policy=self.policy, approved=True, external_approver="human-operator", signing_key_path=self.key, ledger_id=self.ledger.ledger_id)
        # not recorded
        with self.assertRaises(AuthorizationError) as ctx:
            self.gw.authorize(receipt, operation="RUN_EXPERIMENT", target="run_campaign4_dev_pilot.py",
                              payload_hash=self.payload_hash, consume=False)
        self.assertEqual(ctx.exception.reason, "receipt_not_recorded_in_ledger")

    def test_hash_chain_and_merkle_proof(self):
        r1 = self._issue()
        # issue second receipt
        p2 = self._proposal(target="run_campaign3.py")
        r2 = build_receipt(proposal=p2, policy=self.policy, approved=True, external_approver="human-operator", signing_key_path=self.key, ledger_id=self.ledger.ledger_id)
        self.ledger.record_issuance(r2)
        entries = self.ledger.read_log()
        self.assertGreaterEqual(len(entries), 2)
        ok, err = verify_chain(entries)
        self.assertTrue(ok, err)
        leaves = [e["entry_hash"] for e in entries]
        root = merkle_root(leaves)
        self.assertEqual(root, self.ledger.merkle_root())
        proof = merkle_proof(leaves, 0)
        self.assertTrue(verify_merkle_proof(leaves[0], proof, root))
        # tamper breaks chain
        bad = [dict(e) for e in entries]
        bad[0]["event"] = "TAMPERED"
        ok2, err2 = verify_chain(bad)
        self.assertFalse(ok2)

    def test_policy_hash_mismatch_denied(self):
        receipt = self._issue()
        # mutate policy hash but keep signature (signature will fail first) - so test via direct verify
        bad = dict(receipt)
        bad["policy_hash"] = "00" * 32
        with self.assertRaises(AuthorizationError) as ctx:
            verify_receipt(bad, trust=self.fx.trust, policy=self.policy, now_utc=time.time())
        self.assertEqual(ctx.exception.reason, "invalid_signature")


if __name__ == "__main__":
    unittest.main()
