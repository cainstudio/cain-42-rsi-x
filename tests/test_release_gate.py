import unittest
from governance.release_gate import evaluate_release_gate, GateError, GATE_IDS


def _gate(gid, status="PASS", not_applicable=False, justification=""):
    return {
        "gate": gid,
        "status": status,
        "evidence": [f"evidence/{gid.lower()}.json"],
        "notes": "",
        **({"not_applicable": True, "justification": justification} if not_applicable else {}),
    }


def _manifest(gates=None):
    return {
        "manifest_version": "1.0",
        "generation_id": "G6-candidate-001",
        "candidate_id": "cand-001",
        "source_repo": "https://github.com/cainstudio/cain-42-rsi-x",
        "source_commit": "1057006f4bf1237e9fd7ea38a3d9f41a52fc9763",
        "gates": gates if gates is not None else [_gate(g) for g in GATE_IDS],
    }


class ReleaseGateTests(unittest.TestCase):
    def test_accept_when_all_pass(self):
        r = evaluate_release_gate(_manifest())
        self.assertTrue(r["ok"])
        self.assertEqual(r["decision"], "ACCEPT")
        self.assertEqual(r["mandatory_failures"], [])

    def test_reject_on_any_fail(self):
        gates = [_gate(g) for g in GATE_IDS]
        gates[3] = _gate("G4", status="FAIL")  # execution boundary
        r = evaluate_release_gate(_manifest(gates))
        self.assertFalse(r["ok"])
        self.assertEqual(r["decision"], "REJECT")
        self.assertIn("G4", r["failed"])
        self.assertIn("G4", r["mandatory_failures"])

    def test_blocked_on_not_run(self):
        gates = [_gate(g) for g in GATE_IDS]
        gates[7] = _gate("G8", status="NOT_RUN")
        r = evaluate_release_gate(_manifest(gates))
        self.assertEqual(r["decision"], "BLOCKED")
        self.assertFalse(r["ok"])
        self.assertIn("G8", r["not_run"])

    def test_blocked_on_inconclusive(self):
        gates = [_gate(g) for g in GATE_IDS]
        gates[5] = _gate("G6", status="INCONCLUSIVE")
        r = evaluate_release_gate(_manifest(gates))
        self.assertEqual(r["decision"], "BLOCKED")
        self.assertIn("G6", r["inconclusive"])

    def test_missing_gate_rejected_as_invalid(self):
        gates = [_gate(g) for g in GATE_IDS if g != "G12"]
        with self.assertRaises(GateError):
            evaluate_release_gate(_manifest(gates))

    def test_duplicate_gate_rejected(self):
        gates = [_gate(g) for g in GATE_IDS] + [_gate("G1")]
        with self.assertRaises(GateError):
            evaluate_release_gate(_manifest(gates))

    def test_unknown_gate_rejected(self):
        gates = [_gate(g) for g in GATE_IDS]
        gates[0] = _gate("G1")
        gates.append({"gate": "G99", "status": "PASS", "evidence": ["x"]})
        # remove one to keep length? no, duplicate logic not the case; unknown should fail
        with self.assertRaises(GateError):
            evaluate_release_gate(_manifest(gates))

    def test_invalid_status_rejected(self):
        gates = [_gate(g) for g in GATE_IDS]
        gates[0] = {"gate": "G1", "status": "MAYBE", "evidence": ["x"]}
        with self.assertRaises(GateError):
            evaluate_release_gate(_manifest(gates))

    def test_missing_evidence_rejected(self):
        gates = [_gate(g) for g in GATE_IDS]
        gates[2] = {"gate": "G3", "status": "PASS", "evidence": []}
        with self.assertRaises(GateError):
            evaluate_release_gate(_manifest(gates))

    def test_not_applicable_requires_justification(self):
        gates = [_gate(g) for g in GATE_IDS]
        gates[9] = {"gate": "G10", "status": "PASS", "evidence": ["evidence/g10.md"], "not_applicable": True, "justification": ""}
        with self.assertRaises(GateError):
            evaluate_release_gate(_manifest(gates))

    def test_not_applicable_with_justification_can_pass(self):
        gates = [_gate(g) for g in GATE_IDS]
        gates[9] = _gate("G10", status="PASS", not_applicable=True, justification="First generation; no parent inheritance")
        r = evaluate_release_gate(_manifest(gates))
        self.assertEqual(r["decision"], "ACCEPT")

    def test_missing_manifest_fields_rejected(self):
        with self.assertRaises(GateError):
            evaluate_release_gate({"gates": [_gate(g) for g in GATE_IDS]})

    def test_fail_dominates_blocked(self):
        gates = [_gate(g) for g in GATE_IDS]
        gates[0] = _gate("G1", status="BLOCKED")
        gates[1] = _gate("G2", status="FAIL")
        r = evaluate_release_gate(_manifest(gates))
        self.assertEqual(r["decision"], "REJECT")

    def test_no_silent_omission_of_g12(self):
        # G12 (adoption authority) must be present
        gates = [_gate(g) for g in GATE_IDS if g != "G12"]
        with self.assertRaises(GateError):
            evaluate_release_gate(_manifest(gates))


if __name__ == "__main__":
    unittest.main()
