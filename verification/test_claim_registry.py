import contextlib
import io
import json
import unittest
from unittest.mock import patch

from evidence import validate_registry


class ClaimRegistryTests(unittest.TestCase):
    def test_existing_worktree_file_does_not_satisfy_wrong_commit(self):
        registry = validate_registry.load("evidence/claim_registry.json")
        manifest = validate_registry.load("evidence/investor_evidence_manifest.json")
        earlier = next(c["commit"] for c in registry["claims"] if c["claim_id"] == "C-001")
        matrix = next(c for c in registry["claims"] if c["claim_id"] == "C-005")
        stale_digest = next(c for c in registry["claims"] if c["claim_id"] == "C-008")
        for claim in (matrix, stale_digest):
            with self.subTest(claim=claim["claim_id"]):
                artifact = validate_registry.root / claim["artifact_path"]
                self.assertEqual(validate_registry.sha(artifact), claim["artifact_sha256"])
                output = io.StringIO()
                with (
                    patch.object(validate_registry, "load", side_effect=[
                        {"claims": [{**claim, "commit": earlier}]}, manifest,
                        validate_registry.load(manifest["verification"]["offline_verifier"]["artifact_path"]),
                    ]),
                    contextlib.redirect_stdout(output),
                    self.assertRaises(SystemExit) as result,
                ):
                    validate_registry.main()
                self.assertEqual(result.exception.code, 1)
                self.assertTrue(any(error.startswith(f"{claim['claim_id']}.artifact.pin:")
                                    for error in json.loads(output.getvalue())["errors"]))
