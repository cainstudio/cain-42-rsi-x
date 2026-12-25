"""The real worker (bubblewrap, seccomp) and the real loop. Needs root, bubblewrap, and committed runtime files.

Skipped with the reason where that is missing, unless RSIX_REQUIRE_SANDBOX=1 (set in CI).
"""
import json, os, random, signal, subprocess, sys, time
import pytest
import run_rsix
from tests import lifecycle as lc
from improver.evaluation_engine import evaluator as ev
from improver.improvement_engine import memory
from improver.governance import authorization as gov
from verification.ledger_verifier import verify

TASKS = ev.make_task_suite("real", "dev", 1, 8)


@pytest.fixture(autouse=True)
def sandbox(tmp_path_factory, monkeypatch):
    for name in ("RSIX_COMMIT", "RSIX_PRODUCTION_MODE", "RSIX_REQUIRED_ISOLATION"):
        monkeypatch.delenv(name, raising=False)
    result = run(lc.PROGRAM, tmp_path_factory.mktemp("probe"))
    if result["n_failures"] and os.environ.get("RSIX_REQUIRE_SANDBOX") != "1":
        pytest.skip(f"sandbox not available here: {result['failure_reasons'][0]}")
    assert not result["n_failures"], result["failure_reasons"]


def run(program, folder):
    governance = gov.LocalDevApprover(gov.AuthorizationLedger(folder / "l.db"))
    result = ev.evaluate_mechanism(program, TASKS, [1], governance=governance)
    result["ledger"] = governance.ledger
    return result


def test_worker_receipt_is_bound_and_verifiable(tmp_path):
    result = run(lc.PROGRAM, tmp_path)
    stored = result["ledger"].export()
    assert verify(stored)["executions"] == {"COMPLETED": 1}, verify(stored)
    assert result["execution_receipt"]["isolation"]["actual_profile"] == "OS_ISOLATED_UNPRIVILEGED_SECCOMP"
    result["ledger"].verify_receipt(result["execution_receipt"]["receipt_hash"])


def test_endless_candidate_is_stopped(tmp_path):
    code = "def choose_arm(n_arms, budget, pull, rng):\n    while True:\n        pass\n    return 0\n"
    start = time.monotonic()
    result = run({**lc.PROGRAM, "code": code}, tmp_path)
    assert result["n_failures"] == result["n_evals"] and time.monotonic() - start < 30
    assert verify(result["ledger"].export())["executions"] == {"FAILED": 1}


def test_worker_never_receives_the_answers(monkeypatch, tmp_path):
    """Everything written to the worker: sizes, a random seed and pull results. No qualities, ids or domains."""
    from improver.invention_engine import launch
    sent, send = [], launch._send
    monkeypatch.setattr(launch, "_send", lambda proc, raw, end: (sent.append(json.loads(raw)), send(proc, raw, end))[1])
    assert not run(lc.PROGRAM, tmp_path)["n_failures"]
    assert [set(t) for t in sent[0]["tasks"]] == [{"n", "budget", "rng_seed"}] * len(TASKS)
    assert set(sent[0]) == {"version", "execution_id", "code", "timeout_s", "tasks", "required"}
    assert all(set(m) == {"reward"} and m["reward"] in (0, 1) for m in sent[1:]) and len(sent) == 1 + len(TASKS)


def test_parent_enforces_budget_and_protocol():
    """A worker taken over by its candidate still cannot pull more, go back, or name an arm that does not exist."""
    from improver.invention_engine import launch
    from improver.invention_engine.isolation import IsolationError
    for messages in ([(0, 0)] * 9, [(1, 0), (0, 0)], [(0, 10**6)], [(0, True)], [(9, 0)]):
        payload = {"tasks": [vars(t) for t in TASKS], "seed": 1, "mechanism_id": "m"}
        oracles, _ = launch._oracles(payload)
        frames = iter([{"task": i, "pull": a} for i, a in messages])
        with pytest.MonkeyPatch.context() as m:
            m.setattr(launch, "_frame", lambda *a: next(frames)); m.setattr(launch, "_send", lambda *a: None)
            with pytest.raises(IsolationError, match="worker_protocol"):
                launch._serve(None, None, None, oracles)


@pytest.mark.parametrize("engine", ["legacy", "race", "paired"])
def test_small_loop_runs_to_the_end(tmp_path, engine):
    """Two generations of the real loop, with policy search, all approvals and all adoptions."""
    governance = run_rsix.open_governance(tmp_path, "local-dev", engine)
    mech, policy = run_rsix.BASELINE_MECHANISM, {**run_rsix.first_policy(engine), "discovery_budget": 4, "invention_quota": 2}
    run_rsix.start_lineage(governance, mech, policy)
    for generation in (1, 2):
        out = run_rsix.run_generation(generation, mech, policy, "small-3", tmp_path, [1, 2], [7], governance=governance, engine=engine)
        mech, policy = out["mechanism"], out["policy"]
    assert governance.ledger.incumbent("MECHANISM")["config"] == json.loads(json.dumps(mech))
    assert governance.ledger.incumbent("POLICY")["config"] == json.loads(json.dumps(policy))
    report = verify(governance.ledger.export())
    assert report["ok"], report["errors"]
    assert report["adoptions"].get("COMMITTED", 0) >= 1


def test_kill_the_whole_run_and_recover(tmp_path):
    """SIGKILL the real runner in the middle of real work, then recover in a new process."""
    command = [sys.executable, "-B", "run_rsix.py"]
    process = subprocess.Popen([*command, "run", "--approver", "local-dev", "--engine", "race", "--out", tmp_path / "r"],
                               cwd=lc.ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    path = tmp_path / "r/governance/ledger.sqlite3"
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        time.sleep(0.02)
        if path.exists() and path.stat().st_size > 400_000 and gov.AuthorizationLedger(path).unfinished()["started_executions"]:
            break
    process.send_signal(signal.SIGKILL); process.wait()
    before = gov.AuthorizationLedger(path).unfinished()["started_executions"]
    out = subprocess.run([*command, "recover", "--out", tmp_path / "r"], cwd=lc.ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    report = verify(json.loads((tmp_path / "r/governance/ledger_export.json").read_text()))
    assert report["ok"], report["errors"]
    assert report["executions"].get("UNKNOWN", 0) == len(before) and "STARTED" not in report["executions"]
