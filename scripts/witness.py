#!/usr/bin/env python3
"""An outside witness for RSI-X ledgers. It belongs on another machine, under another account, with its own key.

    python3 witness.py init HOME                      create the key and an empty log (once); prints the public key
    python3 witness.py serve-one HOME < request.json   answer one request; RSI-X starts this, for example through ssh
    python3 witness.py check HOME                      check the whole log and print what was witnessed

It holds no approval key and approves nothing. It keeps its own append-only, signed log, and refuses:
  - a ledger history that does not continue the one it saw last (an older copy put back, a fork, a cut or changed event)
  - a second exam for the same candidate and parent; every exam it allows is numbered and stays in its log
  - a certificate for a second adoption against the same parent while the first is not rejected in the history
It imports no RSI-X code. If it runs on the same machine under the same account, it is not independent.
"""
import fcntl, hashlib, json, os, re, secrets, subprocess, sys, tempfile, time
from pathlib import Path

HEX = re.compile(r"[0-9a-f]{64}")


def canon(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canon(value)).hexdigest()


class Refused(Exception):
    pass


def need(condition, why):
    if not condition:
        raise Refused(why)


def openssl(*args, message):
    with tempfile.NamedTemporaryFile() as f:
        f.write(message); f.flush()
        return subprocess.run(["openssl", "pkeyutl", *args, "-rawin", "-in", f.name], check=True, capture_output=True, timeout=10).stdout


def sign(home, body):
    return {**body, "signature": openssl("-sign", "-inkey", str(home / "witness.key"), message=canon(body)).hex()}


def read_log(home):
    prev, out = "0" * 64, []
    for number, line in enumerate((home / "log.jsonl").read_text().splitlines(), 1):
        entry = json.loads(line)
        need(entry["number"] == number and entry["prev"] == prev, f"witness_log_damaged:{number}")
        prev = digest({k: v for k, v in entry.items() if k != "signature"})
        out.append(entry)
    return out, prev


def follow(events, seq, head):
    """Check that `events` continue a history that ended at (seq, head). Returns the bodies and the new end."""
    bodies = []
    for row in events:
        body = json.loads(row["body_json"])
        need(row["seq"] == body["seq"] == seq + 1 and row["prev"] == head, "history_does_not_continue")
        need(hashlib.sha256((row["prev"] + row["body_json"]).encode()).hexdigest() == row["hash"], "event_changed")
        seq, head = row["seq"], row["hash"]
        bodies.append(body)
    return bodies, seq, head


def answer(home, request):
    log, prev = read_log(home)
    ledger = request.get("ledger_id")
    need(isinstance(ledger, str) and ledger, "bad_ledger_id")
    mine = [e for e in log if e["ledger_id"] == ledger]
    seen = next((e for e in reversed(mine) if "head" in e), None)
    if request["ask"] == "latest":
        need(seen, "unknown_ledger")
        return seen
    # every request first brings the witness up to date; a history that does not fit is refused before anything else
    bodies, seq, head = follow(request["events"], seen["seq"] if seen else 0, seen["head"] if seen else "0" * 64)
    if not seen:
        need(bodies and bodies[0]["event"] == "CREATE" and bodies[0]["ledger_id"] == ledger, "history_must_start_at_creation")
    need((request["seq"], request["head"]) == (seq, head), "history_does_not_reach_the_given_head")
    rejected = set(seen["rejected"]) if seen else set()
    rejected |= {b["proposal"] for b in bodies if b["event"] == "REJECT"}
    entry = {"number": len(log) + 1, "prev": prev, "time": int(time.time()), "ledger_id": ledger, "seq": seq, "head": head,
             "rejected": sorted(rejected), "kind": request["ask"]}
    exams = [e for e in mine if e["kind"] == "exam"]
    allowed = {(e["parent_version"], e["candidate_sha256"]): e for e in exams}
    for b in bodies:  # an exam in the history that this witness never allowed is a bypass
        if b["event"] == "EXAM":
            ticket = allowed.get((b["parent_version"], b["candidate_sha256"]))
            need(ticket and ticket["attempt"] == b["attempt"], "exam_without_ticket")
    if request["ask"] == "exam":
        need(all(HEX.fullmatch(str(request[k])) for k in ("candidate_sha256", "parent_sha256", "approval_sha256")), "bad_request")
        need(type(request["parent_version"]) is int and request["parent_version"] >= 0, "bad_request")
        need((request["parent_version"], request["candidate_sha256"]) not in allowed, "exam_already_opened")
        need(request["approval_sha256"] not in {e["approval_sha256"] for e in exams}, "approval_already_used_for_an_exam")
        entry.update({k: request[k] for k in ("candidate_sha256", "parent_sha256", "approval_sha256", "parent_version")},
                     attempt=1 + sum(e["parent_version"] == request["parent_version"] for e in exams), draw=secrets.token_hex(32))
    elif request["ask"] == "adoption":
        need(HEX.fullmatch(str(request["proposal_sha256"])) and isinstance(request["config_kind"], str) and type(request["parent_version"]) is int, "bad_request")
        for e in mine:
            if e["kind"] == "adoption" and (e["config_kind"], e["parent_version"]) == (request["config_kind"], request["parent_version"]):
                need(e["proposal_sha256"] == request["proposal_sha256"] or e["proposal_sha256"] in rejected, "another_adoption_was_certified")
        entry.update({k: request[k] for k in ("proposal_sha256", "config_kind", "parent_version")})
    else:
        need(request["ask"] == "checkpoint", "bad_request")
    entry = sign(home, entry)
    with open(home / "log.jsonl", "ab") as f:
        f.write(canon(entry) + b"\n"); f.flush(); os.fsync(f.fileno())
    return entry


def check(home, public=None):
    log, prev = read_log(home)
    for e in log:
        body = {k: v for k, v in e.items() if k != "signature"}
        with tempfile.NamedTemporaryFile() as sig:
            sig.write(bytes.fromhex(e["signature"])); sig.flush()
            openssl("-verify", "-pubin", "-inkey", str(public or home / "witness.pub"), "-sigfile", sig.name, message=canon(body))
    count = lambda kind: sum(e["kind"] == kind for e in log)
    return {"ok": True, "entries": len(log), "head": prev, "ledgers": len({e["ledger_id"] for e in log}),
            "exams": count("exam"), "adoptions": count("adoption"), "checkpoints": count("checkpoint")}


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("init", "serve-one", "check"):
        print(__doc__); return 2
    command, home = sys.argv[1], Path(sys.argv[2])
    if command == "init":
        home.mkdir(parents=True, mode=0o700)
        old = os.umask(0o077)
        subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519", "-out", str(home / "witness.key")], check=True, capture_output=True)
        os.umask(old)
        subprocess.run(["openssl", "pkey", "-in", str(home / "witness.key"), "-pubout", "-out", str(home / "witness.pub")], check=True, capture_output=True)
        (home / "log.jsonl").touch()
        print((home / "witness.pub").read_text(), end=""); return 0
    try:
        if command == "check":
            print(json.dumps(check(home))); return 0
        request = json.loads(sys.stdin.buffer.read(64 * 1024 * 1024))
        with open(home / "log.jsonl", "rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            print(json.dumps({"ok": True, "entry": answer(home, request)}))
        return 0
    except Refused as why:
        print(json.dumps({"ok": False, "refused": str(why)})); return 1
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({"ok": False, "refused": f"malformed:{type(exc).__name__}"})); return 1


if __name__ == "__main__":
    raise SystemExit(main())
