"""Checks that need no root: grants, the confirmatory gate, external custody evidence, claim-registry tampering."""
import hashlib
import json
import shutil
import tempfile
import time
import unittest
from pathlib import Path

from independent_eval import grants
from independent_eval.common import Denied, gen_key, sign_record, verify_record
from independent_eval.confirmatory_gate import check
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


class ConfirmatoryGate(Tmp):
    def reasons(self, **kw):
        good = {f"independent_eval/{n}.py": hashlib.sha256((ROOT / f"independent_eval/{n}.py").read_bytes()).hexdigest() for n in ("scorer_a", "scorer_b")}
        return check({"scoring_code": good, "status": "FROZEN", "frozen_at_utc": 1, "task_pairing": "IDENTICAL_TASKS_ALL_ARMS", **kw})["reasons"]

    def test_empty_proposal(self):
        self.assertEqual(len(check({})["reasons"]), 5)

    def test_current_state_is_refused(self):
        self.assertEqual(self.reasons(), ["sesoi_not_justified_by_two_reviewers", "holdout_not_in_external_custody"])

    def test_retired_evaluator_even_under_another_name(self):
        old = "improver/evaluation_engine/evaluator.py"
        sha = hashlib.sha256((ROOT / old).read_bytes()).hexdigest()
        self.assertIn(f"evaluator_unsafe_for_confirmatory_use:{old}", self.reasons(scoring_code={old: sha}))
        for claimed in (sha, "0" * 64):
            self.assertIn("evaluator_unsafe_for_confirmatory_use:independent_eval/x.py", self.copy_of(old, claimed))

    def copy_of(self, old, claimed):
        (self.tmp / "independent_eval").mkdir(exist_ok=True)
        shutil.copy(ROOT / old, self.tmp / "independent_eval/x.py")
        return check({"scoring_code": {"independent_eval/x.py": claimed}}, self.tmp)["reasons"]

    def test_mismatched_tasks_and_unfrozen(self):
        self.assertIn("arms_not_evaluated_on_identical_tasks", self.reasons(task_pairing="SEPARATE_TASKS"))
        self.assertIn("preregistration_not_frozen", self.reasons(status="DRAFT"))

    def test_one_reviewer_counted_twice(self):
        for n in "ab":
            (self.tmp / n).write_text(json.dumps({"reviewer": "Same Person", "sesoi_justified": True}))
        self.assertIn("sesoi_not_justified_by_two_reviewers", check({"sesoi": {"value": 0.1, "reviews": ["a", "b"]}}, self.tmp)["reasons"])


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
    MAT = "experiments/stage25_36/ADVERSARIAL_TEST_MATRIX.json"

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

    def test_evidence_edited_or_unrecorded(self):
        with (self.root / "governance/ledger.py").open("a") as f:
            f.write("# edit\n")
        self.assertIn("evidence changed since it was recorded: governance/ledger.py", self.errors())
        self.assertIn("control results were produced by different source code", self.errors())
        self.edit(self.REG, lambda d: d["evidence_sha256"].pop("governance/signing.py"))
        self.assertIn("no recorded hash for evidence governance/signing.py", self.errors())

    def test_remediation_cannot_be_overstated(self):
        self.claim("receipt_authenticity", lambda c: c["remediation"]["fix_independently_reviewed"].update(state="YES", evidence=["README.md"]))
        self.assertIn("fix_independently_reviewed needs an outside party", self.errors())
        self.claim("receipt_replay_protection", lambda c: c.pop("remediation"))
        self.assertIn("receipt_replay_protection: remediation steps are missing", self.errors())
        self.edit("experiments/stage25_36/GOVERNANCE_CONTROL_RESULTS.json", lambda d: d["controls"][-1].update(detected=False))
        self.assertIn("ledger_truncation_detection: no effective defence-removal controls", self.errors())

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
