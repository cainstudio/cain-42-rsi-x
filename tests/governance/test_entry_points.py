"""Other ways to run a program or change the adopted state. Each one must be refused."""
import json, os, sqlite3, subprocess, sys
import pytest
import run_rsix
from tests import lifecycle as lc
from improver.evaluation_engine import evaluator as ev
from improver.evaluation_engine.security_profile import sha256_obj
from improver.governance import authorization as gov
from verification.ledger_verifier import verify

TASKS = ev.make_task_suite("entry", "dev", 1, 8)


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in [n for n in os.environ if n.startswith("RSIX_") and not n.startswith("RSIX_MATRIX")]:
        monkeypatch.delenv(name)
    monkeypatch.setattr("improver.invention_engine.launch._process", lambda host: pytest.fail("a worker was started"))


def denied(result):
    return result["n_failures"] == result["n_evals"] and "authorization_denied" in result["failure_reasons"][0]


def test_no_approval_no_execution(monkeypatch):
    assert denied(ev.evaluate_mechanism(lc.PROGRAM, TASKS, [1]))
    for name in ("RSIX_ENFORCE_AUTHORIZATION", "RSIX_ENFORCE_ADOPTION_AUTHORIZATION"):  # the old switches do nothing
        monkeypatch.setenv(name, "0")
    assert denied(ev.evaluate_mechanism(lc.PROGRAM, TASKS, [1]))


def test_unregistered_approval_is_refused(tmp_path):
    scope = ev.execution_scope(lc.PROGRAM, TASKS, [1], generation=None, parent_generation=None, policy={}, commit="c")
    auth = gov.issue_authorization(issued_by="anyone", action=gov.EXECUTE, **scope)
    result = ev.evaluate_mechanism(lc.PROGRAM, TASKS, [1], authorization=auth, auth_ledger=tmp_path / "l.db", evaluator_commit="c")
    assert denied(result) and "unknown_authorization" in result["failure_reasons"][0]


def test_task_content_is_bound(tmp_path):
    ledger = gov.AuthorizationLedger(tmp_path / "l.db")
    scope = ev.execution_scope(lc.PROGRAM, TASKS, [1], generation=None, parent_generation=None, policy={}, commit="c")
    auth = ledger.register(gov.issue_authorization(issued_by="t", action=gov.EXECUTE, **scope))
    swapped = [ev.Task(**{**vars(t), "qualities": list(reversed(t.qualities))}) for t in TASKS]  # same ids, other contents
    assert "scope_mismatch:task_spec" in ev.evaluate_mechanism(
        lc.PROGRAM, swapped, [1], authorization=auth, auth_ledger=ledger, evaluator_commit="c")["failure_reasons"][0]


def test_direct_solver_and_policy_search_refuse_programs(monkeypatch):
    with pytest.raises(PermissionError):
        ev.solve_task(TASKS[0], lc.PROGRAM, 1)
    monkeypatch.setattr("improver.invention_engine.invent.invent_mechanisms", lambda *a, **k: [lc.PROGRAM])
    with pytest.raises(PermissionError, match="missing_execution_authorization"):
        ev.evaluate_policy({**run_rsix.baseline_policy(), "discovery_budget": 1, "invention_quota": 1}, "x")


def test_candidate_never_runs_in_the_calling_process(monkeypatch):
    from improver.invention_engine import invent, sandbox
    monkeypatch.setattr(sandbox, "compile_program", lambda code: pytest.fail("compiled in the caller"))
    assert invent.validate_program(lc.PROGRAM["code"])[0]


def test_runner_needs_an_approver_and_the_committed_parent(tmp_path):
    with pytest.raises(TypeError):
        run_rsix.run_generation(1, lc.PARENT, {}, "s", tmp_path, [1], [1])
    with pytest.raises(gov.AuthorizationError, match="approver_required"):
        run_rsix.run_all(tmp_path)
    governance = run_rsix.open_governance(tmp_path, "local-dev")
    run_rsix.start_lineage(governance, run_rsix.BASELINE_MECHANISM, run_rsix.baseline_policy())
    with pytest.raises(gov.AuthorizationError, match="not_the_committed_incumbent"):  # an edited config.json is not inherited
        run_rsix.run_generation(1, {**run_rsix.BASELINE_MECHANISM, "epsilon": 0.9}, run_rsix.baseline_policy(), "s", tmp_path, [1], [1], governance=governance)
    assert not (tmp_path / "generations").exists()


def test_denied_adoption_keeps_the_incumbent(tmp_path):
    ledger = lc.ledger_at(tmp_path / "l.db")

    class Refuse:
        def __init__(self): self.ledger = ledger
        def approve(self, *a): raise gov.ApprovalDenied("no")
    prop = lc.proposal(ledger, new=lc.receipt(lc.CANDIDATE, .9, commit=ev.current_commit()), old=lc.receipt(lc.PARENT, .1, commit=ev.current_commit()))
    keep = ("generation", "parent_generation", "policy_sha256", "rule", "candidate_receipt", "parent_receipt", "task_spec_sha256")
    out = run_rsix.adopt(Refuse(), kind="MECHANISM", candidate=lc.CANDIDATE, parent=lc.PARENT, eligible=True, **{k: prop[k] for k in keep})
    assert out["status"] == "NOT_APPROVED" and ledger.incumbent("MECHANISM")["version"] == 0


def test_historical_campaign_scripts_cannot_run_programs():
    import run_campaign2, run_campaign3
    for script in (run_campaign2, run_campaign3):
        assert denied(script.evaluate_mechanism(lc.PROGRAM, TASKS, [1]))


# --- production ---
def cli(*args, **env):
    clean = {k: v for k, v in os.environ.items() if not k.startswith("RSIX_")}
    return subprocess.run([sys.executable, "-B", "run_rsix.py", *map(str, args)], cwd=lc.ROOT, env={**clean, **env}, capture_output=True, text=True, timeout=60)


@pytest.fixture
def key(tmp_path):
    private, public = tmp_path / "approver.key", tmp_path / "approver.pub"
    subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519", "-out", private], check=True, capture_output=True)
    subprocess.run(["openssl", "pkey", "-in", private, "-pubout", "-out", public], check=True, capture_output=True)
    return private, public


@pytest.mark.parametrize("args,env,reason", [
    ((), {}, "approver_required"), (("--approver", "production"), {}, "production_needs_approver_public_key"),
    (("--approver", "local-dev"), {"RSIX_PRODUCTION_MODE": "1"}, "production_needs_approver_public_key"),
    (("--approver", "local-dev"), {"RSIX_PRODUCTION_MODE": "yes"}, "bad_production_mode")])
def test_command_line_fails_closed(tmp_path, args, env, reason):
    out = cli("run", "--out", tmp_path / "run", *args, **env)
    assert out.returncode != 0 and reason in out.stderr and not (tmp_path / "run/generations/G1").exists()


def test_production_mode_never_approves_itself(tmp_path, monkeypatch):
    local = gov.LocalDevApprover(gov.AuthorizationLedger(tmp_path / "local.db"))
    monkeypatch.setenv("RSIX_PRODUCTION_MODE", "1"); monkeypatch.setenv("RSIX_LOCAL_DEV_AUTOAUTH", "1")
    result = ev.evaluate_mechanism(lc.PROGRAM, TASKS, [1])
    assert denied(result) and "production_mode_rejects_local_dev_autoauth" in result["failure_reasons"][0]
    with pytest.raises(gov.AuthorizationError, match="production_rejects_local_dev"):
        local.approve(gov.EXECUTE, lc.execution_scope())
    with pytest.raises(gov.AuthorizationError, match="local_ledger_refused_in_production"):
        gov.AuthorizationLedger(tmp_path / "local.db")


def test_production_adoption_needs_the_pinned_key(tmp_path, key, monkeypatch):
    private, public = key
    ledger = gov.AuthorizationLedger(tmp_path / "p.db", approver_public_key=public.read_text())
    monkeypatch.setenv("RSIX_PRODUCTION_MODE", "1")
    genesis = gov.issue_authorization(issued_by="t", action=gov.GENESIS, ledger_id=ledger.ledger_id, **gov.genesis_scope("MECHANISM", lc.PARENT, repo=lc.REPO, commit=lc.COMMIT))
    with pytest.raises(gov.AuthorizationError, match="unknown_authorization"):  # nobody signed the first configuration
        ledger.initialize("MECHANISM", lc.PARENT, genesis, repo=lc.REPO, commit=lc.COMMIT)
    message = tmp_path / "message"; message.write_text(genesis["authorization_hash"])
    signature = subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", private, "-rawin", "-in", message], check=True, capture_output=True).stdout
    forged = gov.AuthorizationLedger(tmp_path / "sql.db", approver_public_key=public.read_text())
    unsigned_here = gov.issue_authorization(issued_by="t", action=gov.GENESIS, ledger_id=forged.ledger_id, **gov.genesis_scope("MECHANISM", lc.PARENT, repo=lc.REPO, commit=lc.COMMIT))
    with sqlite3.connect(forged.path) as conn:  # an ISSUED row written past register()
        conn.execute("INSERT INTO authorizations VALUES (?,?,?,'ISSUED',?)", (unsigned_here["authorization_id"], unsigned_here["nonce"],
                     unsigned_here["authorization_hash"], json.dumps(unsigned_here)))
    with pytest.raises(gov.AuthorizationError, match="not_signed_by_approver"):
        forged.initialize("MECHANISM", lc.PARENT, unsigned_here, repo=lc.REPO, commit=lc.COMMIT)
    with pytest.raises(gov.AuthorizationError, match="approval_for_another_ledger"):  # signed, but for the first ledger
        gov.AuthorizationLedger(tmp_path / "second.db", approver_public_key=public.read_text()).register({**genesis, "signature": signature.hex()})
    signed = ledger.register({**genesis, "signature": signature.hex()})
    ledger.initialize("MECHANISM", lc.PARENT, signed, repo=lc.REPO, commit=lc.COMMIT)
    with pytest.raises(gov.AuthorizationError, match="production_rejects_local_dev"):
        gov.LocalDevApprover(ledger)
    prop = lc.proposal(ledger); digest = ledger.propose_adoption(prop, commit=lc.COMMIT)
    unsigned = lc.approve(ledger, digest, prop, register=False, ledger_id=ledger.ledger_id)
    for signature in ({}, {"signature": "00" * 64}, {"signature": "zz"}):
        with pytest.raises(gov.AuthorizationError, match="not_signed_by_approver"):
            ledger.register({**unsigned, **signature})
    scope = {**gov.adoption_scope(prop, repo=lc.REPO, commit=lc.COMMIT), "proposal_sha256": digest}
    approver = gov.SignedApprover(ledger, tmp_path / "approvals")
    with pytest.raises(gov.ApprovalDenied):
        approver.approve(gov.ADOPT, scope, prop)
    request, = (tmp_path / "approvals").glob("*.request.json")
    other = tmp_path / "other.key"
    subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519", "-out", other], check=True, capture_output=True)
    sign = lambda k, answer="yes\n": subprocess.run([sys.executable, "scripts/sign_approval.py", request, "--key", k, "--issued-by", "reviewer"],
                                                    cwd=lc.ROOT, input=answer, capture_output=True, text=True)
    assert sign(private, "no\n").returncode != 0
    assert sign(other).returncode == 0
    with pytest.raises(gov.AuthorizationError, match="not_signed_by_approver"):
        approver.approve(gov.ADOPT, scope, prop)
    assert sign(private).returncode == 0
    ledger.commit_adoption(digest, approver.approve(gov.ADOPT, scope, prop), repo=lc.REPO, commit=lc.COMMIT)
    assert ledger.incumbent("MECHANISM")["config"] == lc.CANDIDATE
    export = ledger.export()
    assert verify(export)["ok"], verify(export)["errors"]
    export["authorizations"] = [{**a, "auth_json": json.dumps({**json.loads(a["auth_json"]), "signature": "00" * 64})} for a in export["authorizations"]]
    assert any("not signed" in e for e in verify(export)["errors"])
    with pytest.raises(gov.ApprovalDenied):  # used once; the same request needs a new signature
        approver.approve(gov.ADOPT, scope, prop)
    with pytest.raises(gov.AuthorizationError, match="production_needs_expected_head"):
        gov.AuthorizationLedger(tmp_path / "p.db", approver_public_key=public.read_text())
    assert gov.AuthorizationLedger(tmp_path / "p.db", expected_head=ledger.head).mode == gov.PRODUCTION
    with pytest.raises(gov.AuthorizationError, match="approver_key_mismatch"):
        gov.AuthorizationLedger(tmp_path / "p.db", approver_public_key="another key")
