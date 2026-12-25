"""Preregistration and approval of campaigns: every attack must end with nothing executed."""
import hashlib, importlib, json, os, random, subprocess, sys
from pathlib import Path
import pytest
from improver.governance import authorization as gov
from improver.meta_improver import campaigns as C, lineages as M, yields as Y, worlds as W, policy as P

DIR = C.ROOT / "evidence/rsix/stage20/stage20.33-meta-learning"
sys.path.insert(0, str(DIR))
manager = importlib.import_module("manager")
COMMIT = "c" * 40
KEY = ["a" * 64]       # hash of the approver's public key in this test


def protocol(name="explore-t", kind="exploratory", **change):
    ids = ["full", "forget", "random"]
    p = {"schema": C.SCHEMA, "name": name, "kind": kind, "version": 1, "amends": None, "amendment_reason": None, "written": "2026-12-25",
         "strategies": [{"id": n, "definition": C.strategy_definition(n)} for n in ids], "lineages_per_strategy": 2, "searches_per_lineage": 2400, "runs_per_search": 324, "test_variants_per_family": 5,
         "learning_families": list(Y.FAMILIES), "held_out_families": list(W.HELD_OUT), "harder_tasks": "more items", "transfers": [], "player": "CompiledPlayer", "code_sha256": C.code_hashes(), "approver_key_sha256": None if kind == "rehearsal" else KEY[0],
         **{k: f"text {k}" for k in C.TEXT}, **{k: ["one"] for k in C.LISTS}}
    return {**p, **change}


@pytest.fixture
def key(tmp_path):
    private, public = tmp_path / "k.key", tmp_path / "k.pub"
    subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519", "-out", private], check=True, capture_output=True)
    subprocess.run(["openssl", "pkey", "-in", private, "-pubout", "-out", public], check=True, capture_output=True)
    KEY[0] = hashlib.sha256(public.read_bytes()).hexdigest()
    return private, public.read_text()


class Outside(gov.SignedApprover):
    """Stands for the person with the key: signs what `change` makes of the request."""
    def __init__(self, ledger, folder, private, change=lambda scope: scope, ttl=3600, action=gov.EXECUTE):
        super().__init__(ledger, folder); self.private, self.change, self.ttl, self.action = private, change, ttl, action

    def approve(self, action, scope, detail=None):
        try:
            return super().approve(action, scope, detail)
        except gov.ApprovalDenied as exc:
            path = self.folder / f"{str(exc).split(':')[1]}.request.json"; request = json.loads(path.read_text())
            auth = gov.issue_authorization(issued_by="owner", action=self.action, ttl_seconds=abs(self.ttl), now=None if self.ttl > 0 else 1000, **self.change(request["scope"]))
            message = path.with_suffix(".msg"); message.write_text(auth["authorization_hash"])
            signature = subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", self.private, "-rawin", "-in", message], check=True, capture_output=True).stdout.hex()
            path.with_name(path.name.replace(".request.", ".approval.")).write_text(json.dumps({**auth, "signature": signature}))
            return super().approve(action, scope, detail)


def outside(tmp_path, key, **kw):
    path = tmp_path / "l.sqlite3"; old = path.exists()
    ledger = gov.AuthorizationLedger(path, approver_public_key=key[1], **({"expected_head": outside.head} if old else {}))
    outside.head = C.head(ledger)
    return Outside(ledger, tmp_path / "approvals", key[0], **kw)


def started(ledger):
    return [e for e in ledger.export()["events"] if json.loads(e["body_json"])["event"] == "START"]


@pytest.mark.parametrize("field", sorted(C.FIELDS))
def test_every_field_is_needed(field):
    p = protocol(); del p[field]
    with pytest.raises(C.CampaignError, match="missing:"): C.validate(p)


@pytest.mark.parametrize("field", ["primary_outcome", "hypothesis", "baseline", "stopping_rule", "primary_test", "multiple_comparisons", "decision_rule"])
@pytest.mark.parametrize("value", ["", "  ", "TODO", "tbd", None, 5])
def test_placeholders_are_not_accepted(field, value):
    with pytest.raises(C.CampaignError): C.validate(protocol(**{field: value}))


def other(strategies, i, **change):
    s = json.loads(json.dumps(strategies)); s[i]["definition"].update(change); return s


@pytest.mark.parametrize("change, reason", [
    (lambda p: p["strategies"].append(p["strategies"][0]), "duplicate_strategy"), (lambda p: p.update(strategies=other(p["strategies"], 0, width=3.0)), "strategy_differs"),
    (lambda p: p["strategies"].append({"id": "magic", "definition": {}}), "unknown_strategy"), (lambda p: p.update(strategies=p["strategies"][:2]), "random_control_missing"),
    (lambda p: p.update(lineages_per_strategy=1), "out_of_range"), (lambda p: p.update(lineages_per_strategy=True), "out_of_range"), (lambda p: p.update(searches_per_lineage=10 ** 9), "out_of_range"),
    (lambda p: p.update(searches_per_lineage=1000), "budget_too_small"), (lambda p: p.update(runs_per_search=648), "compute_per_search"), (lambda p: p.update(held_out_families=["PACK", "CREW", "RUSH"]), "held_out"),
    (lambda p: p.update(held_out_families=[]), "held_out"), (lambda p: p["code_sha256"].update({"improver/meta_improver/worlds.py": "0" * 64}), "code_differs"), (lambda p: p.update(code_sha256={}), "code_differs"),
    (lambda p: p.update(approver=p["proposer"].upper() + " "), "proposer_cannot_approve"), (lambda p: p.update(transfers=["a to b"]), "transfers"), (lambda p: p.update(player="Player"), "bad_player"),
    (lambda p: p.update(kind="confirmatory"), "name_and_kind"), (lambda p: p.update(name="confirm-t"), "name_and_kind"), (lambda p: p.update(name="../x"), "bad_name"), (lambda p: p.update(permission="run"), "unknown:"),
    (lambda p: p.update(version=2), "bad_version"), (lambda p: p.update(version=2, amends="x", amendment_reason="y"), "amendment_needs")])
def test_inconsistent_protocols_are_refused(change, reason):
    p = protocol(); change(p)
    with pytest.raises(C.CampaignError, match=reason): C.validate(p)


def test_random_damage_never_gets_through_or_crashes():
    r = random.Random(1); good = protocol(); C.validate(good); junk = [None, True, -1, 0, 1e308, float("nan"), "", "x", [], {}, [[]], {"a": 1}, "\ud800"]
    for _ in range(3000):
        p = json.loads(json.dumps(good)); spot = r.choice(list(p)); target = p
        while isinstance(target[spot], (dict, list)) and target[spot] and r.random() < .6:
            target = target[spot]; spot = r.choice(list(target) if isinstance(target, dict) else range(len(target)))
        old = target[spot]; target[spot] = r.choice(junk)
        if target[spot] == old and type(target[spot]) is type(old): continue
        try:
            C.validate(p)
        except C.CampaignError:
            continue
        assert isinstance(old, str) and isinstance(target[spot], str) and C.validate(p) != C.validate(good), (spot, old)     # other words: another digest


def test_a_frozen_protocol_cannot_be_changed(tmp_path):
    p = protocol(); digest = C.freeze(tmp_path, p); assert C.freeze(tmp_path, p) == digest
    with pytest.raises(C.CampaignError, match="without_a_new_version"): C.freeze(tmp_path, protocol(hypothesis="something nicer"))
    with pytest.raises(C.CampaignError, match="another_protocol"): C.freeze(tmp_path, protocol(version=2, amends="0" * 64, amendment_reason="why"))
    second = C.freeze(tmp_path, protocol(version=2, amends=digest, amendment_reason="why", hypothesis="other")); assert second != digest
    assert (tmp_path / "explore-t.v1.json").exists() and [e["protocol_sha256"] for e in C.registry(tmp_path)] == [digest, second]


@pytest.mark.parametrize("attack", ["protocol", "registry", "registry_cut", "protocol_gone", "both"])
def test_edited_files_stop_the_run(tmp_path, key, attack):
    folder = tmp_path / "c"; folder.mkdir(); C.freeze(folder, protocol()); C.freeze(folder, protocol("explore-u")); who = outside(tmp_path, key)
    file, reg = folder / "explore-t.v1.json", folder / "registry.jsonl"; p = json.loads(file.read_text())
    if attack == "protocol": file.write_text(json.dumps({**p, "decision_rule": "always yes"}))
    if attack == "registry": reg.write_text(reg.read_text().replace('"version":1', '"version":2', 1))
    if attack == "registry_cut": reg.write_text(reg.read_text().split("\n", 1)[1])
    if attack == "protocol_gone": file.unlink()
    if attack == "both":            # the attacker also repairs every hash: then the outside approval names another digest
        approved = C.begin(folder, "explore-t", who, COMMIT)[1]; q = {**p, "decision_rule": "always yes"}; file.write_text(json.dumps(q)); before, lines = "0" * 64, []
        for e in map(json.loads, reg.read_text().splitlines()):
            body = {k: v for k, v in e.items() if k != "sha256"}; body["before"] = before
            if body["name"] == "explore-t": body["protocol_sha256"] = M.digest(q)
            before = M.digest(body); lines.append(M.canon({**body, "sha256": before}) + "\n")
        reg.write_text("".join(lines)); who = gov.SignedApprover(who.ledger, tmp_path / "approvals"); assert C.frozen(folder, "explore-t")[1] != approved
    count = len(started(who.ledger))
    with pytest.raises((C.CampaignError, gov.AuthorizationError)): C.begin(folder, "explore-t", who, COMMIT)
    assert len(started(who.ledger)) == count


def test_changed_code_stops_the_run(tmp_path, key, monkeypatch):
    C.freeze(tmp_path, protocol()); who = outside(tmp_path, key); real = C.code_hashes()
    monkeypatch.setattr(C, "code_hashes", lambda *a: {**real, "improver/meta_improver/worlds.py": "1" * 64})
    with pytest.raises(C.CampaignError, match="code_differs"): C.begin(tmp_path, "explore-t", who, COMMIT)
    assert not started(who.ledger)


@pytest.mark.parametrize("kw", [
    {"ttl": -60}, {"action": gov.ADOPT}, {"change": lambda s: {**s, "candidate_code_sha256": "0" * 64}}, {"change": lambda s: {**s, "candidate_id": "campaign:explore-u:v1"}}, {"change": lambda s: {**s, "commit": "d" * 40}},
    {"change": lambda s: {**s, "policy_sha256": "0" * 64}}, {"change": lambda s: {**s, "task_spec_sha256": "0" * 64}}, {"change": lambda s: {**s, "generation": 2}}, {"change": lambda s: {**s, "ledger_id": "other"}}])
def test_wrong_approvals_start_nothing(tmp_path, key, kw):
    C.freeze(tmp_path, protocol()); who = outside(tmp_path, key, **kw)
    with pytest.raises(gov.AuthorizationError): C.begin(tmp_path, "explore-t", who, COMMIT)
    assert not started(who.ledger)


def test_an_approval_signed_with_another_key_starts_nothing(tmp_path, key):
    C.freeze(tmp_path, protocol()); wrong = tmp_path / "w.key"; subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519", "-out", wrong], check=True, capture_output=True)
    who = outside(tmp_path, key); who.private = wrong
    with pytest.raises(gov.AuthorizationError, match="not_signed"): C.begin(tmp_path, "explore-t", who, COMMIT)
    assert not started(who.ledger)


def test_freezing_and_asking_are_not_permission_and_nobody_approves_themselves(tmp_path, key, monkeypatch):
    C.freeze(tmp_path, protocol()); ledger = outside(tmp_path, key).ledger
    with pytest.raises(gov.ApprovalDenied): C.begin(tmp_path, "explore-t", gov.SignedApprover(ledger, tmp_path / "a"), COMMIT)
    with pytest.raises(gov.AuthorizationError): gov.LocalDevApprover(ledger)
    with pytest.raises(C.CampaignError, match="outside_approval"): C.begin(tmp_path, "explore-t", gov.LocalDevApprover(gov.AuthorizationLedger(tmp_path / "dev.sqlite3")), COMMIT)
    assert not started(ledger)


def test_the_command_line_runs_nothing_without_approval(tmp_path, key, monkeypatch, capsys):
    monkeypatch.setattr(manager, "real_commit", lambda: COMMIT)        # its own check is tested below, so that this test also works on uncommitted files
    called = []; monkeypatch.setattr(manager.M, "lineage", lambda job: called.append(job)); monkeypatch.setattr(manager, "ProcessPoolExecutor", lambda *a: called.append(a))
    (tmp_path / "d.json").write_text(json.dumps(protocol())); go = lambda *a: manager.main(["--folder", str(tmp_path / "c"), *map(str, a)])
    assert go("run", "explore-t") == 2 and go("freeze", tmp_path / "d.json") == 0
    monkeypatch.delenv("RSIX_APPROVER_PUBLIC_KEY_FILE", raising=False); assert go("run", "explore-t") == 2
    monkeypatch.setenv("RSIX_APPROVER_PUBLIC_KEY_FILE", str(tmp_path / "k.pub"))
    assert go("run", "explore-t", "--approver", "local-dev") == 2 and go("run", "explore-t") == 3
    assert go("verify", "explore-t") == 2 and go("run", "explore-t") == 2        # reopened without the ledger head
    assert not called and not (tmp_path / "c/explore-t").exists()


@pytest.mark.parametrize("args", [["validate", "x"], ["freeze", "x"], ["run", "../../etc"], ["status", "\x00"], ["report", "nope"], ["export", "nope", "--to", "/nonexistent/x"], ["create", "/nonexistent/d", "--name", "a", "--lineages", "1", "--searches", "1", "--variants", "1"]])
@pytest.mark.parametrize("content", ["", "{", "[]", "null", '{"schema": 1}', "\x00\xff", '{"a":' * 500])
def test_bad_input_gives_a_refusal_not_a_crash(tmp_path, args, content):
    (tmp_path / "x").write_text(content, encoding="latin-1"); args = [str(tmp_path / "x") if a == "x" else a for a in args]
    assert manager.main(["--folder", str(tmp_path / "c"), *args]) in (0, 2) and not (tmp_path / "c/governance").exists()


def test_one_approval_runs_once_and_a_crash_needs_a_new_one(tmp_path, key):
    C.freeze(tmp_path, protocol()); who = outside(tmp_path, key); p, digest, permit = C.begin(tmp_path, "explore-t", who, COMMIT)
    assert C.state(tmp_path, "explore-t", who.ledger)["state"] == "running"
    with pytest.raises(C.CampaignError, match="already_running"): C.begin(tmp_path, "explore-t", who, COMMIT)
    program = f"""import os, sys; sys.path[:0] = [{str(C.ROOT)!r}, {str(Path(__file__).parent)!r}]
import test_campaigns as T; T.KEY[0] = {KEY[0]!r}; from pathlib import Path; t = Path({str(tmp_path)!r}); T.C.freeze(t / 'c2', T.protocol('explore-v'))
w = T.Outside(T.gov.AuthorizationLedger(t / 'l.sqlite3', approver_public_key={key[1]!r}, expected_head={C.head(who.ledger)!r}), t / 'approvals', {str(key[0])!r})
T.C.begin(t / 'c2', 'explore-v', w, T.COMMIT); os._exit(9)"""
    (tmp_path / "c2").mkdir(); assert subprocess.run([sys.executable, "-B", "-c", program]).returncode == 9
    only_old = gov.SignedApprover(who.ledger, tmp_path / "approvals")
    with pytest.raises(gov.ApprovalDenied): C.begin(tmp_path / "c2", "explore-v", only_old, COMMIT)         # the used approval does not count again
    assert C.state(tmp_path / "c2", "explore-v", who.ledger)["state"] == "interrupted"
    _, d, again = C.begin(tmp_path / "c2", "explore-v", who, COMMIT); assert again["execution_id"].endswith("-2") and list(C.executions(who.ledger, d).values()) == ["UNKNOWN", "STARTED"]


def test_a_failed_campaign_stays_failed_and_a_completed_one_is_not_repeated(tmp_path, key):
    for name, failures, reason in (("explore-t", 1, "stays_failed"), ("explore-u", 0, "already_completed")):
        C.freeze(tmp_path, protocol(name)); who = outside(tmp_path, key) if name == "explore-t" else who
        permit = C.begin(tmp_path, name, who, COMMIT)[2]; C.finish(who.ledger, permit, {}, failures)
        with pytest.raises(C.CampaignError, match=reason): C.begin(tmp_path, name, who, COMMIT)
        with pytest.raises(gov.AuthorizationError): C.finish(who.ledger, permit, {"better": 1})
    assert C.state(tmp_path, "explore-u", who.ledger)["state"] == "results_do_not_match_receipt"      # a finished process is not a finished campaign


def test_missing_and_edited_results_are_found(tmp_path, monkeypatch):
    monkeypatch.setattr(Y, "quality", lambda p, family, name, split: .5 + random.Random(f"{p['id']}{family}{name}").random() / 9)
    p = protocol("explore-r", "rehearsal"); digest = C.freeze(tmp_path, p); who = gov.LocalDevApprover(gov.AuthorizationLedger(tmp_path / "dev.sqlite3")); permit = C.begin(tmp_path, "explore-r", who, COMMIT)[2]
    plan = C.plan(p, digest); M.open_campaign(tmp_path / "explore-r", plan); test = tmp_path / "explore-r/test.json"
    for row in plan["lineages"][:-1]: M.lineage((str(tmp_path / "explore-r"), plan, row))
    with pytest.raises(C.CampaignError, match="lineage_incomplete"): C.result_of(tmp_path, p, digest)
    M.lineage((str(tmp_path / "explore-r"), plan, plan["lineages"][-1]))
    with pytest.raises(C.CampaignError, match="test_missing"): C.result_of(tmp_path, p, digest)
    rows = [{"family": f, "shift": s, "variant": i, "x": .5} for f, s in [*[(f, False) for f in (*Y.FAMILIES, *W.HELD_OUT)], *[(f, True) for f in Y.FAMILIES]] for i in range(5)]
    test.write_text(json.dumps({"rows": rows[:-1]}))
    with pytest.raises(C.CampaignError, match="test_incomplete"): C.result_of(tmp_path, p, digest)
    test.write_text(json.dumps({"rows": rows})); C.finish(who.ledger, permit, C.result_of(tmp_path, p, digest)[0]); assert C.state(tmp_path, "explore-r", who.ledger)["state"] == "verified"
    test.write_text(json.dumps({"rows": [{**rows[0], "x": .9}, *rows[1:]]})); assert C.state(tmp_path, "explore-r", who.ledger)["state"] == "results_do_not_match_receipt"


def test_learning_never_touches_held_out_or_harder_tasks(tmp_path, monkeypatch):
    seen = set(); monkeypatch.setattr(Y, "quality", lambda p, family, name, split: seen.add((family, name, split)) or .5 + random.Random(f"{p['id']}{family}{name}").random() / 9)
    plan = C.plan(protocol("explore-l"), "0" * 64); M.open_campaign(tmp_path, plan)
    for row in plan["lineages"]: M.lineage((str(tmp_path), plan, row))
    assert {f for f, _, _ in seen} == set(Y.FAMILIES) and not any("/test/" in n for _, n, _ in seen) and all(n.startswith("explore-l/") for _, n, _ in seen)


def test_all_nine_strategies_differ_and_none_has_more_compute():
    s = [{"id": n, "definition": C.strategy_definition(n)} for n in M.STYLES]; assert len(s) == 9
    C.validate(protocol(strategies=s, searches_per_lineage=8640))


# ---- the approval holds for one state of the ledger

def test_an_approval_is_stale_when_the_ledger_has_moved(tmp_path, key):
    C.freeze(tmp_path, protocol()); C.freeze(tmp_path, protocol("explore-u")); who = outside(tmp_path, key);
    old = C.wanted(tmp_path, "explore-t", who, COMMIT)
    approved = who.approve(gov.EXECUTE, old[3], old[4])                         # registered, the head moves
    only_old = gov.SignedApprover(who.ledger, tmp_path / "approvals")
    with pytest.raises(gov.ApprovalDenied): C.begin(tmp_path, "explore-t", only_old, COMMIT)          # a new head needs a new approval
    C.begin(tmp_path, "explore-u", who, COMMIT); count = len(started(who.ledger))
    with pytest.raises(gov.AuthorizationError, match="ledger_moved"): who.ledger.begin_execution(approved, execution_id="x", bound_head=old[2], **old[3])
    assert len(started(who.ledger)) == count == 1


def test_a_change_between_approval_and_start_is_noticed(tmp_path, key):
    C.freeze(tmp_path, protocol()); who = outside(tmp_path, key); real = who.approve
    def slow(action, scope, detail=None):
        auth = real(action, scope, detail)
        with who.ledger._tx("other") as conn: who.ledger._event(conn, "RECEIPT", receipt="0" * 64)      # another process writes in between
        return auth
    who.approve = slow
    with pytest.raises(gov.AuthorizationError, match="ledger_moved"): C.begin(tmp_path, "explore-t", who, COMMIT)
    assert not started(who.ledger)


def test_a_missing_or_wrong_ledger_head_is_refused(tmp_path, key, monkeypatch):
    outside(tmp_path, key); path = tmp_path / "l.sqlite3"; monkeypatch.delenv("RSIX_CAMPAIGN_HEAD", raising=False)
    with pytest.raises(C.CampaignError, match="HEAD_is_needed"): manager.open_ledger(path, key[1])
    monkeypatch.setenv("RSIX_CAMPAIGN_HEAD", "0" * 64)
    with pytest.raises(gov.AuthorizationError): manager.open_ledger(path, key[1])


def test_a_ledger_put_back_to_an_older_state_is_refused(tmp_path, key, monkeypatch):
    C.freeze(tmp_path, protocol()); who = outside(tmp_path, key); path = tmp_path / "l.sqlite3"; old = {p.name: p.read_bytes() for p in tmp_path.glob("l.sqlite3*")}
    C.begin(tmp_path, "explore-t", who, COMMIT); monkeypatch.setenv("RSIX_CAMPAIGN_HEAD", C.head(who.ledger)); del who
    for p in tmp_path.glob("l.sqlite3*"): p.unlink()
    for name, data in old.items(): (tmp_path / name).write_bytes(data)
    with pytest.raises(gov.AuthorizationError): manager.open_ledger(path, key[1])


def test_a_test_key_is_not_the_named_approver(tmp_path, key):
    C.freeze(tmp_path, protocol(approver_key_sha256="b" * 64)); who = outside(tmp_path, key)     # a valid signature, but of somebody else
    with pytest.raises(C.CampaignError, match="not_the_approver_named"): C.begin(tmp_path, "explore-t", who, COMMIT)
    assert not started(who.ledger)
    with pytest.raises(C.CampaignError, match="approver_key"): C.validate(protocol(approver_key_sha256=None))
    with pytest.raises(C.CampaignError, match="approver_key"): C.validate(protocol("explore-r", "rehearsal", approver_key_sha256="b" * 64))


def test_two_processes_cannot_use_one_approval(tmp_path, key):
    C.freeze(tmp_path, protocol()); who = outside(tmp_path, key); p, d, head, scope, detail = C.wanted(tmp_path, "explore-t", who, COMMIT); auth = who.approve(gov.EXECUTE, scope, detail)
    program = f"""import json, sys, time; sys.path.insert(0, {str(C.ROOT)!r})
from improver.governance import authorization as gov
l = gov.AuthorizationLedger({str(tmp_path / 'l.sqlite3')!r}, approver_public_key={key[1]!r}, expected_head={C.head(who.ledger)!r}); a = json.loads(sys.argv[1]); s = json.loads(sys.argv[2])
while time.time() < float(sys.argv[3]): pass
try: l.begin_execution(a, execution_id=sys.argv[4], bound_head={head!r}, **s); print("started")
except Exception as e: print("refused")"""
    import time; at = str(time.time() + 1.5)
    ps = [subprocess.Popen([sys.executable, "-B", "-c", program, json.dumps(auth), json.dumps(scope), at, f"x{i}"], stdout=subprocess.PIPE, text=True) for i in range(5)]
    assert sorted(p.communicate()[0].strip() for p in ps) == ["refused"] * 4 + ["started"] and len(started(who.ledger)) == 1


@pytest.mark.parametrize("change", [lambda r: r["candidate"].update(code_sha256="0" * 64), lambda r: r.update(result={"better": 1}), lambda r: r["execution"]["authorization"].update(execution_id="other"), lambda r: r.pop("task")])
def test_a_false_receipt_does_not_finish_a_campaign(tmp_path, key, change):
    C.freeze(tmp_path, protocol()); who = outside(tmp_path, key); permit = C.begin(tmp_path, "explore-t", who, COMMIT)[2]; real = who.ledger.finish_execution
    who.ledger.finish_execution = lambda eid, receipt: (change(receipt), real(eid, receipt))[1]
    with pytest.raises(gov.AuthorizationError): C.finish(who.ledger, permit, {})
    assert C.state(tmp_path, "explore-t", who.ledger)["state"] == "running"


# ---- the statistics of the reports

def test_intervals():
    import stats
    for df, level, want in ((1, .95, 12.7062), (2, .95, 4.3027), (4, .95, 2.7764), (9, .95, 2.2622), (30, .99, 2.7500), (899, .95, 1.9626), (4, 1 - .05 / 8, 5.2611)):
        assert abs(stats.tpoint(df, level) - want) < 2e-3, (df, level, stats.tpoint(df, level))
    i = stats.interval([1, 2, 3, 4, 5]); assert (i["n"], i["mean"], i["low"], i["high"]) == (5, 3, round(3 - 1.963243, 6), round(3 + 1.963243, 6))
    assert stats.interval([2.0])["low"] is None and stats.interval([2.0, 2.0])["low"] is None and "no interval" in stats.show(stats.interval([2.0]))
    for bad in ([], [1, float("nan")], [float("inf"), 1]):
        with pytest.raises(ValueError): stats.interval(bad)
    for bad in (0, -1, 1.5, None, True):
        if bad is not True:
            with pytest.raises(ValueError): stats.interval_many([1, 2], bad)
    assert stats.interval_many([1, 2, 3], 8)["low"] < stats.interval([1, 2, 3])["low"] == stats.interval_many([1, 2, 3], 1)["low"]


def test_ninety_five_percent_intervals_hold_in_ninety_five_percent():
    import stats
    r = random.Random(5); hits = sum((lambda i: i["low"] <= 0 <= i["high"])(stats.interval([r.gauss(0, 1) for _ in range(5)])) for _ in range(4000)); assert .94 < hits / 4000 < .96


# ---- the decision rule of the nine-strategy campaign

def rows_of(gain_full, gain_random, seed=1, n=20, variants=60):
    r = random.Random(seed); a, b = [r.gauss(gain_full, .002) for _ in range(n)], [r.gauss(gain_random, .002) for _ in range(n)]; out = []
    for f, s in [*[(f, False) for f in ("PACK", "JOBS", "LINK", "DUAL", "CREW", "RUSH")], *[(f, True) for f in ("PACK", "JOBS", "LINK")]]:
        for i in range(variants):
            base = r.gauss(.9, .03); out.append({"family": f, "shift": s, "variant": i, "original": base, "original x2 compute": base + .02, **{f"full:{k}": base + x + r.gauss(0, .01) for k, x in enumerate(a)}, **{f"random:{k}": base + x + r.gauss(0, .01) for k, x in enumerate(b)}})
    return out


@pytest.mark.parametrize("full, blind, verdict", [(.02, .005, "LEARNING BEATS BLIND SEARCH, WORTHWHILE"), (.0135, .01, "LEARNING BEATS BLIND SEARCH, SIZE NOT SHOWN"), (.01, .01, "BETTER THAN THE ORIGINAL, NOT SHOWN BETTER THAN BLIND"), (0, -.02, "NOT SHOWN"), (-.01, 0, "NOT SHOWN")])
def test_the_decision(full, blind, verdict):
    import decide
    assert decide.decide(rows_of(full, blind), ["full", "random"])["verdict"].startswith(verdict)


def test_welch_difference():
    import stats
    d = stats.difference([27.5, 21.0, 19.0, 23.6, 17.0, 17.9], [27.1, 22.0, 20.8, 23.4, 23.4, 23.5]); assert abs(d["mean"] + 2.366667) < 1e-5 and d["low"] < 0 < d["high"]
    with pytest.raises(ValueError): stats.difference([1.0], [1.0, 2.0])
    a = [random.Random(i).gauss(0, 1) for i in range(8)]; assert stats.difference(a, a)["mean"] == 0


def test_the_prepared_protocol_waits_for_the_owner_and_nothing_else(tmp_path):
    folder = C.ROOT / "evidence/rsix/stage20/stage20.33-meta-learning"; p = json.loads((folder / "confirm-nine.draft.json").read_text())
    with pytest.raises(C.CampaignError, match="approver_key_must_be_named"): C.validate(p)
    C.validate({**p, "approver_key_sha256": "a" * 64}); assert len(p["strategies"]) == 9
    with pytest.raises(C.CampaignError, match="random_control_missing"): C.validate({**json.loads((folder / "example-refused.draft.json").read_text()), "approver_key_sha256": "a" * 64})


@pytest.mark.parametrize("change", ["edited", "new", "staged", None])
def test_a_program_that_differs_from_its_commit_is_refused(tmp_path, monkeypatch, change):
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], cwd=tmp_path, check=True, capture_output=True, text=True).stdout
    (tmp_path / "pack").mkdir(); (tmp_path / "pack/a.py").write_text("x = 1\n"); git("init"); git("add", "."); git("commit", "-m", "one")
    monkeypatch.setattr(C, "ROOT", tmp_path); monkeypatch.setattr(manager, "_git_commit", lambda: COMMIT); (tmp_path / "result.json").write_text("{}")      # results may appear
    if change: (tmp_path / ("pack/b.py" if change == "new" else "pack/a.py")).write_text("x = 2\n")
    if change == "staged": git("add", ".")
    if change is None: assert manager.real_commit() == COMMIT; return
    with pytest.raises(C.CampaignError, match="program_differs_from_the_commit"): manager.real_commit()
