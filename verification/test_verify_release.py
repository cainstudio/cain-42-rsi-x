import json
from pathlib import Path
import shutil
import tempfile
import unittest

from verify_release import check_generation, load_json, parse_manifest, validate_policy, verify


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PIN = "4c84e27fca80cf857b93f6baa08a4ff22131ae6090f2fc472d414833dc2d8242"


class VerifyReleaseTests(unittest.TestCase):
    def test_public_snapshot_and_pin(self):
        self.assertEqual(verify(ROOT, MANIFEST_PIN)["verified_policy_generations"], 11)
        with self.assertRaisesRegex(ValueError, "reviewer-supplied digest"):
            verify(ROOT, "0" * 64)

    def test_extra_generation_refuses(self):
        with tempfile.TemporaryDirectory() as work:
            copy = Path(work) / "copy"; shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            shutil.copytree(copy / "generations/G10", copy / "generations/G11")
            with self.assertRaisesRegex(ValueError, "G11"):
                verify(copy, MANIFEST_PIN)

    def test_manifest_has_one_well_formed_record_per_path(self):
        row = b"a" * 64 + b"  evidence.json\n"
        self.assertEqual(list(parse_manifest(row)), ["evidence.json"])
        for malformed in (row + row, b"wrong  evidence.json\n"):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                parse_manifest(malformed)

    def test_invalid_numeric_artifacts_refuse(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "evaluation.json"
            for number in ("NaN", "Infinity", "-Infinity", "1e1000"):
                with self.subTest(number=number), self.assertRaisesRegex(ValueError, "non-finite"):
                    path.write_text('{"score": ' + number + "}")
                    load_json(path)
            path.write_text('{"score": 1.25}')
            self.assertEqual(load_json(path), {"score": 1.25})

    def test_research_policy_budget_schema(self):
        policy = {"id": "p1", "discovery_budget": 4, "invention_quota": 0, "eval_budget": 2}
        validate_policy(policy)
        for field, invalid in (("discovery_budget", True), ("eval_budget", 1.5), ("invention_quota", 5)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_policy({**policy, field: invalid})

    def test_policy_snapshots_must_match_parent_content(self):
        def artifact(g, name):
            return json.loads((ROOT / "generations" / f"G{g}" / f"{name}.json").read_text())

        lineage, before, after, config, mechanism = (
            artifact(10, name) for name in ("lineage", "policy_before", "policy_after", "config", "mechanism"))
        parent = artifact(9, "lineage"), artifact(9, "policy_after")
        check_generation(10, lineage, before, after, config, mechanism, parent)
        with self.assertRaisesRegex(ValueError, "inherited policy"):
            check_generation(10, lineage, {**before, "eval_budget": 20}, after, config, mechanism, parent)
