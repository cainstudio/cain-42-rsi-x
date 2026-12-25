"""The exam: first the candidate is fixed, then the ledger draws the tasks. The attacks here worked before Stage 20.32."""
import hashlib, json, subprocess, sys
import pytest
import run_rsix
from improver.evaluation_engine import evaluator as ev
from improver.governance import authorization as gov
from verification.ledger_verifier import exam_spec, verify

PARENT = {"id": "parent", "kind": "param", "strategy": "epsilon_greedy", "epsilon": 1.0, "ucb_c": 1.0, "prior": 0.5, "warmup": 0}
BETTER = {**PARENT, "id": "better", "strategy": "ucb", "ucb_c": 0.2}
POLICY = {**run_rsix.baseline_policy(), "eval_budget": 32}
LINEAGE = {"generation": 1, "parent_generation": 0}
WHERE = lambda: {"repo": ev.REPO, "commit": ev.current_commit()}


@pytest.fixture
def governance(tmp_path):
    g = run_rsix.open_governance(tmp_path, "local-dev", "paired")
    run_rsix.start_lineage(g, PARENT, POLICY)
    return g


def scope_of(candidate):
    return gov.exam_scope(candidate, policy_sha256=gov._sha256(POLICY), **LINEAGE, **WHERE())


def open_exam(g, candidate):
    return g.ledger.open_exam(candidate, g.approve(gov.EXAM, scope_of(candidate)), **scope_of(candidate))


def submit(g, candidate, tasks, seeds=(0,)):
    receipts = []
    for m in (candidate, PARENT):
        r = ev.evaluate_mechanism(m, tasks, list(seeds), governance=g, policy=POLICY, purpose="holdout", pairing=ev.PAIRED, **LINEAGE)["execution_receipt"]
        if not g.ledger.receipt(r["receipt_hash"]):
            g.ledger.record_receipt(r)
        receipts.append(r["receipt_hash"])
    return run_rsix.adopt(g, kind="MECHANISM", candidate=candidate, parent=PARENT, eligible=True, rule=gov.EXAM_RULE,
                          policy_sha256=gov._sha256(POLICY), candidate_receipt=receipts[0], parent_receipt=receipts[1],
                          task_spec_sha256=gov._sha256(ev._task_spec_for_auth(tasks, list(seeds), "holdout", ev.PAIRED)), **LINEAGE)


def test_better_candidate_passes_its_exam_and_the_offline_check(governance):
    exam = open_exam(governance, BETTER)
    tasks, seeds, spec = gov.exam_tasks(exam)
    assert exam["attempt"] == 1 and exam_spec(exam["seed"]) == ([t.uid for t in tasks], spec)  # two separate generators
    assert submit(governance, BETTER, tasks, seeds)["status"] == "COMMITTED"
    export = governance.ledger.export()
    assert verify(export)["ok"], verify(export)["errors"]
    changed = json.loads(json.dumps(export))
    row = next(e for e in changed["events"] if '"EXAM"' in e["body_json"])
    row["body_json"] = row["body_json"].replace(exam["seed"], "0" * 64)
    assert any("not the exam" in e for e in verify(changed)["errors"])


def test_no_exam_and_self_chosen_tasks_are_refused(governance):
    known = ev.make_task_suite("known in advance", "hold", 240, 32)
    with pytest.raises(gov.AuthorizationError, match="no_exam_for_this_candidate"):
        submit(governance, BETTER, known)
    tasks, *_ = gov.exam_tasks(open_exam(governance, BETTER))
    for other in (known, [t for t in tasks if t.domain == "CAUSAL"], tasks[1:], tasks[::-1]):
        with pytest.raises(gov.AuthorizationError, match="tasks_are_not_the_exam"):
            submit(governance, BETTER, other)
    with pytest.raises(gov.AuthorizationError, match="tasks_are_not_the_exam"):
        submit(governance, BETTER, tasks, seeds=(1,))


def test_exam_of_another_candidate_does_not_count(governance):
    tasks, *_ = gov.exam_tasks(open_exam(governance, {**BETTER, "id": "somebody else"}))
    with pytest.raises(gov.AuthorizationError, match="no_exam_for_this_candidate"):
        submit(governance, BETTER, tasks)


def test_every_exam_counts_and_none_can_be_redrawn(governance):
    exams = [open_exam(governance, {**BETTER, "id": f"c{i}"}) for i in range(3)]
    assert [e["attempt"] for e in exams] == [1, 2, 3] and len({e["seed"] for e in exams}) == 3
    with pytest.raises(gov.AuthorizationError, match="exam_already_opened"):
        open_exam(governance, {**BETTER, "id": "c0"})
    approval = governance.approve(gov.EXAM, scope_of(BETTER))
    with pytest.raises(gov.AuthorizationError, match="candidate_hash_mismatch"):
        governance.ledger.open_exam({**BETTER, "ucb_c": 9}, approval, **scope_of(BETTER))
    governance.ledger.open_exam(BETTER, approval, **scope_of(BETTER))
    with pytest.raises(gov.AuthorizationError, match="not_issued"):
        governance.ledger.open_exam(BETTER, approval, **scope_of(BETTER))
    assert verify(governance.ledger.export())["ok"]


def test_production_seed_comes_from_the_signature(tmp_path):
    key, public = tmp_path / "key", tmp_path / "pub"
    subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519", "-out", key], check=True, capture_output=True)
    subprocess.run(["openssl", "pkey", "-in", key, "-pubout", "-out", public], check=True, capture_output=True)
    ledger = gov.AuthorizationLedger(tmp_path / "p.db", approver_public_key=public.read_text(), mechanism_rule=gov.EXAM_RULE)

    def signed(action, scope):
        auth = gov.issue_authorization(issued_by="approver", action=action, ledger_id=ledger.ledger_id, **scope)
        message = tmp_path / "message"; message.write_text(auth["authorization_hash"])
        out = subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", key, "-rawin", "-in", message], check=True, capture_output=True).stdout
        return ledger.register({**auth, "signature": out.hex()})

    ledger.initialize("MECHANISM", PARENT, signed(gov.GENESIS, gov.genesis_scope("MECHANISM", PARENT, **WHERE())), **WHERE())
    approval = signed(gov.EXAM, scope_of(BETTER))
    exam = ledger.open_exam(BETTER, approval, **scope_of(BETTER))
    assert exam["seed"] == hashlib.sha256((approval["authorization_hash"] + approval["signature"]).encode()).hexdigest()
    assert verify(ledger.export())["ok"]
