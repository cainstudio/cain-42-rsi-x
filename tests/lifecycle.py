"""Shared fixtures for ledger tests, and the child process that the multi-process and crash tests start.

    python3 -m tests.lifecycle OPERATION LEDGER JSON     with RSIX_TEST_KILL_AT=<fault point> the child kills itself there
"""
import json, os, signal, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.security_profile import make_receipt, sha256_bytes, sha256_obj
from improver.governance import authorization as gov
from improver.governance.witness import Witness

REPO, COMMIT, POLICY, TASK = (
    "test/repo", "c" * 40, {"id": "p"}, {"n_tasks": 1, "seeds": [1], "task_uids_sha256": sha256_obj(["t"]), "purpose": "holdout"})
PARENT = {"id": "parent", "kind": "param", "strategy": "ucb"}
CANDIDATE = {"id": "candidate", "kind": "param", "strategy": "thompson"}
PROGRAM = {"id": "prog", "kind": "program", "code": "def choose_arm(n_arms, budget, pull, rng):\n    pull(0)\n    return 0\n"}


def receipt(config, quality, *, task=TASK, policy=POLICY, generation=1, commit=COMMIT, link=None, failed=False):
    program = config.get("kind") == "program"
    profile = "OS_ISOLATED_UNPRIVILEGED_SECCOMP" if program else "VALIDATION_ONLY"
    rows = [{"uid": "t", "domain": "MATH", "quality": quality, **({"failed": True} if failed else {})}]
    execution = {"n_evals": 1, "n_failures": int(failed)}
    controls = {}
    if program:  # a stand-in for the attested worker run; tests/governance/test_real_loop.py uses the real worker
        body = {"candidate": {"code_sha256": sha256_bytes(config["code"].encode())}, "receipt_id": "w", "generation": f"G{generation}",
                "execution": {"evaluator_commit": commit, "profile": {"controls_failed": [], "controls_required": [], "controls_established": []}},
                "result": {"rows_sha256": sha256_obj(rows)}}
        attested = {**body, "receipt_hash": sha256_obj(body)}
        execution.update(authorization=link, attested_runs=[{"receipt": attested, "rows": rows}])
        controls = {"attested_runs": [{"receipt_id": "w", "receipt_hash": attested["receipt_hash"]}]}
    return make_receipt(candidate=config, task_spec=task, generation=generation, parent_generation=generation - 1,
                        evaluator_commit=commit, policy=policy, required_profile=profile, actual_profile=profile,
                        controls=controls, execution=execution, result={"mean_quality": quality, "rows": rows},
                        rejection_reason="failed" if failed else None)


def execution_scope(config=PROGRAM, **changes):
    return {"candidate_id": config["id"], "candidate_code_sha256": sha256_bytes(config["code"].encode()),
            "task_spec_sha256": sha256_obj(TASK), "policy_sha256": sha256_obj(POLICY), "repo": REPO, "commit": COMMIT,
            "generation": 1, "parent_generation": 0, **changes}


def initialize(ledger, kind, config):
    auth = gov.issue_authorization(issued_by="test", action=gov.GENESIS, **gov.genesis_scope(kind, config, repo=REPO, commit=COMMIT))
    ledger.initialize(kind, config, ledger.register(auth), repo=REPO, commit=COMMIT)


def ledger_at(path, witness=None):
    ledger = gov.AuthorizationLedger(path, witness=witness)
    if ledger.incumbent("MECHANISM") is None:
        initialize(ledger, "MECHANISM", PARENT)
    return ledger


def proposal(ledger, candidate=CANDIDATE, *, new=None, old=None, **changes):
    """Record receipts for candidate and parent, and build (not store) the proposal."""
    new, old = new or receipt(candidate, 0.9), old or receipt(PARENT, 0.1)
    for r in (new, old):
        if r["candidate"]["kind"] != "program" and ledger.receipt(r["receipt_hash"]) is None:
            ledger.record_receipt(r)
    return {**gov.make_proposal(kind="MECHANISM", candidate=candidate, parent=PARENT, parent_version=0, generation=1,
                                parent_generation=0, policy_sha256=sha256_obj(POLICY), rule="mean_gain.v1",
                                candidate_receipt=new["receipt_hash"], parent_receipt=old["receipt_hash"],
                                task_spec_sha256=sha256_obj(TASK)), **changes}


def approve(ledger, digest, prop, register=True, **changes):
    options = {k: changes.pop(k) for k in ("now", "ttl_seconds", "nonce") if k in changes}
    auth = gov.issue_authorization(issued_by="test", action=gov.ADOPT, **options, **{
        **gov.adoption_scope(prop, repo=REPO, commit=COMMIT), "proposal_sha256": digest, **changes})
    return ledger.register(auth) if register else auth


def pending(path, candidate=CANDIDATE, witness=None):
    """A ledger with one approved, uncommitted proposal: (ledger, digest, approval)."""
    ledger = ledger_at(path, witness)
    prop = proposal(ledger, candidate)
    digest = ledger.propose_adoption(prop, commit=COMMIT)
    return ledger, digest, approve(ledger, digest, prop)


# --- child process -------------------------------------------------------------------------------------------------
def _operate(operation, ledger, a):
    if operation == "execute":
        link = {"execution_id": a["execution_id"], "authorization_id": a["auth"]["authorization_id"]}
        ledger.begin_execution(a["auth"], execution_id=a["execution_id"], **execution_scope())
        with open(a["work"], "a") as f:  # the external effect the ledger cannot undo
            f.write("ran\n")
        ledger.fault("work_done")
        return ledger.finish_execution(a["execution_id"], receipt(PROGRAM, 0.9, link=link))
    if operation == "verify":
        return ledger.verify_receipt(a["receipt"])["status"]
    if operation == "record":
        return ledger.record_receipt(a["receipt"])["status"]
    if operation == "propose":
        return ledger.propose_adoption(a["proposal"], commit=COMMIT)
    if operation == "approve":
        return ledger.register(a["auth"])["status"]
    if operation == "commit":
        return ledger.commit_adoption(a["digest"], a["auth"], repo=REPO, commit=COMMIT)["status"]
    if operation == "exam":
        return ledger.open_exam(a["candidate"], a["auth"], **a["scope"])["attempt"]
    if operation == "recover":
        return ledger.recover()
    raise SystemExit("unknown operation")


def main():
    operation, path, arguments = sys.argv[1:]
    a, kill_at, barrier = json.loads(arguments), os.environ.get("RSIX_TEST_KILL_AT"), os.environ.get("RSIX_TEST_BARRIER")
    ledger = gov.AuthorizationLedger(path, witness=Witness.from_environment())
    if kill_at:
        ledger.fault = lambda point: os.kill(os.getpid(), signal.SIGKILL) if point == kill_at else None
    if barrier:
        (Path(barrier) / f"ready.{os.getpid()}").touch()
        while not (Path(barrier) / "go").exists():
            time.sleep(0.0005)
    try:
        print(json.dumps({"ok": _operate(operation, ledger, a)}))
    except gov.AuthorizationError as exc:
        print(json.dumps({"refused": str(exc)}))


def spawn(operation, path, kill_at=None, barrier=None, **arguments):
    env = {k: v for k, v in os.environ.items() if not k.startswith("RSIX_") or k.startswith("RSIX_WITNESS_")}
    env.update({k: str(v) for k, v in (("RSIX_TEST_KILL_AT", kill_at), ("RSIX_TEST_BARRIER", barrier)) if v})
    return subprocess.Popen([sys.executable, "-B", "-m", "tests.lifecycle", operation, str(path), json.dumps(arguments)],
                            cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def result(process):
    out, err = process.communicate(timeout=60)
    if process.returncode == -signal.SIGKILL:
        return {"killed": True}
    assert process.returncode == 0, err
    return json.loads(out)


def race(folder, *calls):
    """Start every call in its own process, hold them at a barrier, release them together."""
    folder = Path(folder); folder.mkdir()
    processes = [spawn(op, path, barrier=folder, **args) for op, path, args in calls]
    deadline = time.monotonic() + 30
    while len(list(folder.glob("ready.*"))) < len(calls):
        assert time.monotonic() < deadline, "children did not start"
        time.sleep(0.001)
    (folder / "go").touch()
    return [result(p) for p in processes]


if __name__ == "__main__":
    main()
