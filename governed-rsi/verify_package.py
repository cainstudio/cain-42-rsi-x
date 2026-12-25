#!/usr/bin/env python3
"""Check this evidence package yourself. Needs Python 3.10 or newer, git and openssl 3. No account, no network, no engine.

    python3 -I -B governed-rsi/verify_package.py

1. Every file has the hash in SHA256SUMS, and no file is missing or extra.
2. The receipt verifier accepts one complete, honest fixture and gives the expected answer for each changed or incomplete copy of it.

What this does not show: that any experiment is right, that the hashes themselves were not replaced (compare the digest printed at the end with one you
got from somewhere else), or that approver and witness were separate. The fixture comes from a toy program, and its keys were destroyed.
"""
import copy, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GOOD = HERE / "fixtures/good"
sha = lambda b: hashlib.sha256(b).hexdigest()
canon = lambda x: json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def put(x, path, value):
    x = copy.deepcopy(x); at = x
    for k in path[:-1]: at = at[k]
    at[path[-1]] = value(at[path[-1]]) if callable(value) else value; return x


def rehash(r):
    body = {k: v for k, v in r.items() if k != "receipt_hash"}; return {**body, "receipt_hash": sha(canon(body))}


def hashes():
    listed = dict(reversed(l.split("  ", 1)) for l in (HERE / "SHA256SUMS").read_text().splitlines())
    there = {p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file() and "__pycache__" not in p.parts} - {"SHA256SUMS"}
    bad = [n for n in listed if n not in there or sha((HERE / n).read_bytes()) != listed[n]] + sorted(there - set(listed))
    print(f"files: {len(listed)} listed, {len(bad)} wrong, missing or extra {bad[:5] or ''}"); return not bad


def cases():
    r, e, t, p, tok = (json.loads((GOOD / f"{n}.json").read_text()) for n in ("receipt", "export", "trust", "protocol", "token"))
    log = [json.loads(l) for l in (GOOD / "witness_log.jsonl").read_text().splitlines()]; flip = lambda s: ("0" if s[0] != "0" else "1") + s[1:]
    R, E, T, P, W = "receipt", "export", "trust", "protocol", "witness_log"
    return [("complete and honest", {}, "PASS"),
            ("receipt: number of task runs changed", {R: put(r, ["execution_accounting", "task_runs"], 2)}, "FAIL"),
            ("the same, with a new receipt hash", {R: rehash(put(r, ["execution_accounting", "task_runs"], 2))}, "FAIL"),
            ("receipt names another commit, new hash", {R: rehash(put(r, ["provenance", "binding", "commit_sha"], flip))}, "FAIL"),
            ("a success message instead of a receipt", {R: {"ok": True, "result": "PASS"}}, "FAIL"),
            ("approval: signature forged", {E: put(e, ["tokens", 0, "signature", "signature_hex"], flip)}, "FAIL"),
            ("approval: compute limit raised after signing", {E: put(e, ["tokens", 0, "binding", "compute_ceiling", "max_task_runs"], 9999)}, "FAIL"),
            ("approver's key revoked", {T: put(t, ["approvers", 0, "status"], "revoked")}, "FAIL"),
            ("approver not trusted", {T: {**t, "approvers": []}}, "FAIL"),
            ("protocol changed after the approval", {P: {**p, "question": "Another question?"}}, "FAIL"),
            ("ledger cut after the start", {E: {**e, "events": e["events"][:-1], "head": e["events"][-2]["hash"]}}, "FAIL"),
            ("ledger event changed", {E: put(e, ["events", 1, "body_json"], lambda s: s.replace("fixture-1", "fixture-2"))}, "FAIL"),
            ("written file changed", {"files": "changed"}, "FAIL"),
            ("witness signature forged", {W: put(log, [-1, "signature"], flip)}, "FAIL"),
            ("witness has not seen the end", {W: log[:-1]}, "INDETERMINATE"),
            ("no witness log", {W: None}, "INDETERMINATE"),
            ("no ledger", {E: None}, "INDETERMINATE"),
            ("no repository", {"repo": None}, "INDETERMINATE"),
            ("no trust file", {T: None}, "INDETERMINATE"),
            ("the used approval, offered again", {"token": tok}, "FAIL")]


def run(tmp, n, change):
    args = {"trust": GOOD / "trust.json", "repo": tmp / "repo", "protocol": GOOD / "protocol.json", "export": GOOD / "export.json", "files": GOOD / "files", "log": GOOD / "output.txt", "witness_log": GOOD / "witness_log.jsonl"}
    what, main = "receipt", GOOD / "receipt.json"
    for k, v in change.items():
        if k == "files": args[k] = tmp / "changed"; shutil.copytree(GOOD / "files", args[k]); next(args[k].iterdir()).write_text("better result\n"); continue
        f = None
        if v is not None: f = tmp / f"{n}-{k}"; f.write_text("".join(json.dumps(x) + "\n" for x in v) if k == "witness_log" else json.dumps(v))
        if k == "receipt": main = f
        elif k == "token": what, main = "token", f; args = {a: args[a] for a in ("trust", "repo", "protocol", "export")}
        else: args[k] = f
    line = [sys.executable, "-I", "-B", HERE / "verifier/campaign_receipt_verifier.py", what, main]
    for k, v in args.items():
        if v is not None: line += ["--" + k.replace("_", "-"), v]
    out = subprocess.run(list(map(str, line)), cwd=tmp, capture_output=True, text=True); return out.returncode, json.loads(out.stdout)


def main():
    good = hashes(); clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); subprocess.run(["git", "clone", "-q", str(GOOD / "repo.bundle"), str(d / "repo")], check=True, env=clean, capture_output=True)
        for n, (name, change, want) in enumerate(cases(), 1):
            code, out = run(d, n, change); right = out["result"] == want and code == {"PASS": 0, "FAIL": 1, "INDETERMINATE": 2}[want]; good &= right
            why = out.get("why") or "; ".join(out.get("missing") or []); print(f"{'ok ' if right else 'BAD'} {n:2} {name}: {out['result']}{f' ({why})' if why else ''}")
    print("SHA-256 of SHA256SUMS:", sha((HERE / "SHA256SUMS").read_bytes())); print("RESULT:", "as documented" if good else "NOT as documented"); return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
