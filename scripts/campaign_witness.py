#!/usr/bin/env python3
"""An outside witness for campaign ledgers. It belongs on another machine, under another account, with its own key. Needs Python and openssl.

    campaign_witness.py HOME < request.json     answer one request (the launcher starts this, for example through ssh)

HOME holds `witness.key` (Ed25519, made by the operator of that machine) and `log.jsonl`, its own append-only signed log. It approves nothing. It
refuses a ledger history that does not continue the one it saw last: an older copy put back, a fork, a cut or changed event.
`{"ask": "latest", "ledger_id": ...}` also gives `log_head`, the hash of its last entry: tell it to whoever checks evidence, through a separate channel.
It imports no RSI-X code. On the same machine under the same account it is not independent.
"""
import fcntl, hashlib, json, os, subprocess, sys, tempfile, time
from pathlib import Path

canon = lambda x: json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
sha = lambda b: hashlib.sha256(b).hexdigest()


class Refused(Exception):
    pass


def need(ok, why):
    if not ok: raise Refused(why)


def answer(home, q):
    prev, last, ledger = "0" * 64, None, q["ledger_id"]; need(isinstance(ledger, str) and len(ledger) == 32, "bad_ledger_id"); number = 0
    for number, line in enumerate((home / "log.jsonl").read_text().splitlines(), 1):
        e = json.loads(line); need(e["number"] == number and e["prev"] == prev, "witness_log_damaged"); prev = sha(canon({k: v for k, v in e.items() if k != "signature"})); last = e if e["ledger_id"] == ledger else last
    if q["ask"] == "latest": return {"seq": last["seq"] if last else 0, "log_head": prev}
    need(q["ask"] == "checkpoint", "bad_request"); seq, head = (last["seq"], last["head"]) if last else (0, "0" * 64)
    for r in q["events"]:
        b = json.loads(r["body_json"]); need(r["seq"] == b["seq"] == seq + 1 and r["prev"] == head and sha((r["prev"] + r["body_json"]).encode()) == r["hash"], "history_does_not_continue"); need(seq or (b["event"], b["ledger_id"]) == ("CREATE", ledger), "history_must_start_at_creation"); seq, head = r["seq"], r["hash"]
    need(seq and (q["seq"], q["head"]) == (seq, head), "history_does_not_continue")
    body = {"number": number + 1, "prev": prev, "time": int(time.time()), "ledger_id": ledger, "seq": seq, "head": head, "kind": "checkpoint"}
    with tempfile.NamedTemporaryFile() as f:
        f.write(canon(body)); f.flush(); signature = subprocess.run(["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", str(home / "witness.key"), "-in", f.name], check=True, capture_output=True, timeout=20).stdout.hex()
    entry = {**body, "signature": signature}
    with open(home / "log.jsonl", "ab") as f: f.write(canon(entry) + b"\n"); f.flush(); os.fsync(f.fileno())
    return {"entry": entry}


def main():
    if len(sys.argv) != 2: print(__doc__); return 2
    home = Path(sys.argv[1])
    try:
        q = json.loads(sys.stdin.buffer.read(64 * 1024 * 1024))
        with open(home / "log.jsonl", "ab") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX); print(json.dumps({"ok": True, **answer(home, q)}))
        return 0
    except Refused as why: print(json.dumps({"ok": False, "refused": str(why)}))
    except (KeyError, TypeError, ValueError, OSError, AttributeError, subprocess.SubprocessError) as exc: print(json.dumps({"ok": False, "refused": f"malformed:{type(exc).__name__}"}))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
