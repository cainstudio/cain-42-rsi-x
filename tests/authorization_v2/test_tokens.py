"""Attacks on the approval and on what it is bound to."""
import copy, json, time
import pytest
from .conftest import ROOT, commit, newkey, ok, put, sh


def test_the_intended_way(w, attack):
    ok(w.run(w.token("workers", 4))); r = w.receipt(); x = r["execution_accounting"]
    assert x["terminal_state"] == "COMPLETED" and x["task_runs"] == 4 and list(r["outputs"]["files"]) == ["probe_result.txt"]; code, out = w.verify(commit=w.commit); assert code == 0 and out["result"] == "PASS", out
    assert not ok(sh("git", "status", "--porcelain", cwd=w.repo)), "the run wrote into the working tree"; attack("control", "approved campaign", "runs once, verifier PASS", out["result"])


SUBSTITUTIONS = [("commit", ["binding", "commit_sha"], "0" * 40, "binding_mismatch:commit_sha"), ("manifest", ["binding", "code_manifest_sha256"], "0" * 64, "binding_mismatch:code_manifest"), ("protocol hash", ["binding", "protocol_sha256"], "0" * 64, "binding_mismatch:protocol_sha256"),
    ("protocol list", ["binding", "protocol_registry_head"], "0" * 64, "binding_mismatch:protocol_registry_head"), ("ledger", ["binding", "ledger_id"], "0" * 32, "binding_mismatch:ledger_id"), ("ledger state", ["binding", "expected_ledger_head"], "0" * 64, "binding_mismatch:expected_ledger_head"),
    ("repository name", ["binding", "repository"], "someone/else", "binding_mismatch:repository"), ("repository root", ["binding", "root_commit"], "0" * 40, "binding_mismatch:root_commit"), ("target arguments", ["binding", "target", "arguments"], ["run", "9"], "binding_mismatch:target"),
    ("target program", ["binding", "target", "entrypoint"], "run_campaign2.py", "binding_mismatch:target"), ("target path", ["binding", "target", "entrypoint"], "../../tmp/x.py", "schema:token.binding.target.entrypoint"), ("absolute target", ["binding", "target", "entrypoint"], "/tmp/x.py", "schema:"),
    ("more compute", ["binding", "compute_ceiling", "max_task_runs"], 11, "binding_mismatch:compute_ceiling"), ("far more compute", ["binding", "compute_ceiling", "max_task_runs"], 10**7, "too_large_for_a_rehearsal"), ("dirty tree allowed", ["binding", "require_clean_worktree"], False, "schema:"),
    ("campaign", ["campaign_id"], "probe-2", "protocol_not_frozen"), ("campaign path", ["campaign_id"], "../../x", "schema:"), ("action: development", ["action_type"], "RUN_DEV_CAMPAIGN", "action_type_mismatch"), ("action: confirmatory", ["action_type"], "RUN_CONFIRMATORY_CAMPAIGN", "action_type_mismatch"),
    ("action: analysis", ["action_type"], "STATISTICAL_REANALYSIS", "action_type_mismatch"), ("action: adoption", ["action_type"], "ADOPT_CANDIDATE", "action_type_mismatch"), ("action: publication", ["action_type"], "PUBLISH_EVIDENCE", "action_type_mismatch"), ("action: policy", ["action_type"], "CHANGE_AUTH_POLICY", "action_type_mismatch"),
    ("unknown action", ["action_type"], "ANYTHING", "schema:"), ("version downgrade", ["schema"], "rsix.campaign_authorization.v1", "unknown_authorization_version"), ("unknown version", ["schema"], "rsix.campaign_authorization.v3", "unknown_authorization_version"), ("reusable token", ["single_use"], False, "schema:"),
    ("invented witness", ["binding", "witness"], {"identity": "x", "public_key_sha256": "0" * 64}, "binding_mismatch:witness")]


@pytest.mark.parametrize("name,path,value,why", SUBSTITUTIONS, ids=[s[0] for s in SUBSTITUTIONS])
def test_a_correctly_signed_token_for_something_else(w, attack, name, path, value, why):
    request = w.request(); changed = put(path, value)(request); token = w.sign({**changed, "schema": "rsix.campaign_authorization.v2"})
    if path == ["schema"] or path == ["single_use"]: token = w.sign(request); token = resign(w, put(path, value)(token))
    attack("binding substitution", name, f"refused: {why}", w.refused(token, why))


def resign(w, token):
    """What a real approver key would produce for a body that the signing program itself would not make."""
    import hashlib, subprocess, tempfile
    body = {k: v for k, v in token.items() if k not in ("payload_sha256", "signature")}; sha = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest(); m = "rsix.campaign_authorization.v2:" + sha
    with tempfile.NamedTemporaryFile() as f: f.write(m.encode()); f.flush(); s = subprocess.run(["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", w.owner[0], "-in", f.name], check=True, capture_output=True).stdout.hex()
    return {**body, "payload_sha256": sha, "signature": {"algorithm": "ed25519", "signed_message": m, "signature_hex": s}}


def test_missing_malformed_and_ambiguous_tokens(w, attack):
    r = w.request(); good = w.sign(r); no = w.cli(*w.head(), "run", w.tmp / "none.json"); assert no.returncode == 3 and not w.rows(); attack("authorization", "missing authorization", "refused", no.stderr); said = set()
    for text in ("", "{}", "[]", "null", "nope", "[" * 9000, json.dumps(good)[:-9], json.dumps(good)[:-1] + ', "nonce": "' + "0" * 64 + '"}', json.dumps(good).replace('"single_use": true', '"single_use": NaN')): said.add(w.refused(text, "refused"))
    for field in good: w.refused({k: v for k, v in good.items() if k != field}, "refused")
    for field in good["binding"]: b = {k: v for k, v in good["binding"].items() if k != field}; w.refused(resign(w, {**good, "binding": b}), "missing")
    w.refused(resign(w, {**good, "extra": 1}), "unknown_field"); w.refused(resign(w, put(["binding", "compute_ceiling", "max_task_runs"], True)(good)), "schema:"); w.refused(resign(w, put(["binding", "compute_ceiling", "max_task_runs"], 10.0)(good)), "schema:")
    attack("authorization", "malformed, truncated, ambiguous, unknown or missing fields", "all refused", f"{9 + len(good) + len(good['binding']) + 3} variants refused"); ok(w.run(good))         # none of them used up the good one


def test_forged_wrong_expired_and_revoked(w, attack):
    r = w.request(); good = w.sign(r); now = int(time.time()); say = lambda name, why, t: attack("authorization", name, f"refused: {why}", w.refused(t, why)); other = newkey(w.tmp, "x")
    say("changed after signing", "payload_hash_mismatch", put(["binding", "target", "arguments"], ["run", "9"])(good)); say("forged signature", "signature_invalid", put(["signature", "signature_hex"], "0" * 128)(good)); say("empty signature", "schema:", put(["signature", "signature_hex"], "")(good))
    say("signature of another token", "signature_invalid", put(["signature", "signature_hex"], w.sign(r)["signature"]["signature_hex"])(good)); say("unknown key", "approver_not_trusted", w.sign(r, key=other)); say("unknown key with the owner's name and key id", "signature_invalid", put(["signature", "signature_hex"], w.sign(r, key=other)["signature"]["signature_hex"])(good))
    say("revoked key", "approver_key_retired_or_revoked", w.sign(r, key=w.old, identity="old")); say("expired", "expired", w.sign(r, now=now - 1000)); say("from the future", "issued_in_the_future", w.sign(r, now=now + 100)); say("valid for too long", "valid_for_too_long", w.sign(r, seconds=86401)); say("never valid", "valid_for_too_long", w.sign(r, seconds=0))
    ok(w.cli(*w.head(), "revoke", good["authorization_id"])); say("revoked authorization, old ledger state", "binding_mismatch:expected_ledger_head", good)
    late = w.sign(w.again("probe-1")); fixed = resign(w, {**late, "authorization_id": good["authorization_id"]}); say("revoked authorization, signed again for the new state", "authorization_revoked", fixed)


def test_policy_changes_need_a_commit(w, attack):
    t = copy.deepcopy(w.trust); t["approvers"][1]["status"] = "active"; (w.repo / "governance/trust.json").write_text(json.dumps(t)); r = w.cli("freeze", w.path(w.protocol())); no = w.cli("request", "probe-1", "--to", w.tmp / "r.json"); assert no.returncode == 3 and "file_differs" in no.stderr; attack("authorization", "own key added to the trust file without a commit", "refused", no.stderr)
    commit(w.repo); attack("authorization", "trusted key that the protocol does not name", "refused", w.refused(w.sign(w.request(), key=w.old, identity="old"), "not_the_approver_named_in_the_protocol"))
    t = copy.deepcopy(w.trust); t["approvers"][0]["actions"] = ["STATISTICAL_REANALYSIS"]; (w.repo / "governance/trust.json").write_text(json.dumps(t)); commit(w.repo); attack("authorization", "key without the right for this action", "refused", w.refused(w.sign(w.again("probe-1")), "key_may_not_approve_this_action"))
    good = w.sign(put(["binding", "commit_sha"], "0" * 40)(w.again("probe-1"))); t = copy.deepcopy(w.trust); t["revoked_authorizations"] = [good["authorization_id"]]; (w.repo / "governance/trust.json").write_text(json.dumps(t)); commit(w.repo); attack("authorization", "authorization revoked in the trust file", "refused", w.refused(good, "authorization_revoked"))


def test_the_tree_must_be_the_commit(w, attack):
    token = w.token(); f = w.repo / "improver/evaluation_engine/evaluator.py"; old = f.read_text(); say = lambda name, why: attack("binding substitution", name, f"refused: {why}", w.refused(token, why))
    f.write_text(old + "\n"); say("dirty tree: changed program", "file_differs_from_the_commit"); ok(sh("git", "update-index", "--assume-unchanged", f, cwd=w.repo)); say("dirty tree: change hidden from git", "file_differs_from_the_commit"); ok(sh("git", "update-index", "--no-assume-unchanged", f, cwd=w.repo)); f.write_text(old)
    x = w.repo / "random.py"; x.write_text("x = 1"); say("dirty tree: planted module", "working_tree_not_clean"); (w.repo / ".git/info/exclude").write_text("random.py\n"); say("dirty tree: planted and ignored module", "ignored_program_files"); x.unlink(); (w.repo / ".git/info/exclude").write_text("")
    (w.repo / "notes.txt").write_text("later"); commit(w.repo); say("later commit", "binding_mismatch:commit_sha"); ok(sh("git", "reset", "-q", "--hard", w.commit, cwd=w.repo)); ok(w.run(token))


def test_protocols(w, attack):
    token = w.token(); f = w.ledger / "protocols/probe-1.json"; good = f.read_bytes(); p = json.loads(good); p["target"]["arguments"] = ["run", "9"]; f.write_text(json.dumps(p)); attack("binding substitution", "protocol changed after freezing", "refused", w.refused(token, "frozen_protocol_changed"))
    again = w.cli("freeze", w.path(p)); assert again.returncode == 3 and "frozen_protocol_cannot_change" in again.stderr; f.write_bytes(good); g = w.ledger / "registry.jsonl"; g.write_text(g.read_text().replace("probe-1", "probe-9")); attack("binding substitution", "protocol list changed", "refused", w.refused(token, "registry_damaged"))
    t = lambda e: {"target": {"entrypoint": e, "arguments": []}}
    for change in (t("/etc/passwd"), t("../x.py"), t("experiments/probe/../probe/probe.py"), t("scripts/campaign_witness.py"), t("verification/reexecute.py"), t("improver/governance/permit.py"), t("none.py"), t(None), {"name": "../x"}, {"name": "confirm-x"}, {"kind": "confirmatory"}, {"kind": "other"}, {"question": ""}, {"extra": 1},
                   {"approver_key_sha256": None}, {"compute_ceiling": {"max_task_runs": True, "max_wall_seconds": 9}}, {"compute_ceiling": {"max_task_runs": 10**9, "max_wall_seconds": 9}}, {"kind": "confirmatory", "name": "confirm-old", **t("run_campaign2.py")}):
        r = w.cli("freeze", w.path({**w.protocol(name="probe-7"), **change})); assert r.returncode == 3, change


def test_nobody_is_trusted_in_the_repository_itself():
    """No campaign can start until a reviewed commit adds a real key. That commit has to change this test too."""
    t = json.loads((ROOT / "governance/trust.json").read_text()); assert t["approvers"] == t["witnesses"] == t["confirmatory_programs"] == [] and {"RUN_DEV_CAMPAIGN", "RUN_CONFIRMATORY_CAMPAIGN"} == set(t["witness_required_for"])
    assert ok(sh("git", "rev-list", "--max-parents=0", "HEAD", cwd=ROOT)).split() == [t["root_commit"]]
