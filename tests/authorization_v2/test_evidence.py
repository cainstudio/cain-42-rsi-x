"""The verifier, as a separate program, against changed, cut, exchanged and missing evidence."""
import copy, json, subprocess, sys
import pytest
from .conftest import ROOT, ok, put, sh, verifier

DELTA = '{"verdict": "PASS", "rename_delta": 0.0}'


def test_every_changed_receipt_field(w, attack):
    ok(w.run(w.token("run", 2, DELTA, kind="confirmatory", name="confirm-1"), env=w.wit)); r, e = w.receipt(), w.export(); log = w.witness_log(); code, out = w.verify(); assert (code, out["result"]) == (0, "PASS"), out
    def leaves(x, path=()):
        if isinstance(x, dict) and x:
            for k in x: yield from leaves(x[k], (*path, k))
        else: yield path
    def fails(r, e=e, trust=w.trust, **kw):
        with pytest.raises((verifier.Bad, KeyError, TypeError, ValueError, AttributeError, IndexError)): verifier.verify_receipt(r, trust, e, w.repo if "repo" not in kw else kw.pop("repo"), kw.pop("protocol", w.p), kw.pop("files", w.place() / "repo"), None, kw.pop("log", log), **kw)
    again = lambda r: {**(b := {k: v for k, v in r.items() if k != "receipt_hash"}), "receipt_hash": verifier.sha(b)}; count = 0
    for path in leaves(r):
        for value in ("x", None, 0, 1, True, [], {}):
            bad = put(path, value)(r)
            if verifier.canon(bad) == verifier.canon(r): continue
            fails(bad); count += 1
            if path != ("receipt_hash",): fails(again(bad))
    attack("evidence", "receipt corruption: every field, with and without a new hash", "FAIL", f"{count} changed receipts, none accepted")
    for name, bad in {"ledger truncation": {**e, "events": e["events"][:-1], "head": e["events"][-2]["hash"]}, "tokens missing": {**e, "tokens": []}, "token doubled": {**e, "tokens": e["tokens"] * 2}, "event changed": put(["events", 1, "body_json"], e["events"][1]["body_json"].replace("confirm-1", "confirm-2"))(e), "head changed": {**e, "head": "0" * 64}, "events exchanged": {**e, "events": [e["events"][0], e["events"][2], e["events"][1]]}}.items(): fails(r, bad); attack("evidence", f"verifier: {name}", "FAIL", "FAIL")
    t = copy.deepcopy(w.trust); t["approvers"][0]["status"] = "revoked"
    for name, trust in {"approver key revoked": t, "no approver": {**w.trust, "approvers": []}, "no witness": {**w.trust, "witnesses": []}, "another repository": {**w.trust, "repository": "x"}, "authorization revoked": {**w.trust, "revoked_authorizations": [r["authorization_ref"]["authorization_id"]]}}.items(): fails(r, trust=trust); attack("evidence", f"verifier: {name}", "FAIL", "FAIL")
    fails(r, commit="0" * 40); fails(r, protocol={**w.p, "question": "Another question?"}); assert any("not in this clone" in m for m in verifier.verify_receipt(r, w.trust, e, ROOT, w.p, w.place() / "repo", None, log)); f = w.place() / "repo/probe_result.txt"; f.write_text("better"); fails(r); attack("evidence", "written file changed later", "FAIL", "FAIL")


def test_receipt_cut_exchanged_or_made_up(w, attack):
    ok(w.run(w.token())); first, p1 = w.receipt(), w.p; text = json.dumps(first)
    for part in (0, 1, len(text) // 2, len(text) - 1):
        code, out = w.verify(text[:part] or " "); assert code == 1 and out["result"] == "FAIL"
    attack("evidence", "receipt truncation", "FAIL", "4 lengths, all FAIL"); code, out = w.verify(json.dumps({"ok": True, "result": "PASS", "message": "campaign succeeded"})); assert code == 1; attack("evidence", "success message instead of a receipt", "FAIL", out)
    ok(w.run(w.token(name="probe-2"))); second = next(json.loads(f.read_text()) for f in w.ledger.glob("runs/*/receipt.json") if "probe-2" in f.read_text()); code, out = w.verify(second, protocol=p1); assert code == 1, out; attack("evidence", "receipt of another campaign", "FAIL", out["why"])
    mixed = {**{k: v for k, v in second.items() if k != "receipt_hash"}, "authorization_ref": first["authorization_ref"]}; code, out = w.verify({**mixed, "receipt_hash": verifier.sha(mixed)}); assert code == 1; attack("evidence", "receipt with the approval of another campaign", "FAIL", out["why"])


def test_missing_evidence_is_never_a_pass(w, attack):
    ok(w.run(w.token(kind="exploratory", name="dev-1"), env=w.wit)); assert w.verify()[0] == 0
    for gone in ("trust", "repo", "protocol", "export", "files", "witness_log"): code, out = w.verify(**{gone: None}); assert (code, out["result"]) == (2, "INDETERMINATE"), (gone, out); attack("evidence", f"verifier without: {gone}", "INDETERMINATE", out["result"])
    code, out = w.verify(repo=w.tmp); assert code != 0; mine = [e for e in w.witness_log()]; code, out = w.verify(witness_log=mine[:-1]); assert (code, out["result"]) == (2, "INDETERMINATE"), out; attack("evidence", "witness has not seen the end", "INDETERMINATE", out["missing"]); bad = copy.deepcopy(mine); bad[-1]["signature"] = "0" * 128; code, out = w.verify(witness_log=bad); assert code == 1; attack("evidence", "witness signature forged", "FAIL", out["why"])


@pytest.mark.parametrize("text", ['{"verdict": "PASS"}', '{"verdict": "PASS", "rename_delta": 0.001}', '{"verdict": "PASS", "rename_delta": 0}', '{"verdict": "PASS", "rename_delta": false}', '{"verdict": "PASS", "rename_delta": "0.0"}', "no json"])
def test_a_confirmatory_run_without_an_exact_zero(w, attack, text):
    ok(w.run(w.token("run", 1, text, kind="confirmatory", name="confirm-2"), env=w.wit)); code, out = w.verify(); assert code == 1 and "rename_delta" in out["why"], out; attack("rename", f"confirmatory result says {text}", "FAIL", out["why"])


def test_tokens_checked_before_use(w, attack):
    token = w.token(); go = lambda t, *a: (r := sh(sys.executable, "-I", "-B", ROOT / "verification/campaign_receipt_verifier.py", "token", w.path(t), "--trust", w.path(w.trust), "--repo", w.repo, "--protocol", w.path(w.p), *a, cwd=w.tmp), json.loads(r.stdout)["result"])[1]; e = ["--export", w.path(w.export())]
    assert go(token, *e) == "PASS" and go(token) == "INDETERMINATE"; assert go(put(["nonce"], "0" * 64)(token), *e) == go(w.sign(w.again("probe-1"), now=1000), *e) == go(w.sign(put(["binding", "code_manifest_sha256"], "0" * 64)(w.again("probe-1"))), *e) == go(w.sign(put(["binding", "commit_sha"], "0" * 40)(w.again("probe-1"))), *e).replace("INDETERMINATE", "FAIL") == "FAIL"
    ok(w.run(token)); assert go(token, "--export", w.path(w.export())) == "FAIL"; attack("authorization", "verifier: token already used", "FAIL", "FAIL")


def test_the_verifier_stands_alone(w):
    text = (ROOT / "verification/campaign_receipt_verifier.py").read_text(); assert "improver" not in text.replace("Imports nothing from RSI-X", ""); alone = w.tmp / "v.py"; alone.write_text(text); r = subprocess.run([sys.executable, "-I", "-B", alone, "--help"], cwd=w.tmp, capture_output=True); assert r.returncode == 0


def test_schemas_and_programs_agree(w):
    """The schema files, the launcher and the verifier have separate field lists on purpose. Here they must name the same fields."""
    s = {n: json.loads((ROOT / f"governance/schemas/rsix.campaign_{n}.v2.schema.json").read_text()) for n in ("authorization", "receipt")}
    def same(schema, form, at):
        schema = next((o for o in schema.get("anyOf", [schema]) if o.get("type") != "null"), schema); form = form[1] if isinstance(form, tuple) else form
        if isinstance(form, dict) and "properties" in schema:
            assert set(schema["properties"]) == set(form) == set(schema["required"]) and schema["additionalProperties"] is False, at
            for k in form: same(schema["properties"][k], form[k], f"{at}.{k}")
    same(s["authorization"], verifier.TOKEN, "token"); same(s["receipt"], verifier.RECEIPT, "receipt")
