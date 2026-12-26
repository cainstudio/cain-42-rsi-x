#!/usr/bin/env python3
"""Independent check of campaign tokens and receipts (rsix.campaign_authorization.v2, rsix.campaign_receipt.v2).
Imports nothing from RSI-X. Needs Python 3, git and openssl.

    campaign_receipt_verifier.py token   TOKEN.json   --trust TRUST.json --repo CLONE --protocol PROTOCOL.json [--export LEDGER.json]
    campaign_receipt_verifier.py receipt RECEIPT.json --trust TRUST.json --repo CLONE --protocol PROTOCOL.json --export LEDGER.json --files FOLDER [--log OUTPUT.txt] [--witness-log LOG.jsonl]
                                                      [--witness-head HASH] [--commit SHA]

Result: PASS (exit 0), FAIL (1: something contradicts), INDETERMINATE (2: nothing contradicts, but evidence is missing; the list says what).
Take the trust file from the reviewed repository, not from the machine that ran the campaign. `--repo` is your own clone.

It does not read any success message; it recomputes: hashes, the approver's and the witness's signatures, the file list of the commit from git, the
protocol's hash, that the token allowed exactly this commit, protocol, campaign, action, target and limits, the ledger's hash chain, one start and one
end for one token, times, limits, revocation, and the written files.

The witness log must be the whole log, as the witness keeps it, from its first entry: each entry is numbered, names the hash of the one before and is
signed. So a changed, exchanged, repeated or removed entry is noticed, except entries removed from the end. Only `--witness-head` shows those: the hash
of a log entry (`log_head`), asked from the witness directly and not taken from whoever hands over the evidence.

It cannot show: that the numbers are right (repeat the run for that); that the program really ran and its output was not made by hand on the same
machine; that approver and witness are other people or on other machines; that nothing else ran without a receipt; that a ledger never shown to the
witness was not replaced.
"""
import argparse, hashlib, json, math, re, subprocess, sys, tempfile, time
from pathlib import Path

RUNS = {"RUN_REHEARSAL_CAMPAIGN": "rehearsal", "RUN_DEV_CAMPAIGN": "exploratory", "RUN_CONFIRMATORY_CAMPAIGN": "confirmatory"}
T, R, HEX = "rsix.campaign_authorization.v2", "rsix.campaign_receipt.v2", re.compile(r"[0-9a-f]{64}")
LABELS = {"AGI": "NOT ESTABLISHED", "RSI": "EXPERIMENTAL", "LEVEL_E": "NOT ESTABLISHED", "FULL_RSI_X_LOOP": "NOT ESTABLISHED", "INDEPENDENT_EXTERNAL_REPLICATIONS": 0}
# field -> kind; written out here again on purpose, not read from the repository's schema files
BINDING = {"repository": str, "root_commit": 40, "commit_sha": 40, "require_clean_worktree": True, "code_manifest_sha256": 64, "protocol_sha256": 64, "protocol_registry_head": 64, "ledger_id": 32, "expected_ledger_head": 64,
           "target": {"entrypoint": str, "arguments": [str]}, "compute_ceiling": {"max_task_runs": int, "max_wall_seconds": int}, "witness": (None, {"identity": str, "public_key_sha256": 64})}
TOKEN = {"schema": T, "authorization_id": str, "campaign_id": str, "action_type": str, "nonce": 64, "single_use": True, "binding": BINDING, "approver": {"identity": str, "key_algorithm": "ed25519", "public_key_sha256": 64},
         "validity": {"issued_at_utc": int, "expires_at_utc": int, "max_clock_skew_seconds": int}, "payload_sha256": 64, "signature": {"algorithm": "ed25519", "signed_message": str, "signature_hex": 128}}
ENTRY = {"number": int, "prev": 64, "time": int, "ledger_id": 32, "seq": int, "head": 64, "kind": "checkpoint", "signature": 128}
RECEIPT = {"schema": R, "receipt_id": str, "execution_id": str, "campaign_id": str, "action_type": str, "authorization_ref": {"authorization_id": str, "payload_sha256": 64, "approver_identity": str, "approver_key_sha256": 64},
           "provenance": {"binding": BINDING, "git_status_clean": True, "ledger_head_after_start": 64, "witness_start_entry": (None, ENTRY), "witness_on_another_host": str},
           "execution_accounting": {"started_at_utc": int, "finished_at_utc": int, "terminal_state": str, "exit_code": (None, int), "stopped": (None, str), "task_runs": (None, int), "within_compute_ceiling": (None, bool), "rename_delta": (None, float)},
           "outputs": {"files": (None, dict), "log_sha256": (None, 64), "verdict": (None, str)}, "epistemic_labels": LABELS, "receipt_hash": 64}


class Bad(Exception):
    pass


def need(ok, why):
    if not ok: raise Bad(why)


def canon(x): return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
def sha(x): return hashlib.sha256(canon(x)).hexdigest()


def parse(text, name):
    def pairs(items): need(len({k for k, _ in items}) == len(items), "duplicate_name"); return dict(items)
    def bad(_): raise Bad("not_a_number")
    try: return json.loads(text.decode("utf-8"), object_pairs_hook=pairs, parse_constant=bad)
    except (ValueError, RecursionError): raise Bad(f"malformed:{name}") from None


def load(path): return parse(Path(path).read_bytes(), Path(path).name)


def form(x, want, at):
    if isinstance(want, tuple):
        if x is not None: form(x, want[1], at)
    elif isinstance(want, dict):
        need(isinstance(x, dict) and set(x) == set(want), f"fields:{at}")
        for k in want: form(x[k], want[k], f"{at}.{k}")
    elif isinstance(want, list):
        need(isinstance(x, list), f"form:{at}")
        for v in x: form(v, want[0], at)
    elif type(want) is int and at.endswith("REPLICATIONS"): need(type(x) is int and x == want, f"form:{at}")
    elif type(want) is int: need(isinstance(x, str) and re.fullmatch(f"[0-9a-f]{{{want}}}", x), f"form:{at}")
    elif isinstance(want, type): need(type(x) is want and (want is not str or x) and (want is not int or abs(x) < 2**53) and (want is not float or math.isfinite(x)), f"form:{at}")
    else: need(type(x) is type(want) and x == want, f"form:{at}")


def signed(pem, message, signature):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); (d / "k").write_text(pem); (d / "m").write_bytes(message); (d / "s").write_bytes(bytes.fromhex(signature)); go = lambda *a: subprocess.run(["openssl", *a], capture_output=True)
        kind = go("pkey", "-pubin", "-in", str(d / "k"), "-noout", "-text")
        return kind.returncode == 0 and b"ED25519" in kind.stdout.upper() and go("pkeyutl", "-verify", "-pubin", "-inkey", str(d / "k"), "-rawin", "-in", str(d / "m"), "-sigfile", str(d / "s")).returncode == 0


def git(repo, *args, data=None):
    run = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args], input=data, capture_output=True); need(run.returncode == 0, f"git:{args[0]}"); return run.stdout


def key_of(entries, identity, key_sha):
    return next((k for k in entries if k["identity"] == identity and hashlib.sha256(k["public_key_pem"].encode()).hexdigest() == key_sha), None)


def check_token(t, trust, repo=None, protocol=None, commit=None):
    """Everything about a token that does not depend on time or use. Returns what could not be checked."""
    form(t, TOKEN, "token"); b, a, v, missing = t["binding"], t["approver"], t["validity"], []; message = f"{T}:{t['payload_sha256']}"
    need(sha({k: x for k, x in t.items() if k not in ("payload_sha256", "signature")}) == t["payload_sha256"] and t["signature"]["signed_message"] == message, "token_hash")
    need(t["action_type"] in RUNS, "action_starts_nothing"); need(0 < v["expires_at_utc"] - v["issued_at_utc"] <= 86400 and 0 <= v["max_clock_skew_seconds"] <= 5, "valid_for_too_long"); need(min(b["compute_ceiling"].values()) > 0, "limits")
    k = key_of(trust["approvers"], a["identity"], a["public_key_sha256"]); need(k, "approver_not_trusted"); need(k["status"] in ("active", "retired"), "approver_key_revoked"); need(t["action_type"] in k["actions"], "key_may_not_approve_this_action"); need(t["authorization_id"] not in trust["revoked_authorizations"], "authorization_revoked")
    need(signed(k["public_key_pem"], message.encode(), t["signature"]["signature_hex"]), "approver_signature"); need(b["repository"] == trust["repository"] and b["root_commit"] == trust["root_commit"], "another_repository"); need(commit in (None, b["commit_sha"]), "another_commit")
    need((b["witness"] is not None) == (t["action_type"] in trust["witness_required_for"]), "witness_policy"); need(b["witness"] is None or key_of(trust["witnesses"], b["witness"]["identity"], b["witness"]["public_key_sha256"]), "witness_not_trusted")
    if repo is None: missing.append("repo: commit and file list not checked")
    else:
        try: git(repo, "cat-file", "-e", b["commit_sha"] + "^{commit}")
        except Bad: missing.append("repo: the approved commit is not in this clone")
        else:
            need(git(repo, "rev-list", "--max-parents=0", b["commit_sha"]).decode().split() == [b["root_commit"]], "another_repository"); names, ids = [], []
            for e in filter(None, git(repo, "ls-tree", "-rz", b["commit_sha"]).decode().split("\0")): meta, name = e.split("\t", 1); names.append(name); ids.append(meta.split()[2])
            raw, at, files = git(repo, "cat-file", "--batch", data=("\n".join(ids) + "\n").encode()), 0, {}
            for name in names: end = raw.index(b"\n", at); size = int(raw[at:end].split()[2]); files[name] = hashlib.sha256(raw[end + 1:end + 1 + size]).hexdigest(); at = end + size + 2
            need(sha(files) == b["code_manifest_sha256"], "file_list_of_the_commit"); need(b["target"]["entrypoint"] in files, "target_not_in_the_commit")
    if protocol is None: missing.append("protocol: not checked")
    else:
        need(sha(protocol) == b["protocol_sha256"], "another_protocol"); need((protocol["name"], protocol["kind"], protocol["approver_key_sha256"]) == (t["campaign_id"], RUNS[t["action_type"]], a["public_key_sha256"]), "protocol_for_another_campaign_action_or_approver")
        need(protocol["target"] == b["target"] and protocol["compute_ceiling"] == b["compute_ceiling"], "protocol_target_or_limits")
    return missing


def check_ledger(x):
    """The hash chain. Returns the events as (hash, previous hash, body)."""
    head, out = "0" * 64, []; need(isinstance(x, dict) and x.get("schema") == "rsix.campaign_ledger_export.v2", "ledger_form")
    for i, e in enumerate(x["events"], 1):
        need(e["seq"] == i and e["prev"] == head and hashlib.sha256((e["prev"] + e["body_json"]).encode()).hexdigest() == e["hash"], f"ledger_chain:{i}"); body = json.loads(e["body_json"]); need(body["seq"] == i and (body["event"] == "CREATE") == (i == 1), f"ledger_chain:{i}"); head = e["hash"]; out.append((head, e["prev"], body))
    need(out and head == x["head"] and out[0][2]["ledger_id"] == x["ledger_id"], "ledger_head_or_name"); return out


def check_entry(e, token, trust, head):
    form(e, ENTRY, "witness_entry"); w = token["binding"]["witness"]; k = key_of(trust["witnesses"], w["identity"], w["public_key_sha256"])
    need(e["ledger_id"] == token["binding"]["ledger_id"] and e["head"] == head, "witness_entry_for_something_else"); need(k["status"] in ("active", "retired") and signed(k["public_key_pem"], canon({x: y for x, y in e.items() if x != "signature"}), e["signature"]), "witness_signature")


def check_witness_log(log, trust, head=None):
    """The witness's own chain over all its ledgers. A ledger's `seq` may stay the same (asked twice) or jump (several events at once), never go back."""
    prev, seen, hashes = "0" * 64, {}, set(); keys = [k["public_key_pem"] for k in trust["witnesses"] if k["status"] in ("active", "retired")]
    for n, e in enumerate(log, 1):
        form(e, ENTRY, "witness_log"); need(e["number"] == n, f"witness_log_number:{n}"); need(e["prev"] == prev, f"witness_log_chain:{n}"); body = {k: v for k, v in e.items() if k != "signature"}
        need(any(signed(k, canon(body), e["signature"]) for k in keys), f"witness_log_signature:{n}"); seq, at = seen.get(e["ledger_id"], (0, None))
        need(e["seq"] > seq or (e["seq"], e["head"]) == (seq, at), f"witness_log_goes_back:{n}"); seen[e["ledger_id"]] = (e["seq"], e["head"]); prev = sha(body); hashes.add(prev)
    need(head is None or head in hashes, "witness_log_older_than_its_head")


def verify_token(t, trust, repo=None, protocol=None, export=None, commit=None, now=None):
    now = int(time.time()) if now is None else now; missing = check_token(t, trust, repo, protocol, commit); v, b = t["validity"], t["binding"]; need(v["issued_at_utc"] <= now + v["max_clock_skew_seconds"] and now <= v["expires_at_utc"], "outside_its_time")
    need(key_of(trust["approvers"], t["approver"]["identity"], t["approver"]["public_key_sha256"])["status"] == "active", "approver_key_retired")
    if export is None: missing.append("export: whether the token was used or revoked is not checked")
    else:
        events = check_ledger(export); need(export["ledger_id"] == b["ledger_id"], "another_ledger"); need(not any(e["event"] == "REVOKE" and e["authorization_id"] == t["authorization_id"] for _, _, e in events), "authorization_revoked")
        need(not any(e["event"] == "START" and (e["authorization_id"] == t["authorization_id"] or e["campaign_id"] == t["campaign_id"]) for _, _, e in events) and not any(x["nonce"] == t["nonce"] for x in export["tokens"]), "already_used"); need(export["head"] == b["expected_ledger_head"], "ledger_moved_on")
    return missing


def verify_receipt(r, trust, export=None, repo=None, protocol=None, files=None, log=None, witness_log=None, commit=None, witness_head=None):
    form(r, RECEIPT, "receipt"); need(sha({k: v for k, v in r.items() if k != "receipt_hash"}) == r["receipt_hash"], "receipt_hash"); a, p, x = r["authorization_ref"], r["provenance"], r["execution_accounting"]
    need(x["terminal_state"] in ("COMPLETED", "FAILED", "INTERRUPTED", "UNKNOWN"), "end_state")
    if export is None: return ["export: token, signature, single use and the recorded end are not checked"]
    events = check_ledger(export); found = [t for t in export["tokens"] if t.get("authorization_id") == a["authorization_id"]]; need(len(found) == 1, "token_missing_or_doubled"); t = found[0]; missing = check_token(t, trust, repo, protocol, commit); b, v, c = t["binding"], t["validity"], t["binding"]["compute_ceiling"]
    need(canon(p["binding"]) == canon(b), "not_what_was_approved"); need((t["action_type"], t["campaign_id"]) == (r["action_type"], r["campaign_id"]), "token_for_another_action_or_campaign")
    need((a["payload_sha256"], a["approver_identity"], a["approver_key_sha256"]) == (t["payload_sha256"], t["approver"]["identity"], t["approver"]["public_key_sha256"]), "another_approval"); need(export["ledger_id"] == b["ledger_id"], "another_ledger")
    starts = [e for e in events if e[2]["event"] == "START" and (e[2]["authorization_id"] == t["authorization_id"] or e[2]["execution_id"] == r["execution_id"] or e[2]["campaign_id"] == r["campaign_id"])]; ends = [e for e in events if e[2]["event"] == "FINISH" and e[2]["execution_id"] == r["execution_id"]]
    need(len(starts) == 1, "not_exactly_one_start"); need(len(ends) == 1, "not_exactly_one_end"); (sh, sp, s), (eh, _, f) = starts[0], ends[0]; need((s["execution_id"], s["authorization_id"], s["payload_sha256"], s["campaign_id"]) == (r["execution_id"], t["authorization_id"], t["payload_sha256"], r["campaign_id"]), "start_of_something_else")
    need(sp == b["expected_ledger_head"] and sh == p["ledger_head_after_start"], "ledger_not_in_the_approved_state"); need(f["seq"] > s["seq"] and (f["receipt"], f["state"]) == (r["receipt_hash"], x["terminal_state"]), "end_of_something_else")
    need(not any(e["event"] == "REVOKE" and e["authorization_id"] == t["authorization_id"] and e["seq"] < s["seq"] for _, _, e in events), "authorization_revoked")
    need(v["issued_at_utc"] - v["max_clock_skew_seconds"] <= s["time"] <= v["expires_at_utc"], "started_outside_the_allowed_time"); need(s["time"] - 120 <= x["started_at_utc"] <= x["finished_at_utc"], "times"); state = x["terminal_state"]
    need(x["within_compute_ceiling"] is None if x["task_runs"] is None else type(x["within_compute_ceiling"]) is bool and 0 <= x["task_runs"] <= c["max_task_runs"], "limits_statement"); need((state == "UNKNOWN") == (x["task_runs"] is None), "unknown_end_with_details")
    if state == "COMPLETED": need(x["exit_code"] == 0 and x["stopped"] is None and x["within_compute_ceiling"] is True and x["finished_at_utc"] - x["started_at_utc"] <= c["max_wall_seconds"] + 60, "completed_but_was_not")
    if state == "FAILED": need(x["stopped"] is None and x["exit_code"] is not None and (x["exit_code"] > 0 or x["within_compute_ceiling"] is False), "failed_but_was_not")
    if state == "INTERRUPTED": need(x["stopped"] or (x["exit_code"] or 0) < 0, "interrupted_but_was_not")
    if state != "COMPLETED": need(r["outputs"]["verdict"] is None and x["rename_delta"] is None, "result_of_an_unfinished_run")
    if r["action_type"] == "RUN_CONFIRMATORY_CAMPAIGN" and state == "COMPLETED": need(x["rename_delta"] == 0.0 and type(x["rename_delta"]) is float, "rename_delta_is_not_zero")
    if b["witness"]:
        need(p["witness_start_entry"] or state in ("INTERRUPTED", "UNKNOWN"), "start_not_witnessed")
        if p["witness_start_entry"]: check_entry(p["witness_start_entry"], t, trust, sh)
        if witness_log is None: missing.append("witness-log: the end is not confirmed by the witness")
        else:
            check_witness_log(witness_log, trust, witness_head); last = [e for e in witness_log if e["ledger_id"] == b["ledger_id"]]; at = [e for e in last if e["head"] == eh or (e["seq"] > f["seq"] and any(h == e["head"] for h, _, _ in events))]
            if at: check_entry(at[0], t, trust, at[0]["head"])
            else: missing.append("witness-log: the witness has not seen the end")
            need(all(any(h == e["head"] and y["seq"] == e["seq"] for h, _, y in events) for e in last if e["seq"] <= len(events)), "ledger_differs_from_what_the_witness_saw"); need(not last or last[-1]["seq"] <= len(events), "ledger_older_than_the_witness")
    want = r["outputs"]["files"]
    if want is None: missing.append("files: this receipt lists none (unknown end)")
    elif files is None: missing.append("files: not checked")
    else:
        for name, h in want.items():
            path = Path(files) / name; need(".." not in name.split("/") and not name.startswith("/"), f"output_path:{name}")
            if h == "deleted": need(not path.exists(), f"output:{name}")
            elif h.startswith("symlink:"): need(path.is_symlink(), f"output:{name}")
            else: need(HEX.fullmatch(h) and path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest() == h, f"output:{name}")
    if log is not None and r["outputs"]["log_sha256"] is None: missing.append("log: this receipt has no hash of it")
    elif log is not None: need(hashlib.sha256(Path(log).read_bytes()).hexdigest() == r["outputs"]["log_sha256"], "output_log")
    return missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("what", choices=["token", "receipt"]); ap.add_argument("file")
    for o in ("trust", "repo", "protocol", "export", "files", "log", "witness-log", "witness-head", "commit"): ap.add_argument(f"--{o}")
    a = ap.parse_args(); say = lambda result, **more: print(json.dumps({"result": result, "checked": a.what, **more}, indent=1))
    try:
        x = load(a.file)
        if not a.trust: say("INDETERMINATE", missing=["trust: without the trusted keys nothing can be concluded"]); return 2
        kw = dict(trust=load(a.trust), repo=a.repo, protocol=load(a.protocol) if a.protocol else None, export=load(a.export) if a.export else None, commit=a.commit)
        if a.what == "token": missing = verify_token(x, **kw)
        else: missing = verify_receipt(x, files=a.files, log=a.log, witness_log=[parse(l, "witness-log") for l in Path(a.witness_log).read_bytes().splitlines()] if a.witness_log else None, witness_head=a.witness_head, **kw)
        if missing: say("INDETERMINATE", missing=missing); return 2
        cut = ["that the witness log was not cut at its end (--witness-head)"] if a.what == "receipt" and x["provenance"]["binding"]["witness"] and not a.witness_head else []
        say("PASS", **({"state": x["execution_accounting"]["terminal_state"]} if a.what == "receipt" else {}), not_shown=["that the numbers are right", "that approver and witness are other people or on other machines", "that nothing else ran without a receipt", *cut]); return 0
    except Bad as why: say("FAIL", why=str(why)); return 1
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, RecursionError) as exc: say("FAIL", why=f"malformed:{type(exc).__name__}"); return 1
    except OSError as exc: say("INDETERMINATE", missing=[f"a tool or file could not be used: {type(exc).__name__}"]); return 2


if __name__ == "__main__":
    raise SystemExit(main())
