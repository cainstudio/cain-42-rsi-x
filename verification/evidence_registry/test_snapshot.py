import json
import unittest
from pathlib import Path

from verification.evidence_registry.build_snapshot import HERE, PUBLIC_COMMIT, build


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.raw = (HERE / "CLAIM_REGISTRY.json").read_bytes()
        self.repo = Path(__file__).resolve().parents[2]

    def test_exact_published_object_values_and_staleness(self):
        result = build(self.raw, self.repo, PUBLIC_COMMIT)
        self.assertEqual(len(result["claims"]), 3)
        self.assertEqual(result["source_state"], "MATCH")
        self.assertFalse(result["production_release_authorized"])
        self.assertEqual(build(self.raw, self.repo, "1" * 40)["source_state"], "STALE")

    def test_claim_cannot_promote_or_point_at_different_evidence(self):
        for field, altered in (
            ("verification_level", "L4"), ("artifact_sha256", "0" * 64), ("artifact_blob_sha", "0" * 40),
            ("artifact_path", "README.md"), ("claim_text", "Unverified dashboard metric"),
            ("verification_result", {"pointer": "/verdict", "expected": "PASS"}), ("commit_sha", "1" * 40),
        ):
            with self.subTest(field=field):
                registry = json.loads(self.raw)
                registry["claims"][0][field] = altered
                with self.assertRaises(ValueError):
                    build(json.dumps(registry).encode(), self.repo, PUBLIC_COMMIT)


if __name__ == "__main__":
    unittest.main()
