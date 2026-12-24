"""Defensive checks with benign workers and synthetic evidence mismatches."""
import errno
import hashlib
import json
import os
import random
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from improver.adaptive_selection.selector import AdaptiveSelector
from improver.adoption_binding import bind_adoption, evidence
from improver.evaluation_engine.evaluator import Task, solve_task
from improver.invention_engine import sandbox
from improver.invention_engine.invent import GRAMMAR, _sample_params, validate_program
from verification import verify_lineage

ROOT = Path(__file__).resolve().parents[1]
START = "def choose_arm(n_arms, budget, pull, rng):\n"


class WorkerTests(unittest.TestCase):
    def test_existing_templates_and_deterministic_evaluation(self):
        task = Task("fixture", "MATH", 3, [.8, .2, .5], .1, 10)
        for name, template in GRAMMAR.items():
            with self.subTest(template=name):
                source = template.format(**_sample_params(name, random.Random(0)))
                self.assertEqual(validate_program(source), (True, "ok"))
                mechanism = {"kind": "program", "id": name, "code": source}
                first = solve_task(task, mechanism, 4)
                self.assertEqual(first, solve_task(task, mechanism, 4))
                self.assertLessEqual(first["used"], task.budget)

    def test_exact_result_types_and_range(self):
        task = Task("fixture", "MATH", 3, [.8, .2, .5], .1, 10)
        for source in ("return True", "return 1.0", "return 3", "return -1"):
            with self.subTest(source=source):
                with self.assertRaisesRegex(sandbox.SandboxRejected, "^invalid_result$"):
                    solve_task(task, {"kind": "program", "code": START + "    " + source}, 1)

    def test_malformed_and_absent_programs_never_dispatch(self):
        with patch.object(sandbox, "_launch") as launch:
            for source in (None, "\u03bb", "x" * 8193, START, "def wrong(): return 0"):
                with self.subTest(source_length=len(source) if source else 0):
                    with self.assertRaises(sandbox.SandboxRejected):
                        sandbox.execute(source, 3, 5, lambda i: 0., random.Random(0))
            launch.assert_not_called()

    def test_isolation_failure_does_not_fall_back_to_parameter_scoring(self):
        task = Task("fixture", "MATH", 3, [.8, .2, .5], .1, 10)
        with patch.object(sandbox, "_launch", side_effect=sandbox.SandboxRejected("isolation_unavailable")):
            with self.assertRaisesRegex(sandbox.SandboxRejected, "^isolation_unavailable$"):
                solve_task(task, {"kind": "program", "code": START + "    return 0"}, 1)

    def test_namespace_and_syscall_policy_with_trusted_probe(self):
        fixture = """import errno, json, os, socket
def trial(call):
    try:
        value = call()
        if hasattr(value, "close"): value.close()
        return 0
    except OSError as exc:
        return exc.errno
def fd_open(n):
    try:
        os.fstat(n)
        return True
    except OSError:
        return False
print(json.dumps({"identity": [os.getuid(), os.getgid(), os.getgroups()],
                  "env": sorted(os.environ),
                  "hidden": [not os.path.exists(p) for p in ("/root", "/home", "/etc", "/proc", "/sys", "/dev", "/tmp")],
                  "runtime_read": os.path.isfile("/worker.py"),
                  "write_errno": trial(lambda: open("/verification-probe", "w")),
                  "socket_errno": trial(socket.socket),
                  "fds": [n for n in range(3, 24) if fd_open(n)]}))
"""
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "probe.py"
            path.write_text(fixture)
            with sandbox._launch(path) as child:
                output, _ = child.communicate(timeout=3)
                self.assertEqual(child.returncode, 0)
        record = json.loads(output)
        self.assertEqual(record["identity"], [65534, 65534, []])
        self.assertEqual(record["env"], ["LC_ALL", "PWD"])
        self.assertEqual(record["hidden"], [True] * 7)
        self.assertTrue(record["runtime_read"])
        self.assertEqual(record["write_errno"], errno.EROFS)
        self.assertEqual(record["socket_errno"], errno.EPERM)
        self.assertEqual(record["fds"], [])

    def test_worker_limit_boundary_is_active(self):
        bootstrap = sandbox.WORKER.read_text().split('if __name__ == "__main__":', 1)[0]
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "probe.py"
            path.write_text(bootstrap + """
set_limits()
print(json.dumps([resource.getrlimit(x) for x in (
    resource.RLIMIT_AS, resource.RLIMIT_CPU, resource.RLIMIT_CORE,
    resource.RLIMIT_FSIZE, resource.RLIMIT_NPROC, resource.RLIMIT_NOFILE)]))
""")
            with sandbox._launch(path) as child:
                output, _ = child.communicate(timeout=3)
                self.assertEqual(child.returncode, 0)
        limits = json.loads(output)
        for limit, ceiling in zip(limits, [128 << 20, 1, 0, 0, 0, 16], strict=True):
            self.assertEqual(limit[0], limit[1])
            self.assertTrue(0 <= limit[1] <= ceiling)


class EvidenceTests(unittest.TestCase):
    def test_history_semantics_and_rechecksummed_mismatches(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            shutil.copytree(ROOT / "generations", root / "generations")
            (root / "reports").mkdir()
            shutil.copyfile(ROOT / "reports/summary.json", root / "reports/summary.json")
            self.assertEqual(len(verify_lineage.inspect(root)), 11)
            cases = (
                ("generations/G1/config.json", lambda o: o.update(generation=7), "generation order"),
                ("generations/G1/config.json", lambda o: o["mechanism"].update(id="fixture"), "adopted object"),
                ("generations/G1/lineage.json", lambda o: o.update(inherited_mechanism="fixture"), "parent binding"),
                ("generations/G1/evaluation.json", lambda o: o["sealed"].update(mechanism_id="fixture"),
                 "evaluation identity"),
                ("generations/G1/policy_before.json", lambda o: o.update(eval_budget=1), "parent binding"),
                ("generations/G1/candidates.json", lambda o: o.pop(), "candidate coverage"),
                ("reports/summary.json", lambda o: o.update(g5_mean=0.0), "summary disagrees"),
            )
            for name, change, reason in cases:
                with self.subTest(fixture=name, reason=reason):
                    target = root / name
                    original = target.read_bytes()
                    data = json.loads(original)
                    change(data)
                    target.write_text(json.dumps(data))
                    regenerated = root / "fixture.sha256"
                    regenerated.write_text(f"{hashlib.sha256(target.read_bytes()).hexdigest()}  {name}\n")
                    digest, path = regenerated.read_text().split()
                    self.assertEqual(hashlib.sha256((root / path).read_bytes()).hexdigest(), digest)
                    with self.assertRaisesRegex(ValueError, reason):
                        verify_lineage.inspect(root)
                    target.write_bytes(original)

    def test_evidence_reader_requires_regular_root_confined_inputs(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root / "record.json").write_text('{"score":0.1}')
            (root / "alias.json").symlink_to("record.json")
            self.assertEqual(verify_lineage.load(root, "record.json"), {"score": .1})
            with self.assertRaises(OSError):
                verify_lineage.load(root, "alias.json")
            with self.assertRaisesRegex(ValueError, "artifact path"):
                verify_lineage.load(root, "../record.json")
            for raw in ('{"score":0.1,"score":0.2}', '{"score":NaN}', '{"score":', ''):
                (root / "record.json").write_text(raw)
                with self.assertRaises(ValueError):
                    verify_lineage.load(root, "record.json")

    def test_local_adoption_binding_rejects_candidate_policy_and_suite_drift(self):
        mechanism = {"kind": "param", "id": "m", "epsilon": .2}
        policy = {"id": "p"}
        suite = [{"id": "t"}]
        result = {"mechanism_id": "m", "mean_quality": .4}
        bound = evidence(mechanism, policy, suite, [1], result)
        self.assertEqual(bind_adoption(1, mechanism, mechanism, mechanism, policy, policy, suite, [1],
                                       result, bound)["schema"], "rsix.adoption-binding.v1")
        for m, p, tasks, seeds, score in (
            ({**mechanism, "epsilon": .5}, policy, suite, [1], result),
            (mechanism, {"id": "other"}, suite, [1], result),
            (mechanism, policy, [{"id": "other"}], [1], result),
            (mechanism, policy, suite, [2], result),
            (mechanism, policy, suite, [1], {**result, "mean_quality": .5}),
        ):
            with self.assertRaisesRegex(ValueError, "does not match"):
                bind_adoption(1, mechanism, mechanism, m, policy, p, tasks, seeds, score, bound)

    def test_invalid_selector_rewards_do_not_mutate_counters(self):
        selector = AdaptiveSelector({})
        for invalid in (float("nan"), float("inf"), True, -2, "0.5"):
            with self.assertRaisesRegex(ValueError, "selector reward"):
                selector.observe("mutate_param", invalid)
        self.assertEqual(selector.stats(), {})
        selector.observe("mutate_param", .5)
        self.assertEqual(selector.stats()["mutate_param"]["mean_reward"], .5)


if __name__ == "__main__":
    unittest.main()
