"""Stage 20.33: one test per attack in the directive, against ledgers that have an outside witness wherever it matters.
Each test writes what really happened to the evidence matrix (fixture `matrix`)."""
import copy, hashlib, json, os, shutil, sqlite3, subprocess, sys, time
from pathlib import Path
import pytest
import run_rsix
from improver.adaptive_improver.families import FEATURES, start_solver
from improver.adaptive_improver.state import Knowledge
from improver.evaluation_engine import evaluator as ev
from improver.governance import authorization as gov
from improver.governance.witness import Witness
from scripts.check_public_evidence import check as disclosure
from tests import lifecycle as lc
from verification.ledger_verifier import verify

WITNESS = lc.ROOT / "scripts/witness.py"
GOOD = {**start_solver(), "id": "good", "weights": [3.0, -1.0, -1.0] + [0.0] * (len(FEATURES) - 3)}
LINEAGE = {"generation": 1, "parent_generation": 0}


@pytest.fixture
def home(tmp_path, monkeypatch):
    folder = tmp_path / "witness"
    subprocess.run([sys.executable, str(WITNESS), "init", str(folder)], check=True, capture_output=True)
    monkeypatch.setenv("RSIX_WITNESS_COMMAND", f"{sys.executable} {WITNESS} serve-one {folder}")
    monkeypatch.setenv("RSIX_WITNESS_PUBLIC_KEY_FILE", str(folder / "witness.pub"))
    return folder


@pytest.fixture
def witness(home):
    return Witness.from_environment()


def refused(call, *args, **kwargs):
    """The reason of the refusal, or what came back although it should have been refused."""
    try:
        return f"NOT REFUSED: {call(*args, **kwargs)!r}"[:200]
    except gov.AuthorizationError as exc:
        return str(exc)


def commit(ledger, digest, auth):
    return ledger.commit_adoption(digest, auth, repo=lc.REPO, commit=lc.COMMIT)


def execution(ledger, **changes):
    options = {k: changes.pop(k) for k in ("now", "ttl_seconds", "nonce") if k in changes}
    return ledger.register(gov.issue_authorization(issued_by="t", action=gov.EXECUTE, **options, **lc.execution_scope(**changes)))


def good(ledger):
    report = verify(ledger.export())
    assert report["ok"], report["errors"]
    return report


# --- approvals ---------------------------------------------------------------------------------------------------
def test_valid_authorization(tmp_path, witness, matrix):
    ledger, digest, auth = lc.pending(tmp_path / "l.db", witness=witness)
    out = commit(ledger, digest, auth)
    assert out["version"] == 1 and "witness_checkpoint" not in out and good(ledger)["adoptions"] == {"COMMITTED": 1}
    assert witness.latest(ledger.ledger_id)["head"] == ledger.head
    matrix("valid authorization", "approved proposal with a witness", "adopted once, newest history known to the witness", out["status"])


def test_missing_authorization(tmp_path, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db")
    out = [refused(ledger.begin_execution, a, execution_id="e", **lc.execution_scope()) for a in (None, {}, "yes")]
    assert not any(o.startswith("NOT REFUSED") for o in out) and not ledger.export()["executions"]
    matrix("missing authorization", "execution without an approval", "refused, nothing started", out)


def signer(folder):
    key, public = folder / "key", folder / "pub"
    subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519", "-out", key], check=True, capture_output=True)
    subprocess.run(["openssl", "pkey", "-in", key, "-pubout", "-out", public], check=True, capture_output=True)

    def sign(auth):
        message = folder / "message"; message.write_text(auth["authorization_hash"])
        return {**auth, "signature": subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", key, "-rawin", "-in", message],
                                                    check=True, capture_output=True).stdout.hex()}
    return sign, public.read_text()


def test_invalid_signature(tmp_path, matrix):
    (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    sign, public = signer(tmp_path / "a"); stranger, _ = signer(tmp_path / "b")
    ledger = gov.AuthorizationLedger(tmp_path / "p.db", approver_public_key=public)
    auth = gov.issue_authorization(issued_by="t", action=gov.EXECUTE, ledger_id=ledger.ledger_id, **lc.execution_scope())
    signed = sign(auth)
    out = [refused(ledger.register, a) for a in (auth, stranger(auth), {**signed, "signature": "00" * 64}, {**signed, "signature": "zz"})]
    assert not any(o.startswith("NOT REFUSED") for o in out)
    assert ledger.register(signed)["status"] == "ISSUED"
    matrix("invalid signature", "no signature, a stranger's, a wrong one, no hexadecimal text", "all refused, the genuine one accepted", out)


def test_expired_authorization(tmp_path, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db")
    out = refused(lambda: ledger.begin_execution(execution(ledger, now=int(time.time()) - 100, ttl_seconds=10), execution_id="e", **lc.execution_scope()))
    assert "expired" in out
    matrix("expired authorization", "approval that ended 90 seconds ago", "refused", out)


def test_replayed_authorization(tmp_path, witness, matrix):
    ledger, digest, auth = lc.pending(tmp_path / "l.db", witness=witness)
    commit(ledger, digest, auth)
    run = execution(ledger); ledger.begin_execution(run, execution_id="e1", **lc.execution_scope())
    out = [refused(commit, ledger, digest, auth), refused(ledger.begin_execution, run, execution_id="e2", **lc.execution_scope())]
    assert not any(o.startswith("NOT REFUSED") for o in out) and ledger.incumbent("MECHANISM")["version"] == 1
    matrix("replayed authorization", "a used adoption approval and a used execution approval again", "both refused", out)


def test_duplicate_nonce(tmp_path, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db")
    execution(ledger, nonce="n" * 32)
    out = refused(execution, ledger, nonce="n" * 32, candidate_id="another")
    assert not out.startswith("NOT REFUSED")
    matrix("duplicate nonce", "second approval with a nonce that was used", "refused", out)


# --- substitution ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("name,change", [
    ("modified candidate", {"candidate_id": "z"}), ("modified code", {"candidate_code_sha256": "0" * 64}),
    ("modified task definition", {"task_spec_sha256": "0" * 64}), ("modified evaluation policy", {"policy_sha256": "0" * 64}),
    ("stale generation", {"generation": 7}), ("wrong commit", {"commit": "d" * 40}), ("wrong repository", {"repo": "other/repo"})])
def test_substitution(tmp_path, witness, matrix, name, change):
    """The approval is for one thing and is used for another: at execution, and at adoption."""
    ledger, digest, _ = lc.pending(tmp_path / "l.db", witness=witness)
    prop = json.loads(ledger.adoption(digest)["proposal_json"])
    wrong = lc.approve(ledger, digest, prop, **change)
    out = [refused(ledger.begin_execution, execution(ledger), execution_id="e", **lc.execution_scope(**change)), refused(commit, ledger, digest, wrong)]
    assert not any(o.startswith("NOT REFUSED") for o in out) and ledger.incumbent("MECHANISM")["version"] == 0 and good(ledger)
    matrix(name, "approval used for something else, at execution and at adoption", "both refused, incumbent unchanged", out)


def test_wrong_parent(tmp_path, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db")
    prop = lc.proposal(ledger)
    out = [refused(ledger.propose_adoption, {**prop, **c}, commit=lc.COMMIT) for c in
           ({"parent_sha256": "0" * 64}, {"parent_version": 1}, {"parent_version": -1}, {"parent_receipt": prop["candidate_receipt"]})]
    assert not any(o.startswith("NOT REFUSED") for o in out)
    matrix("wrong parent", "another parent, a future version, a parent receipt of something else", "all refused", out)


def test_modified_receipt(tmp_path, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db")
    r = lc.receipt(lc.CANDIDATE, 0.9); r["result"]["mean_quality"] = 0.99
    summary = lc.receipt(lc.CANDIDATE, 0.9); summary["result"]["mean_quality"] = 0.99
    body = {k: v for k, v in summary.items() if k != "receipt_hash"}; summary["receipt_hash"] = gov._sha256(body)

    def use(receipt):
        ledger.record_receipt(receipt)
        prop = {**lc.proposal(ledger, new=lc.receipt(lc.CANDIDATE, 0.5)), "candidate_receipt": receipt["receipt_hash"]}
        return ledger.propose_adoption(prop, commit=lc.COMMIT)
    out = [refused(use, r), refused(use, summary)]
    assert not any(o.startswith("NOT REFUSED") for o in out) and not ledger.export()["adoptions"]
    matrix("modified receipt", "changed score with the old hash, and with a new matching hash", "both refused", out)


def test_modified_adoption_decision(tmp_path, matrix):
    ledger, digest, auth = lc.pending(tmp_path / "l.db")
    commit(ledger, digest, auth)
    with sqlite3.connect(ledger.path) as conn, pytest.raises(sqlite3.IntegrityError) as stopped:
        conn.execute("UPDATE adoptions SET state='REJECTED'")
    out, data = [str(stopped.value)], ledger.export()
    for change in ({"state": "REJECTED"}, {"version": 5}, {"candidate_sha256": "0" * 64}):
        forged = copy.deepcopy(data); forged["adoptions"][0].update(change)
        report = verify(forged); out.append(report["errors"][:1])
        assert not report["ok"]
    matrix("modified adoption decision", "changed in the database, and in the exported file", "database refuses, verifier finds each", out)


# --- the ledger itself -------------------------------------------------------------------------------------------
def test_ledger_rollback(tmp_path, home, witness, matrix):
    """An older copy put back, also with a fresh process that remembers nothing."""
    ledger, digest, auth = lc.pending(tmp_path / "l.db", witness=witness)
    older = tmp_path / "older"; shutil.copy(ledger.path, older)
    commit(ledger, digest, auth)
    shutil.copy(older, ledger.path)
    out = [refused(gov.AuthorizationLedger, ledger.path, witness=witness), refused(gov.AuthorizationLedger, ledger.path),
           refused(commit, ledger, digest, auth)]
    assert out[0] == "ledger_rolled_back" and out[1] == "witness_missing_or_changed" and not out[2].startswith("NOT REFUSED")
    matrix("ledger rollback", "older copy put back after an adoption", "refused by a new process, and also without the witness", out,
           "whoever also controls the witness can roll back both")


def test_ledger_truncation(tmp_path, witness, matrix):
    ledger, digest, auth = lc.pending(tmp_path / "l.db", witness=witness)
    commit(ledger, digest, auth)
    with sqlite3.connect(ledger.path) as conn:  # someone with write access removes the guards first
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
            conn.execute(f'DROP TRIGGER "{name}"')
        conn.execute("DELETE FROM events WHERE seq > (SELECT max(seq) - 1 FROM events)")
    out = refused(gov.AuthorizationLedger, ledger.path, witness=witness)
    assert not out.startswith("NOT REFUSED")
    matrix("ledger truncation", "last event deleted after removing the triggers", "refused", out)


def test_ledger_replacement(tmp_path, witness, matrix):
    """A new history under the old id: built honestly, only shorter."""
    ledger, digest, auth = lc.pending(tmp_path / "l.db", witness=witness)
    commit(ledger, digest, auth)
    other = lc.ledger_at(tmp_path / "other.db")
    with sqlite3.connect(other.path) as conn:
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
            conn.execute(f'DROP TRIGGER "{name}"')
        conn.execute("UPDATE meta SET value=? WHERE key='ledger_id'", (ledger.ledger_id,))
        conn.execute("INSERT INTO meta VALUES ('witness_public_key', ?)", (witness.public_key,))
    out = refused(gov.AuthorizationLedger, other.path, witness=witness)
    assert not out.startswith("NOT REFUSED")
    matrix("ledger replacement", "another ledger under the same id", "refused", out)


def test_unauthorized_state_mutation(tmp_path, matrix):
    ledger, _, _ = lc.pending(tmp_path / "l.db")
    out = []
    for sql in ("UPDATE incumbents SET version=version+1", "DELETE FROM events", "UPDATE authorizations SET status='ISSUED'", "DELETE FROM receipts",
                "UPDATE events SET body_json='{}'", "DELETE FROM incumbents"):
        with sqlite3.connect(ledger.path) as conn:
            conn.execute("PRAGMA foreign_keys=ON")
            try:
                changed = conn.execute(sql).rowcount
                out.append(f"NOT REFUSED: {sql}" if changed and "status='ISSUED'" not in sql else "no effect"); conn.rollback()
            except sqlite3.IntegrityError as exc:
                out.append(str(exc))
    assert not any(o.startswith("NOT REFUSED") for o in out) and good(ledger)
    matrix("unauthorized state mutation", "plain SQL on six tables without an approval", "refused by the database", out,
           "someone who may alter the file can remove the triggers first; then the hash chain and the witness are what is left")


# --- several at once ---------------------------------------------------------------------------------------------
def test_concurrent_approvals(tmp_path, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db")
    auth = gov.issue_authorization(issued_by="t", action=gov.EXECUTE, **lc.execution_scope())
    out = lc.race(tmp_path / "b", *[("approve", ledger.path, {"auth": auth})] * 4)
    assert len(ledger.export()["authorizations"]) == 2 and good(ledger)  # the genesis approval and this one
    matrix("concurrent approvals", "4 processes register the same approval", "stored once", out)


def test_concurrent_executions(tmp_path, home, witness, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db", witness); auth, work = execution(ledger), tmp_path / "work"
    out = lc.race(tmp_path / "b", *[("execute", ledger.path, {"auth": auth, "execution_id": f"e{i}", "work": str(work)}) for i in range(4)])
    assert sum("ok" in r for r in out) == 1 and work.read_text() == "ran\n"
    matrix("concurrent executions", "4 processes, one approval", "work done once", out)


def test_concurrent_adoption(tmp_path, home, witness, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db", witness); calls = []
    for name in "abc":
        prop = lc.proposal(ledger, {**lc.CANDIDATE, "id": name}); digest = ledger.propose_adoption(prop, commit=lc.COMMIT)
        calls.append(("commit", ledger.path, {"digest": digest, "auth": lc.approve(ledger, digest, prop)}))
    out = lc.race(tmp_path / "b", *calls)
    # a loser may move the history between certificate and commit; then nobody wins this round and the winner tries again
    retried = [lc.result(lc.spawn(*c[:2], **c[2])) for c in calls]
    assert ledger.incumbent("MECHANISM")["version"] == 1 and sum("ok" in r for r in out + retried) == 1 and good(ledger)["adoptions"]["COMMITTED"] == 1
    matrix("concurrent adoption", "3 processes adopt 3 different candidates for one parent, with a witness, then retry", "exactly 1 adopted", out + retried)


# --- crashes -----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("name,point,worked,state", [
    ("crash before execution", "before:start", False, None), ("crash during execution", "after:start", False, "UNKNOWN"),
    ("crash after execution", "work_done", True, "UNKNOWN"), ("crash before receipt", "before:finish", True, "UNKNOWN"),
    ("crash after receipt", "after:finish", True, "COMPLETED")])
def test_crash_around_execution(tmp_path, home, witness, matrix, name, point, worked, state):
    ledger = lc.ledger_at(tmp_path / "l.db", witness); auth = execution(ledger)
    call = {"auth": auth, "work": str(tmp_path / "work")}
    assert lc.result(lc.spawn("execute", ledger.path, kill_at=point, execution_id="e1", **call)) == {"killed": True}
    lc.result(lc.spawn("recover", ledger.path))
    rows = {r["execution_id"]: r["state"] for r in ledger.export()["executions"]}
    again = lc.result(lc.spawn("execute", ledger.path, execution_id="e2", **call))
    assert Path(call["work"]).exists() == (worked or state is None) and rows.get("e1") == state and ("ok" in again) == (state is None) and good(ledger)
    matrix(name, f"SIGKILL at {point}, restart, recovery, second try", "never repeated on a used approval",
           {"state": state or "not started", "second try": again}, "unknown work may have had an effect" if state == "UNKNOWN" else "")


@pytest.mark.parametrize("point,version", [("before:adopt", 0), ("adoption_half_written", 0), ("after:adopt", 1)])
def test_crash_during_adoption(tmp_path, home, witness, matrix, point, version):
    """The witness has already certified the adoption; the restarted process must be able to finish it, and only it."""
    ledger, digest, auth = lc.pending(tmp_path / "l.db", witness=witness)
    call = {"digest": digest, "auth": auth}
    assert lc.result(lc.spawn("commit", ledger.path, kill_at=point, **call)) == {"killed": True}
    lc.result(lc.spawn("recover", ledger.path))
    assert ledger.incumbent("MECHANISM")["version"] == version
    again = lc.result(lc.spawn("commit", ledger.path, **call))
    assert ledger.incumbent("MECHANISM")["version"] == 1 and ("ok" in again) == (version == 0) and good(ledger)
    matrix("crash during adoption", f"SIGKILL at {point}, restart, second try", "all or nothing, adopted exactly once", {"after crash": version, "second try": again})


def test_recovery_after_interruption(tmp_path, home, witness, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db", witness); auth = execution(ledger)
    lc.result(lc.spawn("execute", ledger.path, kill_at="work_done", auth=auth, execution_id="e1", work=str(tmp_path / "w")))
    assert lc.result(lc.spawn("recover", ledger.path, kill_at="recovery_half_written")) == {"killed": True}
    out = [lc.result(lc.spawn("recover", ledger.path))["ok"]["unknown_executions"] for _ in range(2)]
    assert out == [["e1"], []] and good(ledger)
    matrix("recovery after interrupted transaction", "recovery itself killed, then run twice", "recorded once as unknown", out)


# --- sandbox -----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("name", ["missing sandbox", "failed sandbox initialization"])
def test_sandbox(tmp_path, monkeypatch, matrix, name):
    if name == "missing sandbox":
        real = shutil.which
        monkeypatch.setattr(shutil, "which", lambda n, *a, **k: None if n == "bwrap" else real(n, *a, **k))
    else:
        fake = tmp_path / "bin/bwrap"; fake.parent.mkdir()
        fake.write_text("#!/bin/sh\necho 'bwrap: setting up namespaces failed' >&2\nexit 1\n"); fake.chmod(0o755)
        from improver.invention_engine import launch
        monkeypatch.setattr(launch, "BWRAP", fake)
    governance = run_rsix.open_governance(tmp_path / "run", "local-dev", "paired")
    r = ev.evaluate_mechanism(lc.PROGRAM, ev.make_task_suite("sandbox", "dev", 1, 8), [1], governance=governance, policy={}, purpose="development", **LINEAGE)
    receipt = r["execution_receipt"]
    assert r["n_failures"] and receipt["rejection_reason"] and not receipt["execution"].get("attested_runs")
    assert all(row["failed"] for row in receipt["result"]["rows"])
    matrix(name, "a program candidate is evaluated", "never run unprotected; recorded as failed", r["failure_reasons"][:1])


# --- evidence and confidentiality --------------------------------------------------------------------------------
def test_evidence_manifest_tampering(tmp_path, matrix):
    """One changed byte in a listed file, and one changed line in the list."""
    folder = tmp_path / "e"; folder.mkdir(); (folder / "a.json").write_text('{"score": 0.5}')
    line = hashlib.sha256((folder / "a.json").read_bytes()).hexdigest()
    ok = lambda text: subprocess.run(["sha256sum", "-c", "--strict", "-"], input=text, cwd=folder, capture_output=True, text=True).returncode == 0
    assert ok(f"{line}  a.json\n")
    out = {"wrong hash accepted": ok(f"{'0' * 64}  a.json\n"), "broken line accepted": ok("nonsense\n")}
    (folder / "a.json").write_text('{"score": 0.6}'); out["changed file accepted"] = ok(f"{line}  a.json\n")
    assert not any(out.values())
    matrix("evidence-manifest tampering", "changed file, changed hash, broken line", "all found", out,
           "someone who changes file and list together is noticed only through the commit")


def test_confidential_data_leakage(tmp_path, matrix):
    from scripts.check_public_evidence import windows
    folder = tmp_path / "e"; folder.mkdir()
    secret = "\n".join(f"value_{i} = combine(value_{i - 1}, weight[{i}], offset)" for i in range(1, 12))
    def problems(name="x.txt", text="plain", kind="PUBLIC"):
        for p in folder.iterdir():
            p.unlink()
        (folder / name).write_text(text)
        (folder / "DISCLOSURE.json").write_text(json.dumps({"files": {"DISCLOSURE.json": "PUBLIC", **({name: kind} if kind else {})}}))
        return disclosure(folder, set(windows(secret)))
    assert problems() == []
    planted = {"key": {"text": "-----BEGIN " + "PRIVATE KEY-----"}, "token": {"text": "ghp_" + "a" * 36}, "private path": {"text": "see /ro" + "ot/x"},
               "mail": {"text": "someone" + "@company.com"}, "confidential file": {"kind": "CONFIDENTIAL"}, "withheld file": {"kind": "WITHHELD"},
               "file without a class": {"kind": None}, "archive": {"name": "x.zip"}, "protected code": {"text": "intro\n" + secret.replace(" = ", "  =  ")}}
    out = {k: problems(**v) for k, v in planted.items()}
    assert all(out.values()) and "value_3" not in json.dumps(out)
    matrix("confidential-data leakage", "nine kinds of planted material", "each refused, and the report does not repeat the text", out,
           "rewritten or described code is not found; that needs a human review")


# --- the witness and the exam of the adaptive engine ------------------------------------------------------------
@pytest.fixture
def loop(tmp_path, witness):
    g = run_rsix.open_governance(tmp_path / "run", "local-dev", "adaptive")
    policy = run_rsix.first_policy("adaptive"); run_rsix.start_lineage(g, start_solver(), policy, "adaptive")
    g.policy = policy
    return g


def scope_of(g, candidate):
    return gov.exam_scope(candidate, policy_sha256=gov._sha256(g.policy), repo=ev.REPO, commit=ev.current_commit(), **LINEAGE)


def exam_call(g, candidate):
    return {"candidate": candidate, "auth": g.approve(gov.EXAM, scope_of(g, candidate)), "scope": scope_of(g, candidate)}


def open_exam(g, candidate):
    c = exam_call(g, candidate)
    return g.ledger.open_exam(c["candidate"], c["auth"], **c["scope"])


def submit(g, candidate, tasks):
    def result(m):
        r = ev.evaluate_mechanism(m, tasks, [0], governance=g, policy=g.policy, purpose="holdout", pairing=ev.PAIRED, **LINEAGE)["execution_receipt"]
        if not g.ledger.receipt(r["receipt_hash"]):
            g.ledger.record_receipt(r)
        return r["receipt_hash"]
    return run_rsix.adopt(g, kind="MECHANISM", candidate=candidate, parent=start_solver(), eligible=True, rule="paired_gate.v3",
                          policy_sha256=gov._sha256(g.policy), candidate_receipt=result(candidate), parent_receipt=result(start_solver()),
                          task_spec_sha256=gov._sha256(ev._task_spec_for_auth(tasks, [0], "holdout", ev.PAIRED)), **LINEAGE)


def test_unlimited_exams(loop, tmp_path, home, matrix):
    """Restore the ledger after each exam to get a fresh one. Without the witness every exam would be number 1."""
    copy_ = tmp_path / "copy"; shutil.copy(loop.ledger.path, copy_)
    first = open_exam(loop, GOOD)["attempt"]
    shutil.copy(copy_, loop.ledger.path)
    out = [refused(gov.AuthorizationLedger, loop.ledger.path, witness=loop.ledger.witness)]
    entries = [json.loads(line) for line in (home / "log.jsonl").read_text().splitlines()]
    assert first == 1 and out == ["ledger_rolled_back"] and sum(e["kind"] == "exam" for e in entries) == 1
    matrix("unlimited fresh exams", "ledger put back after an exam to draw another", "refused; the exam stays in the witness's log", out,
           "a new ledger with a new id starts again at 1; the witness's log shows it")


def test_exam_killed_after_the_ticket(loop, home, matrix):
    """Look at the ticket, dislike it, crash: the exam still counts and cannot be drawn again."""
    call = exam_call(loop, GOOD)
    assert lc.result(lc.spawn("exam", loop.ledger.path, kill_at="before:exam", **call)) == {"killed": True}
    out = [refused(loop.ledger.open_exam, call["candidate"], call["auth"], **call["scope"]), refused(open_exam, loop, GOOD)]
    second = open_exam(loop, {**GOOD, "id": "other"})
    assert all("exam_already_opened" in o or "approval_already_used" in o for o in out) and second["attempt"] == 2 and good(loop.ledger)
    matrix("exam abandoned by a crash", "SIGKILL between ticket and record, then again", "refused; the next exam is number 2", out)


def test_concurrent_exams(loop, tmp_path, home, matrix):
    calls = [("exam", loop.ledger.path, exam_call(loop, GOOD)) for _ in range(3)]
    out = lc.race(tmp_path / "b", *calls)
    exams = [e for e in loop.ledger.export()["events"] if '"event":"EXAM"' in e["body_json"]]
    assert len(exams) <= 1 and sum("ok" in r for r in out) == len(exams) and good(loop.ledger)
    matrix("concurrent exams", "3 processes open the exam of one candidate", "at most 1", out, "if all collide, this candidate has used its exam")


def test_second_adoption_for_one_parent(tmp_path, home, witness, matrix):
    """Two copies of one ledger adopt different candidates: the split is refused."""
    ledger = lc.ledger_at(tmp_path / "l.db", witness); jobs = []
    for name in "ab":
        prop = lc.proposal(ledger, {**lc.CANDIDATE, "id": name}); digest = ledger.propose_adoption(prop, commit=lc.COMMIT)
        jobs.append((digest, lc.approve(ledger, digest, prop)))
    twin = tmp_path / "twin.db"; shutil.copy(ledger.path, twin); second = gov.AuthorizationLedger(twin, witness=witness)
    commit(ledger, *jobs[0]); out = refused(commit, second, *jobs[1])
    assert not out.startswith("NOT REFUSED") and second.incumbent("MECHANISM")["version"] == 0
    matrix("forged lineage", "copy of the ledger adopts another candidate for the same parent", "refused", out)


def test_witness_missing_silent_or_false(tmp_path, home, witness, monkeypatch, matrix):
    ledger, digest, auth = lc.pending(tmp_path / "l.db", witness=witness)
    (tmp_path / "s").mkdir(); _, stranger = signer(tmp_path / "s")
    out = {"no witness": refused(gov.AuthorizationLedger, ledger.path), "other key": refused(gov.AuthorizationLedger, ledger.path, witness=Witness(witness.command, stranger))}
    genuine = witness.latest(ledger.ledger_id)
    for name, command in (("unreachable", ["/nonexistent"]), ("silent", ["true"]), ("says no", ["echo", '{"ok": false, "refused": "no"}']),
                          ("old answer again", ["echo", json.dumps({"ok": True, "entry": genuine})]),
                          ("forged answer", ["echo", json.dumps({"ok": True, "entry": {**genuine, "seq": 1}})])):
        witness.command = command; out[name] = refused(commit, ledger, digest, auth)
    assert not any(o.startswith("NOT REFUSED") for o in out.values()) and ledger.incumbent("MECHANISM")["version"] == 0
    monkeypatch.delenv("RSIX_WITNESS_PUBLIC_KEY_FILE"); assert refused(Witness.from_environment) == "witness_needs_command_and_public_key"
    matrix("witness missing or false", "seven ways", "no adoption without a genuine, current answer", out)


def test_production_adaptive_ledger_needs_a_witness(tmp_path, matrix):
    _, public = signer(tmp_path)
    out = refused(gov.AuthorizationLedger, tmp_path / "p.db", approver_public_key=public, mechanism_rule="paired_gate.v3")
    assert out == "production_rule_needs_witness"
    matrix("production without witness", "adaptive engine, signed approvals, no witness", "refused", out)


def test_exam_of_the_adaptive_engine(loop, matrix):
    out = {"tasks known in advance": refused(submit, loop, GOOD, gov.exam_tasks({"rule": "paired_gate.v3", "seed": "0" * 64})[0])}
    tasks, *_ = gov.exam_tasks(open_exam(loop, GOOD))
    out["part of the exam"] = refused(submit, loop, GOOD, tasks[1:])
    bad = {**start_solver(), "id": "bad", "weights": [-3.0] + [0.0] * (len(FEATURES) - 1)}
    out["worse candidate"] = refused(submit, loop, bad, gov.exam_tasks(open_exam(loop, bad))[0])
    assert not any(o.startswith("NOT REFUSED") for o in out.values())
    assert submit(loop, GOOD, tasks)["adopted"] and good(loop.ledger)
    data = loop.ledger.export()
    for event in data["events"]:
        if '"event":"EXAM"' in event["body_json"]:
            event["body_json"] = event["body_json"].replace('"attempt":1', '"attempt":0', 1)
    assert not verify(data)["ok"]
    matrix("unverified adoption", "self-chosen tasks, part of the exam, a worse candidate", "refused; the better candidate is adopted", out)


@pytest.mark.parametrize("name,change", [
    ("other kind", lambda k: {"schema": "x"}), ("extra field", lambda k: {**k, "note": 1}), ("skipped generation", lambda k: k),
    ("own limits raised", lambda k: {**k, "allocation": {**k["allocation"], "total": 10 ** 6}})])
def test_forged_search_knowledge(loop, matrix, name, change):
    forged = change(copy.deepcopy(Knowledge().dump()))
    out = refused(run_rsix.adopt, loop, kind="SEARCH_MEMORY", candidate=forged, parent=Knowledge().dump(), eligible=True, rule="advisory.v1",
                  policy_sha256=gov._sha256(loop.policy), **LINEAGE)
    assert not out.startswith("NOT REFUSED")
    matrix("forged search knowledge", name, "refused", out, "well-formed false counts are found only by verification/replay_adaptive.py")
