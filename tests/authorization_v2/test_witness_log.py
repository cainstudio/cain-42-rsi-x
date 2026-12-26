"""The witness's log as evidence: honest logs of the real witness must pass, every change to one must not. Logs with repeated and skipped ledger numbers
are normal: the witness is asked before and after each run and signs all new events at once."""
import copy, json, subprocess, sys
import pytest
from .conftest import ROOT, newkey, ok, sh, verifier


def go(w, name, **kind):
    """One campaign with its evidence as it was right after its end."""
    kind = kind or {"kind": "exploratory"}; ok(w.run(w.token(name=name, **kind), env=w.wit if kind["kind"] != "rehearsal" else None))
    place = next(d for d in w.ledger.glob("runs/*") if f"exec-{name}-" in d.name); r = json.loads((place / "receipt.json").read_text())
    return {"receipt": r, "protocol": w.p, "files": place / "repo", "log": place / "output.txt", "export": w.export()}


def judge(w, run, log, **more):
    code, out = w.verify(**{**run, "witness_log": log, **more}); return out.get("why") or out["result"]


def resign(w, entries, key=None):
    """What someone who holds a witness key could write: numbers, chain and signatures made to fit again."""
    out, prev = [], "0" * 64
    for n, e in enumerate(entries, 1):
        body = {**{k: v for k, v in e.items() if k != "signature"}, "number": n, "prev": prev}; f = w.tmp / "m"; f.write_bytes(verifier.canon(body)); prev = verifier.sha(body)
        out.append({**body, "signature": subprocess.run(["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", key or w.dir / "witness/witness.key", "-in", f], check=True, capture_output=True).stdout.hex()})
    return out


def head(e): return verifier.sha({k: v for k, v in e.items() if k != "signature"})


def test_honest_logs_pass_and_changed_ones_do_not(w, attack):
    log0 = w.witness_log(); one = go(w, "dev-1"); early = w.witness_log(); two = go(w, "dev-2"); go(w, "reh-1", kind="rehearsal"); three = go(w, "dev-3"); log = w.witness_log(); mine = [e["seq"] for e in log if e["ledger_id"] == one["export"]["ledger_id"]]
    assert mine == [1, 2, 3, 3, 4, 5, 7, 8, 9]                                      # repeated and skipped numbers in an honest log
    for run in (one, two, three): assert judge(w, {**run, "export": three["export"]}, log) == "PASS"
    attack("evidence", "honest log with repeated and skipped ledger numbers", "PASS", "PASS for 3 campaigns")
    n = len(log0); mid = n + 1; changed = copy.deepcopy(log); changed[mid]["time"] -= 999; sig = copy.deepcopy(log); sig[mid]["signature"] = "0" * 128
    for name, bad, why in [("reversed", log[::-1], "witness_log_number:1"), ("two entries exchanged", [*log[:mid], log[mid + 1], log[mid], *log[mid + 2:]], f"witness_log_number:{mid + 1}"), ("last entry repeated", log + log[-1:], f"witness_log_number:{len(log) + 1}"),
                           ("entry removed", log[:mid] + log[mid + 1:], f"witness_log_number:{mid + 1}"), ("first entry removed", log[1:], "witness_log_number:1"), ("time changed", changed, f"witness_log_signature:{mid + 1}"), ("signature of an earlier entry changed", sig, f"witness_log_signature:{mid + 1}"), ("empty", [], "INDETERMINATE")]:
        said = judge(w, {**three}, bad); assert said == why, (name, said); attack("evidence", f"witness log: {name}", why, said)
    said = judge(w, one, log); assert said == "ledger_older_than_the_witness", said; said = judge(w, one, log[::-1]); assert said != "PASS"; attack("evidence", "old export with the log reversed to hide it (S13-F01)", "FAIL", said)
    # cut at the end: invisible in the files alone, visible with the head that the witness itself gives
    assert judge(w, one, early) == "PASS"; code, out = w.verify(**one, witness_log=early); assert any("--witness-head" in x for x in out["not_shown"])
    now = json.loads(sh(sys.executable, "-B", ROOT / "scripts/campaign_witness.py", w.dir / "witness", cwd=w.tmp, input=json.dumps({"ask": "latest", "ledger_id": one["export"]["ledger_id"]})).stdout)["log_head"]; assert now == head(log[-1])
    def with_head(run, l, h): f = lambda x: w.path(x); r = sh(sys.executable, "-I", "-B", ROOT / "verification/campaign_receipt_verifier.py", "receipt", f(run["receipt"]), "--trust", f(w.trust), "--repo", w.repo, "--protocol", f(run["protocol"]), "--export", f(run["export"]), "--files", run["files"], "--log", run["log"], "--witness-log", f("".join(json.dumps(e) + "\n" for e in l)), "--witness-head", h, cwd=w.tmp); return json.loads(r.stdout)
    said = with_head(one, early, now)["why"]; assert said == "witness_log_older_than_its_head"; attack("evidence", "old export and log cut at the same place (S13-F02), checked with the witness's own head", "FAIL", said)
    good = with_head(three, log, now); assert good["result"] == "PASS" and not any("--witness-head" in x for x in good["not_shown"]); assert with_head(three, log, head(early[-1]))["result"] == "PASS"      # asked earlier: the log went on since


def test_chain_order_and_keys_are_each_checked(w, attack):
    run = go(w, "dev-1"); log = w.witness_log(); n = len(log); key, pem = newkey(w.tmp, "other")
    check = lambda l, trust=w.trust, **kw: verifier.check_witness_log(l, trust, **kw)
    def bad(l, why, name, trust=w.trust):
        with pytest.raises(verifier.Bad, match=f"^{why}") as e: check(l, trust)
        attack("evidence", f"witness log: {name}", why, e.value)
    check(log); check(resign(w, log)); chain = copy.deepcopy(log); chain[-1]["prev"] = "1" * 64; body = {k: v for k, v in chain[-1].items() if k != "signature"}; f = w.tmp / "m"; f.write_bytes(verifier.canon(body)); chain[-1]["signature"] = subprocess.run(["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", w.dir / "witness/witness.key", "-in", f], check=True, capture_output=True).stdout.hex()
    bad(chain, "witness_log_chain", "signed entry that does not follow the one before"); bad(resign(w, [*log, log[-2]]), "witness_log_goes_back", "signed, ledger goes back"); bad(resign(w, [*log, {**log[-1], "head": "2" * 64}]), "witness_log_goes_back", "signed, two histories with the same number")
    bad(resign(w, log, key), "witness_log_signature", "signed by an unknown key"); t = copy.deepcopy(w.trust); t["witnesses"][0]["status"] = "revoked"; bad(log, "witness_log_signature", "signed by a revoked key", t)
    t = copy.deepcopy(w.trust); t["witnesses"][0]["status"] = "retired"; check(log, t); t["witnesses"].append({"identity": "new", "public_key_pem": pem, "status": "active"}); later = {**log[-1], "ledger_id": "3" * 32, "seq": 1}      # another ledger, after a change of keys
    check(log + resign_last(w, log, later, key), t)
    for change in ({"number": "1"}, {"seq": True}, {"kind": "note"}, {"extra": 1}): bad([*log[:-1], {**log[-1], **change}], "(form|fields):witness_log", f"wrong form {change}")
    text = "".join(json.dumps(e) + "\n" for e in log[:-1]) + json.dumps(log[-1])[:-1] + ', "seq": 1}\n'; f = w.path(text); r = sh(sys.executable, "-I", "-B", ROOT / "verification/campaign_receipt_verifier.py", "receipt", w.path(run["receipt"]), "--trust", w.path(w.trust), "--export", w.path(run["export"]), "--witness-log", f, cwd=w.tmp); assert json.loads(r.stdout)["why"] == "duplicate_name"; attack("evidence", "witness log: a name given twice", "FAIL", "duplicate_name")


def resign_last(w, before, entry, key):
    body = {**{k: v for k, v in entry.items() if k != "signature"}, "number": len(before) + 1, "prev": head(before[-1])}; f = w.tmp / "m"; f.write_bytes(verifier.canon(body))
    return [{**body, "signature": subprocess.run(["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", key, "-in", f], check=True, capture_output=True).stdout.hex()}]
