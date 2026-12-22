"""Checks that need no root: grants, governance gaps, external custody evidence, claim-registry tampering."""
import json
import shutil
import tempfile
import time
import unittest
from pathlib import Path

from governance import (AuditLedger, ExecutionGateway, build_proposal, build_receipt, default_policy, sha256_file,
                        sign_payload, verify_chain)
from independent_eval import grants
from independent_eval.common import Denied, gen_key, sign_record, verify_record
from independent_eval.external_custody import FIELDS, assess
from scripts.verify_claim_registry import LOCAL, OUTSIDE, verify

ROOT = Path(__file__).resolve().parents[2]


class Tmp(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.tmp = Path(td.name)


class GrantTests(Tmp):
    B = {"dataset_root": "r"}

    def setUp(self):
        super().setUp()
        self.key = self.tmp / "k"
        self.trust = {"authority": gen_key(self.key)}

    def reason(self, rec, **kw):
        a = {"op": "EXPORT_BACKUP", "target": "t", "expected": self.B, **kw}
        try:
            grants.check(rec, self.trust, **a)
            return "ALLOWED"
        except Denied as d:
            return d.reason

    def issue(self, **kw):
        return grants.issue(self.key, **{"op": "EXPORT_BACKUP", "target": "t", "actor": "operator",
                                         "approver": "fixture", "bindings": self.B, **kw})

    def test_scope(self):
        self.assertEqual(self.reason(self.issue()), "ALLOWED")
        self.assertEqual(self.reason(self.issue(), op="NEW_OPERATION"), "operation_not_defined")
        self.assertEqual(self.reason(self.issue(), op="RELEASE_HOLDOUT"), "grant_scope_operation_mismatch")
        self.assertEqual(self.reason(self.issue(), target="u"), "grant_scope_target_mismatch")
        self.assertEqual(self.reason(self.issue(actor="executor")), "grant_actor_mismatch")
        self.assertEqual(self.reason(self.issue(bindings={})), "grant_bindings_incomplete")
        self.assertEqual(self.reason(self.issue(mode="LIVE")), "mode_not_enabled")
        self.assertEqual(self.reason(self.issue(issued_at=time.time() - 9, lifetime=5)), "grant_expired")

    def test_record_types_are_not_interchangeable(self):
        r = sign_record("revocation", self.issue()["body"], "authority", self.key)
        with self.assertRaises(Denied):
            verify_record({**r, "type": "grant"}, "grant", "authority", self.trust)


class ExistingGovernanceGaps(Tmp):
    """Pins known weaknesses of governance/ so the scope audit rests on executed code, not opinion.

    If one of these fails, the weakness was fixed: update GOVERNANCE_SCOPE_AUDIT.md.
    """

    def setUp(self):
        super().setUp()
        self.k, self.p = self.tmp / "k", self.tmp / "p"
        self.k.write_bytes(b"0" * 32)
        self.p.write_text("{}")
        prop = build_proposal(actor="a", generation="G", operation="ACCESS_TRANSFER_HOLDOUT", target="t",
                              payload_hash=sha256_file(self.p), requested_permissions=[], resource_limits={})
        self.r = build_receipt(proposal=prop, policy=default_policy(), approved=True, external_approver="x", key=self.k.read_bytes())

    def gateway(self, ledger):
        return ExecutionGateway(ledger=ledger, key_path=str(self.k), revocation_path=str(self.tmp / "r"),
                                emergency_stop_path=str(self.tmp / "s"))

    def use(self, gw, receipt):
        return gw.authorize(receipt, operation="ACCESS_TRANSFER_HOLDOUT", target="t", payload_hash=sha256_file(self.p))

    def test_gateway_without_ledger_allows_replay(self):
        gw = self.gateway(None)
        self.assertEqual([self.use(gw, self.r)["consumed"] for _ in range(2)], [False, False])

    def test_verifier_key_can_forge(self):
        body = {**{k: v for k, v in self.r.items() if k != "signature"}, "receipt_id": "forged"}
        self.assertTrue(self.use(self.gateway(None), {**body, "signature": sign_payload(body, self.k.read_bytes())})["ok"])

    def test_ledger_tail_truncation_not_detected(self):
        led = AuditLedger(self.tmp / "l.db")
        for i in range(3):
            led.append_event({"event": str(i)})
        led.log_path.write_text("\n".join(led.log_path.read_text().splitlines()[:1]) + "\n")
        self.assertEqual(verify_chain(led.read_log()), (True, None))


class ExternalCustody(Tmp):
    def test_nothing_supplied(self):
        self.assertEqual(assess(self.tmp)["status"], "NOT_ESTABLISHED")

    def test_repository_has_no_external_custodian(self):
        self.assertEqual(assess(ROOT / "experiments/stage25_35/external_custody")["status"], "NOT_ESTABLISHED")

    def test_best_case_still_needs_human_review(self):
        body = {f: "x" for f in FIELDS} | {"project_members_with_access": [], "dataset_roots": {"confirmatory": "0" * 64}}
        (self.tmp / "custodian.pub").write_text(gen_key(self.tmp / "k"))

        def put(b):
            (self.tmp / "attestation.json").write_text(json.dumps(sign_record("custody_attestation", b, "external_custodian", self.tmp / "k")))
            return assess(self.tmp)["status"]
        self.assertEqual(put(body), "EVIDENCE_PRESENT_HUMAN_REVIEW_REQUIRED")
        self.assertEqual(put({**body, "organisation": "cainstudio"}), "NOT_ESTABLISHED")
        self.assertEqual(put({**body, "project_members_with_access": ["root"]}), "NOT_ESTABLISHED")
        self.assertEqual(put({k: v for k, v in body.items() if k != "log_head"}), "NOT_ESTABLISHED")


class ClaimRegistryTamper(Tmp):
    REG = "experiments/stage25_33/CLAIM_REGISTRY.json"
    MAT = "experiments/stage25_35/ADVERSARIAL_TEST_MATRIX.json"

    def setUp(self):
        super().setUp()
        self.root = self.tmp / "repo"
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns(".git", "__pycache__", "raw", "campaign4f10"))

    def edit(self, rel, fn):
        p = self.root / rel
        d = json.loads(p.read_text())
        fn(d)
        p.write_text(json.dumps(d))

    def claim(self, cid, fn):
        self.edit(self.REG, lambda d: fn(next(c for c in d["claims"] if c["id"] == cid)))

    def errors(self):
        return "\n".join(verify(self.root)["errors"])

    def test_untouched(self):
        self.assertEqual(self.errors(), "")

    def test_promoted_scientific_status(self):
        self.claim("full_rsi_x_closure", lambda c: c.update(status="SUPPORTED"))
        self.assertIn("full_rsi_x_closure: status SUPPORTED is not permitted", self.errors())

    def test_outside_levels_refused(self):
        for lv in OUTSIDE:
            self.claim("holdout_custody_local", lambda c: c["evidence_levels"].update({lv: {"state": "YES", "evidence": ["README.md"]}}))
            self.assertIn(f"{lv} needs outside evidence", self.errors())

    def test_documents_do_not_count_as_implementation(self):
        self.claim("holdout_custody_local", lambda c: c["evidence_levels"][LOCAL[1]].update(evidence=["README.md"]))
        self.assertIn("needs source code", self.errors())

    def test_partial_scenarios_cannot_be_rounded_up(self):
        self.claim("holdout_custody_local", lambda c: c["evidence_levels"][LOCAL[3]].update(state="YES"))
        self.assertIn("is PARTIAL, so", self.errors())

    def test_failed_scenario(self):
        self.edit(self.MAT, lambda d: d["scenarios"][0]["checks"][0].update(ok=False))
        self.assertIn("scenario A01 is absent or did not pass", self.errors())

    def test_source_changed_after_tests(self):
        with (self.root / "independent_eval/custodian.py").open("a") as f:
            f.write("# edit\n")
        self.assertIn("different source code", self.errors())

    def test_readme_disagrees(self):
        p = self.root / "README.md"
        p.write_text(p.read_text().replace("| NOT SUPPORTED |", "| SUPPORTED |"))
        self.assertIn("README says 'SUPPORTED'", self.errors())

    def test_missing_evidence_and_deleted_claim(self):
        (self.root / "experiments/stage25_32/CAUSAL_INHERITANCE_AUDIT.md").unlink()
        self.edit(self.REG, lambda d: d.update(claims=[c for c in d["claims"] if c["id"] != "evaluator_independence"]))
        self.assertIn("missing evidence experiments/stage25_32/CAUSAL_INHERITANCE_AUDIT.md", self.errors())
        self.assertIn("evaluator_independence: required claim is missing", self.errors())


if __name__ == "__main__":
    unittest.main()
