"""Every binding of the adoption transaction, the database guards, and tampering with the exported ledger."""
import copy, json, sqlite3, time
import pytest
from tests import lifecycle as lc
from improver.governance import authorization as gov
from verification.ledger_verifier import verify


@pytest.fixture
def ledger(tmp_path):
    return lc.ledger_at(tmp_path / "l.db")


def commit(ledger, digest, auth, **changes):
    return ledger.commit_adoption(digest, auth, **{"repo": lc.REPO, "commit": lc.COMMIT, **changes})


REPLACE = [
    "INSERT OR REPLACE INTO incumbents SELECT kind, 0, 'x', '{\"id\":\"evil\"}', genesis_authorization_id FROM incumbents",
    "INSERT OR REPLACE INTO authorizations SELECT authorization_id, nonce, auth_hash, 'ISSUED', auth_json FROM authorizations",
    "INSERT OR REPLACE INTO events SELECT seq, '{}', prev, hash FROM events WHERE seq=2",
    "INSERT OR REPLACE INTO events SELECT 99, '{}', prev, 'h' FROM events WHERE seq=2",
    "INSERT OR REPLACE INTO receipts SELECT receipt_hash, receipt_id, 'RECORDED', '{}', NULL, NULL FROM receipts",
    "INSERT OR REPLACE INTO adoptions SELECT proposal_sha256, kind, 'PENDING', '{}', 'x', 'x', candidate_receipt, parent_receipt, NULL, NULL, NULL FROM adoptions",
    "INSERT OR REPLACE INTO meta VALUES ('mode', 'production')", "INSERT INTO meta VALUES ('extra', 'x')",
    "UPDATE meta SET value='production'", "DELETE FROM meta", "UPDATE receipts SET verification_json='{}'",
    "UPDATE OR REPLACE authorizations SET nonce='x'",
    *[f"UPDATE OR REPLACE {t} SET rowid=(SELECT min(rowid) FROM {t}) WHERE rowid=(SELECT max(rowid) FROM {t})"
      for t in ("authorizations", "receipts")],
    "INSERT OR REPLACE INTO authorizations(rowid, authorization_id, nonce, auth_hash, status, auth_json) VALUES (1,'a','b','c','ISSUED','{}')"]


def unchanged(ledger):
    assert ledger.incumbent("MECHANISM")["version"] == 0
    assert ledger.incumbent("MECHANISM")["config"] == lc.PARENT


def test_commit_replaces_the_incumbent_and_names_its_transaction(tmp_path):
    ledger, digest, auth = lc.pending(tmp_path / "l.db")
    out = commit(ledger, digest, auth)
    assert ledger.incumbent("MECHANISM")["config"] == lc.CANDIDATE
    assert out["transaction_id"] in [e["hash"] for e in ledger.export()["events"]]
    assert verify(ledger.export())["ok"]


OTHER = "d" * 64
SUBSTITUTIONS = {
    "candidate receipt of another candidate": (dict(new=lambda: lc.receipt({**lc.CANDIDATE, "strategy": "x"}, .9)), "candidate"),
    "parent receipt of another parent": (dict(old=lambda: lc.receipt({**lc.PARENT, "strategy": "x"}, .1)), "candidate"),
    "receipt for other tasks": (dict(new=lambda: lc.receipt(lc.CANDIDATE, .9, task={**lc.TASK, "seeds": [2]})), "task"),
    "receipt under another policy": (dict(new=lambda: lc.receipt(lc.CANDIDATE, .9, policy={"id": "q"})), "policy"),
    "receipt of another generation": (dict(new=lambda: lc.receipt(lc.CANDIDATE, .9, generation=2)), "generation"),
    "receipt of another commit": (dict(new=lambda: lc.receipt(lc.CANDIDATE, .9, commit="e" * 40)), "commit"),
    "receipt of a failed run": (dict(new=lambda: lc.receipt(lc.CANDIDATE, .9, failed=True)), "failed_evaluation"),
    "development instead of holdout tasks": (dict(new=lambda: lc.receipt(lc.CANDIDATE, .9, task={**lc.TASK, "purpose": "development"})), "task"),
    "no gain": (dict(new=lambda: lc.receipt(lc.CANDIDATE, .1)), "gain_not_shown"),
}


@pytest.mark.parametrize("name", SUBSTITUTIONS)
def test_wrong_receipt_cannot_support_a_proposal(ledger, name):
    make, reason = SUBSTITUTIONS[name]
    with pytest.raises(gov.AuthorizationError, match=reason):
        ledger.propose_adoption(lc.proposal(ledger, **{k: v() for k, v in make.items()}), commit=lc.COMMIT)
    unchanged(ledger)


@pytest.mark.parametrize("change,reason", [
    (dict(candidate_receipt=OTHER), "unknown_receipt"), (dict(candidate_receipt=None), "needs_receipts"),
    (dict(parent_version=1), "stale_parent"), (dict(parent_sha256=OTHER), "stale_parent"),
    (dict(candidate={"id": "swap"}), "candidate_hash_mismatch"), (dict(rule="always"), "rule_not_allowed|bad_rule"), (dict(rule="paired_gate.v1"), "rule_not_allowed"),
    (dict(kind="OTHER"), "bad_proposal"), (dict(extra=1), "bad_proposal"),
    (dict(kind="SEARCH_MEMORY", rule="advisory.v1"), "bad_rule")])
def test_malformed_or_stale_proposal(ledger, change, reason):
    with pytest.raises(gov.AuthorizationError, match=reason):
        ledger.propose_adoption({**lc.proposal(ledger), **change}, commit=lc.COMMIT)
    unchanged(ledger)


def test_unverified_or_refused_receipt(ledger):
    bad = lc.receipt(lc.CANDIDATE, .9)
    bad["isolation"]["satisfies_required"] = False
    bad["receipt_hash"] = gov._sha256({k: v for k, v in bad.items() if k not in ("receipt_hash", "signature")})
    with pytest.raises(gov.AuthorizationError, match="receipt_refused"):
        ledger.record_receipt(bad)
    assert ledger.receipt(bad["receipt_hash"])["status"] == "REJECTED"
    with pytest.raises(gov.AuthorizationError, match="receipt_refused"):
        ledger.propose_adoption(lc.proposal(ledger, new=bad), commit=lc.COMMIT)
    assert verify(ledger.export())["errors"]  # the offline verifier shows the refused receipt too


@pytest.mark.parametrize("change", [dict(candidate_id="x"), dict(candidate_code_sha256=OTHER), dict(task_spec_sha256=OTHER),
                                    dict(policy_sha256=OTHER), dict(repo="x"), dict(commit="x"), dict(generation=2),
                                    dict(parent_generation=5), dict(proposal_sha256=OTHER)])
def test_approval_for_something_else(ledger, change):
    prop = lc.proposal(ledger); digest = ledger.propose_adoption(prop, commit=lc.COMMIT)
    with pytest.raises(gov.AuthorizationError, match="scope_mismatch"):
        commit(ledger, digest, lc.approve(ledger, digest, prop, **change))
    unchanged(ledger)
    assert ledger.adoption(digest)["state"] == "PENDING"
    assert json.loads(ledger.export()["events"][-1]["body_json"])["event"] == "REFUSED"


def test_expired_revoked_unregistered_and_missing_approval(ledger):
    prop = lc.proposal(ledger); digest = ledger.propose_adoption(prop, commit=lc.COMMIT)
    revoked = lc.approve(ledger, digest, prop); ledger.mark_revoked(revoked["authorization_id"], reason="r", actor="a")
    for auth, reason in ((lc.approve(ledger, digest, prop, now=int(time.time()) - 100, ttl_seconds=10), "expired"),
                         (revoked, "not_issued:REVOKED"),
                         (lc.approve(ledger, digest, prop, register=False), "unknown_authorization"), (None, "authorization_not_object")):
        with pytest.raises(gov.AuthorizationError, match=reason):
            commit(ledger, digest, auth)
    unchanged(ledger)


def test_a_busy_verifier_is_not_a_verdict(ledger, monkeypatch):
    r = lc.receipt(lc.CANDIDATE, .9)
    with monkeypatch.context() as m:
        m.setattr(gov.sys, "executable", "/nonexistent")
        with pytest.raises(gov.AuthorizationError, match="verifier_unavailable"):
            ledger.record_receipt(r)
    assert ledger.receipt(r["receipt_hash"])["status"] == "RECORDED"
    assert ledger.verify_receipt(r["receipt_hash"])["status"] == "VERIFIED"


@pytest.mark.parametrize("change", [lambda r: r["result"].update(mean_quality=.999), lambda r: r["execution"].update(n_evals=5),
                                    lambda r: r["execution"].update(n_failures=1), lambda r: r["result"].update(rows=[])])
def test_summary_must_follow_from_rows(ledger, change):
    r = lc.receipt(lc.CANDIDATE, .9); change(r)
    r["result_sha256"] = gov._sha256(r["result"])
    r["receipt_hash"] = gov._sha256({k: v for k, v in r.items() if k not in ("receipt_hash", "signature")})
    with pytest.raises(gov.AuthorizationError, match="rows"):
        ledger.record_receipt(r)


def test_results_cannot_be_left_out(ledger):
    """12 results with the bad ones removed, and every total recomputed."""
    from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite
    r = evaluate_mechanism(lc.CANDIDATE, make_task_suite("s", "hold", 4), [0], policy=lc.POLICY, evaluator_commit=lc.COMMIT, purpose="holdout")["execution_receipt"]
    full = copy.deepcopy(r); rows = r["result"]["rows"]
    for kept in (sorted(rows, key=lambda x: -x["quality"])[:3], rows[:-1] + rows[:1]):
        r["result"].update(rows=kept, mean_quality=sum(x["quality"] for x in kept) / len(kept)); r["execution"]["n_evals"] = len(kept)
        r["receipt_id"] = f"short-{len(kept)}"  # a refused receipt stays on record under its id
        r["result_sha256"] = gov._sha256(r["result"])
        r["receipt_hash"] = gov._sha256({k: v for k, v in r.items() if k not in ("receipt_hash", "signature")})
        with pytest.raises(gov.AuthorizationError, match="rows_do_not_cover_all_tasks"):
            ledger.record_receipt(r)
    ledger.record_receipt(full)


def test_approval_works_in_one_ledger_only(tmp_path):
    one, two = (lc.ledger_at(tmp_path / n) for n in ("1.db", "2.db"))
    auth = gov.LocalDevApprover(one).approve(gov.EXECUTE, lc.execution_scope())
    with pytest.raises(gov.AuthorizationError, match="approval_for_another_ledger"):
        two.register(auth)


def test_older_copy_put_back_is_noticed(tmp_path):
    """The used approval is unused in the old copy. Without a known head nothing can notice; with one it is refused."""
    ledger, digest, auth = lc.pending(tmp_path / "l.db"); old = ledger.path.read_bytes()
    commit(ledger, digest, auth); head = ledger.head
    assert gov.AuthorizationLedger(ledger.path, expected_head=head).incumbent("MECHANISM")["version"] == 1
    ledger.path.write_bytes(old)
    with pytest.raises(gov.AuthorizationError, match="ledger_rolled_back"):  # a process that saw the newer history
        commit(ledger, digest, auth)
    with pytest.raises(gov.AuthorizationError, match="ledger_rolled_back"):  # a new process that was told the head
        gov.AuthorizationLedger(ledger.path, expected_head=head)
    ledger.path.unlink()
    with pytest.raises(gov.AuthorizationError, match="ledger_rolled_back"):  # the file removed
        gov.AuthorizationLedger(ledger.path, expected_head=head)
    assert not ledger.path.exists() or not ledger.path.stat().st_size


def test_caller_cannot_choose_the_clock(ledger):
    prop = lc.proposal(ledger); digest = ledger.propose_adoption(prop, commit=lc.COMMIT)
    old = lc.approve(ledger, digest, prop, now=int(time.time()) - 90000)
    with pytest.raises(TypeError):
        commit(ledger, digest, old, now=int(time.time()) - 90000)


def test_first_configuration_needs_its_own_approval(tmp_path):
    ledger = gov.AuthorizationLedger(tmp_path / "g.db"); where = dict(repo=lc.REPO, commit=lc.COMMIT)
    auth = ledger.register(gov.issue_authorization(issued_by="t", action=gov.GENESIS, **gov.genesis_scope("MECHANISM", lc.PARENT, **where)))
    for kind, config, a in (("MECHANISM", {"id": "evil"}, auth), ("POLICY", lc.PARENT, auth), ("MECHANISM", lc.PARENT, None)):
        with pytest.raises(gov.AuthorizationError):
            ledger.initialize(kind, config, a, **where)
    ledger.initialize("MECHANISM", lc.PARENT, auth, **where)
    with pytest.raises(gov.AuthorizationError, match="incumbent_exists"):
        ledger.initialize("MECHANISM", lc.PARENT, auth, **where)


def test_rejected_proposal_is_final(ledger):
    prop = lc.proposal(ledger); digest = ledger.propose_adoption(prop, commit=lc.COMMIT)
    auth = lc.approve(ledger, digest, prop)
    ledger.reject_adoption(digest, reason="no", actor="a")
    for again in (lambda: commit(ledger, digest, auth), lambda: ledger.propose_adoption(prop, commit=lc.COMMIT)):
        with pytest.raises(gov.AuthorizationError, match="not_pending:REJECTED"):
            again()
    unchanged(ledger)


def test_old_parent_cannot_return(ledger):
    """parent -> A -> parent: a proposal made against the first parent stays stale."""
    prop = lc.proposal(ledger); stale = ledger.propose_adoption(prop, commit=lc.COMMIT); auth = lc.approve(ledger, stale, prop)
    first = lc.proposal(ledger, {**lc.CANDIDATE, "id": "A"}); d = ledger.propose_adoption(first, commit=lc.COMMIT)
    commit(ledger, d, lc.approve(ledger, d, first))
    back = {**gov.make_proposal(kind="MECHANISM", candidate=lc.PARENT, parent=first["candidate"], parent_version=1, generation=1,
                                parent_generation=0, policy_sha256=prop["policy_sha256"], rule="mean_gain.v1", task_spec_sha256=prop["task_spec_sha256"],
                                candidate_receipt=ledger.record_receipt(lc.receipt(lc.PARENT, .95))["receipt_hash"],
                                parent_receipt=ledger.record_receipt(lc.receipt(first["candidate"], .2))["receipt_hash"])}
    d = ledger.propose_adoption(back, commit=lc.COMMIT); commit(ledger, d, lc.approve(ledger, d, back))
    assert ledger.incumbent("MECHANISM")["config"] == lc.PARENT
    with pytest.raises(gov.AuthorizationError, match="stale_parent"):
        commit(ledger, stale, auth)


@pytest.mark.parametrize("statement", [
    "UPDATE incumbents SET version=1, config_sha256='x'", "UPDATE incumbents SET config_json='{}'", "DELETE FROM incumbents",
    "INSERT INTO incumbents VALUES ('POLICY', 3, 'x', '{}', 'a')", "DELETE FROM events", "UPDATE events SET body_json='{}'",
    "UPDATE adoptions SET state='COMMITTED', authorization_id='a', version=1", "UPDATE adoptions SET proposal_json='{}'",
    "UPDATE adoptions SET state='DONE'", "UPDATE authorizations SET auth_json='{}'", "DELETE FROM authorizations",
    "UPDATE receipts SET receipt_json='{}'", "UPDATE receipts SET status='REJECTED'",
    "INSERT INTO executions VALUES ('e', (SELECT authorization_id FROM authorizations), 'STARTED', 'o', NULL)", *REPLACE])
def test_database_refuses_forbidden_transitions(tmp_path, statement):
    """Plain SQL, so a caller that skips the Python checks is refused too."""
    ledger, _, _ = lc.pending(tmp_path / "l.db")
    conn = sqlite3.connect(ledger.path)
    with pytest.raises(sqlite3.OperationalError if "rowid" in statement else sqlite3.IntegrityError):  # there is no rowid
        conn.execute(statement)
    conn.close(); unchanged(ledger)
    assert verify(ledger.export())["ok"]


def test_corrupted_and_truncated_database(tmp_path):
    ledger, digest, auth = lc.pending(tmp_path / "l.db")
    raw = ledger.path.read_bytes()
    for name, data in (("cut", raw[:len(raw) // 2]), ("noise", b"x" * 5000), ("overwritten", raw[:4096] + b"\0" * (len(raw) - 4096))):
        path = tmp_path / name; path.write_bytes(data)
        with pytest.raises(gov.AuthorizationError):
            broken = gov.AuthorizationLedger(path); broken.commit_adoption(digest, auth, repo=lc.REPO, commit=lc.COMMIT)


def test_ledger_edited_with_its_guards_removed_is_refused(tmp_path):
    ledger, digest, auth = lc.pending(tmp_path / "l.db")
    conn = sqlite3.connect(ledger.path)
    conn.execute("DROP TRIGGER receipt_is_final"); conn.execute("DROP TRIGGER incumbent_needs_commit")
    for statement in ("UPDATE receipts SET receipt_json=replace(receipt_json, '0.9', '0.8')",
                      "UPDATE incumbents SET config_json=replace(config_json, 'ucb', 'xxx')"):
        conn.execute("BEGIN" if not conn.in_transaction else "SELECT 1"); conn.execute(statement); conn.commit()
        with pytest.raises(gov.AuthorizationError, match="ledger_corrupt"):
            commit(ledger, digest, auth)


# --- offline verifier ---
@pytest.fixture(scope="module")
def export(tmp_path_factory):
    folder = tmp_path_factory.mktemp("export")
    ledger = lc.ledger_at(folder / "l.db")
    auth = ledger.register(gov.issue_authorization(issued_by="t", action=gov.EXECUTE, **lc.execution_scope()))
    ledger.begin_execution(auth, execution_id="e1", **lc.execution_scope())
    link = {"execution_id": "e1", "authorization_id": auth["authorization_id"]}
    new = lc.receipt(lc.PROGRAM, .9, link=link); ledger.finish_execution("e1", new)
    prop = lc.proposal(ledger, lc.PROGRAM, new=new); digest = ledger.propose_adoption(prop, commit=lc.COMMIT)
    commit(ledger, digest, lc.approve(ledger, digest, prop))
    data = ledger.export()
    assert verify(data)["ok"], verify(data)["errors"]
    return data


def edit(row, field, change):
    body = json.loads(row[field]); change(body); row[field] = json.dumps(body, sort_keys=True, separators=(",", ":"))


TAMPER = {
    "modified adoption record": lambda x: edit(x["adoptions"][0], "proposal_json", lambda p: p.update(rule="other")),
    "receipt substitution": lambda x: x["receipts"][0].update(receipt_json=x["receipts"][1]["receipt_json"]),
    "authorization substitution": lambda x: x["adoptions"][0].update(authorization_id=x["executions"][0]["authorization_id"]),
    "candidate substitution": lambda x: edit(x["adoptions"][0], "proposal_json", lambda p: p["candidate"].update(id="z")),
    "incorrect parent generation": lambda x: edit(x["authorizations"][0], "auth_json", lambda a: a["scope"].update(parent_generation=9)),
    "invalid state transition": lambda x: x["executions"][0].update(state="UNKNOWN"),
    "adoption set back to pending": lambda x: x["adoptions"][0].update(state="PENDING"),
    "receipt marked verified without verification": lambda x: x["events"].pop([json.loads(e["body_json"])["event"] for e in x["events"]].index("VERIFY")),
    "duplicate adoption record": lambda x: x["adoptions"].append({**x["adoptions"][0], "proposal_sha256": OTHER, "version": 2}),
    "missing receipt": lambda x: x["receipts"].pop(0),
    "history cut at the end": lambda x: x["events"].pop(),
    "history cut in the middle": lambda x: x["events"].pop(3),
    "history edited": lambda x: edit(x["events"][2], "body_json", lambda e: e.update(ts=0)),
    "incorrect configuration hash": lambda x: x["incumbents"][0].update(config_sha256=OTHER),
    "configuration replaced": lambda x: x["incumbents"][0].update(config_json='{"id":"evil"}'),
    "mode changed": lambda x: [m.update(value="production") for m in x["meta"] if m["key"] == "mode"],
    "approval shown as unused": lambda x: x["authorizations"][0].update(status="ISSUED"),
    "ledger id changed": lambda x: [m.update(value="other") for m in x["meta"] if m["key"] == "ledger_id"],
    "table missing": lambda x: x.pop("executions"),
}


@pytest.mark.parametrize("name", TAMPER)
def test_offline_verifier_finds(export, name):
    data = copy.deepcopy(export); TAMPER[name](data)
    assert not verify(data)["ok"]


def test_expected_head_finds_a_replaced_history(export, tmp_path):
    other, _, _ = lc.pending(tmp_path / "o.db")
    assert verify(other.export())["ok"] and not verify(other.export(), verify(export)["head"])["ok"]
