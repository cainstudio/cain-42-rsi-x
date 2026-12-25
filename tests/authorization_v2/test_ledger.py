"""Single use, races, tampering, rollback."""
import json, shutil, sqlite3, subprocess, sys
import pytest
from .conftest import ENV, ROOT, newkey, ok, sh


def test_replay(w, attack):
    request = w.request(); token = w.sign(request); ok(w.run(token)); attack("authorization", "replayed authorization", "refused", w.refused(token, "binding_mismatch:expected_ledger_head")); attack("authorization", "new authorization for a campaign that already ran", "refused", w.refused(w.sign(w.again("probe-1")), "campaign_already_ran"))
    from .test_tokens import resign
    r2 = w.request(name="probe-2"); attack("authorization", "reused nonce in a new authorization", "refused", w.refused(resign(w, {**w.sign(r2), "nonce": token["nonce"]}), "ledger_refused")); attack("authorization", "reused authorization number", "refused", w.refused(resign(w, {**w.sign(r2), "authorization_id": token["authorization_id"]}), "ledger_refused")); ok(w.run(w.sign(r2)))


@pytest.mark.parametrize("n", [2, 12])
def test_simultaneous_starts(w, attack, n):
    file = w.path(w.token()); command = w.command(*w.head(), "run", file); ps = [subprocess.Popen(command, cwd=w.repo, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(n)]
    codes = [(p.communicate(timeout=250), p.returncode)[1] for p in ps]; assert sorted(codes) == [0] + [3] * (n - 1) and [s for _, s in w.rows()] == ["COMPLETED"] and len(list(w.ledger.glob("runs/*"))) == 1; assert w.verify()[0] == 0; attack("authorization", f"{n} processes use one token at the same time", "one runs, the others are refused", f"{codes.count(0)} ran, {codes.count(3)} refused")


def test_race_inside_the_transaction(w, attack):
    """Forty threads and processes at the consumption step itself, without the slower checks before it."""
    token = w.token(); f = w.path(token); code = f"""
import sys, json; sys.path.insert(0, '.')
from improver.governance import campaign_gate as G
t = json.load(open({str(f)!r})); won = 0
from concurrent.futures import ThreadPoolExecutor
def go(i):
    try: G.Ledger({str(w.ledger)!r}).start(t, f'exec-{{sys.argv[1]}}-{{i}}'); return 1
    except G.NoPermit: return 0
print(sum(ThreadPoolExecutor(8).map(go, range(8))))"""
    ps = [subprocess.Popen([sys.executable, "-B", "-c", code, str(i)], cwd=w.repo, env=ENV, stdout=subprocess.PIPE, text=True) for i in range(5)]; won = sum(int(p.communicate(timeout=200)[0]) for p in ps); assert won == 1 == len(w.rows()); attack("authorization", "40 simultaneous consumptions of one nonce", "exactly one", won)


def strip(c):
    kept = c.execute("SELECT name, sql FROM sqlite_master WHERE type='trigger'").fetchall()
    for name, _ in kept: c.execute(f"DROP TRIGGER {name}")
    return [s for _, s in kept]


CHANGES = {"token unused again": "UPDATE tokens SET status='ISSUED'", "start deleted": "DELETE FROM executions", "event deleted": "DELETE FROM events WHERE seq=3", "start open again": "UPDATE executions SET state='STARTED', receipt_json=NULL", "ledger renamed": "UPDATE meta SET value='x'", "receipt changed": "UPDATE executions SET receipt_json=replace(receipt_json, 'COMPLETED', 'FAILED')",
           "event changed": "UPDATE events SET body_json=replace(body_json, 'probe-1', 'probe-2')", "failure made a success": "UPDATE executions SET state='FAILED'", "token replaced": "UPDATE tokens SET token_json=replace(token_json, 'probe-1', 'probe-2')"}


def test_changed_database(w, attack):
    ok(w.run(w.token())); good = w.tmp / "good"; shutil.copy(w.db, good); head = w.head()
    for name, sql in CHANGES.items():
        c = sqlite3.connect(w.db)
        with pytest.raises(sqlite3.Error): c.execute(sql)                                        # the triggers
        c.rollback(); kept = strip(c); c.execute("PRAGMA ignore_check_constraints=ON"); c.execute(sql); c.commit(); a = w.cli(*head, "status"); assert a.returncode == 3 and "ledger_structure_changed" in a.stderr
        for s in kept: c.execute(s)                                                             # and after someone removed them and put them back
        c.commit(); c.close(); b = w.cli(*head, "status"); assert b.returncode == 3 and "refused:" in b.stderr, name; attack("persistence", f"database tampering: {name}", "refused", b.stderr); shutil.copy(good, w.db)
    raw = good.read_bytes(); 
    for name, data in {"cut in half": raw[:len(raw) // 2], "overwritten": b"x" * 9000, "empty file": b"", **{f"page {i} zeroed": raw[:4096 * i] + bytes(4096) + raw[4096 * (i + 1):] for i in range(len(raw) // 4096)}}.items(): w.db.write_bytes(data); r = w.cli(*head, "status"); assert r.returncode == 3, r.stdout; attack("persistence", f"ledger truncation or corruption: {name}", "refused", r.stderr)
    w.db.unlink(); r = w.cli(*head, "status"); assert "ledger_missing" in r.stderr; attack("persistence", "ledger deleted", "refused", r.stderr); r = w.cli("status"); assert r.returncode == 3 and "ledger_missing" in r.stderr; attack("persistence", "ledger deleted, no head given, run folders still there", "refused", r.stderr)


def test_rollback(w, attack):
    token = w.token(kind="exploratory", name="dev-1"); shutil.copy(w.db, w.tmp / "old"); ok(w.run(token, env=w.wit)); new = w.head(); code, out = w.verify(); assert code == 0, out; shutil.copy(w.tmp / "old", w.db)
    r = w.cli(*new, "status"); assert "ledger_is_not_in_the_expected_state" in r.stderr; attack("persistence", "ledger rollback, head kept elsewhere", "refused", r.stderr); attack("persistence", "ledger rollback with the matching old head: only the witness knows better", "refused by the witness", w.refused(token, "witness_refused:history_does_not_continue", env=w.wit))


def test_rollback_without_witness_is_a_known_limit(w, attack):
    """A rehearsal needs no witness. Whoever can replace the ledger file and knows its old head can repeat it. Small limits, and the kept head, are all there is."""
    token = w.token(); shutil.copy(w.db, w.tmp / "old"); ok(w.run(token)); shutil.rmtree(w.ledger / "runs"); shutil.copy(w.tmp / "old", w.db); assert w.run(token).returncode == 0; attack("known limit", "ledger rollback of a rehearsal by someone who can replace the file and gives the old head", "succeeds; development and confirmatory runs need the witness", "succeeded")


def test_witness_missing_foreign_or_down(w, attack):
    token = w.token(kind="exploratory", name="dev-2"); own = w.tmp / "own"; own.mkdir(); newkey(own, "witness"); (own / "log.jsonl").touch(); say = lambda n, why, env=None: attack("evidence", f"witness: {n}", f"refused: {why}", w.refused(token, why, env=env)); c = "RSIX_CAMPAIGN_WITNESS_COMMAND"
    say("not configured", "witness_needed"); say("another key", "witness_signature_invalid", {c: f"{sys.executable} -B {ROOT / 'scripts/campaign_witness.py'} {own}"}); say("does not answer", "refused: ", {c: "true"}); say("does not exist", "witness_unavailable", {c: "/none"})
    from .test_tokens import resign
    from .conftest import put
    attack("evidence", "token that drops the required witness", "refused", w.refused(resign(w, put(["binding", "witness"], None)(token)), "binding_mismatch:witness", env=w.wit)); ok(w.run(token, env=w.wit))


def test_ledger_inside_the_repository(w):
    r = sh(sys.executable, "-B", "scripts/campaign_run.py", "--ledger", "inside", "status", cwd=w.repo); assert r.returncode == 3 and "ledger_inside" in r.stderr and not (w.repo / "inside").exists()
