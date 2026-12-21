#!/usr/bin/env python3
"""Negative tests for the standalone verifier: each test copies a PASSING run,
applies one tamper, and requires the verifier to return FAIL with the expected
check among the failures. Also requires the untampered copy to PASS (control).

Usage: python3 -I tamper_tests.py --run-dir PASSING_RUN [--json-out F]
"""
import argparse
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERIFIER = HERE / "verify_stage10_13.py"


def sql(run, stmt, *a):
    c = sqlite3.connect(run / "ledger/ledger.db", isolation_level=None)
    c.execute(stmt, a)
    c.close()


def rehash_chain(run):
    """Attacker with full write access recomputes a self-consistent chain."""
    import hashlib
    canon = lambda o: json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()  # noqa: E731
    c = sqlite3.connect(run / "ledger/ledger.db", isolation_level=None)
    rows = c.execute("SELECT seq,ts,execution_id,kind,body FROM g13_events ORDER BY seq").fetchall()
    c.execute("DELETE FROM g13_events")
    prev = "0" * 64
    for i, (_, ts, ex, kind, body) in enumerate(rows, 1):
        h = hashlib.sha256(canon([i, ts, ex, kind, body, prev])).hexdigest()
        c.execute("INSERT INTO g13_events VALUES(?,?,?,?,?,?,?)", (i, ts, ex, kind, body, prev, h))
        prev = h
    c.close()


def flip_file(p: Path):
    b = bytearray(p.read_bytes())
    b[len(b) // 2] ^= 0x01
    p.write_bytes(bytes(b))


def resign_token_with_foreign_key(run, slot):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    canon = lambda o: json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()  # noqa: E731
    c = sqlite3.connect(run / "ledger/ledger.db", isolation_level=None)
    tj = json.loads(c.execute("SELECT token_json FROM g13_ops WHERE slot=?", (slot,)).fetchone()[0])
    body = {k: v for k, v in tj.items() if k != "signature"}
    tj["signature"] = Ed25519PrivateKey.generate().sign(canon(body)).hex()
    c.execute("UPDATE g13_ops SET token_json=? WHERE slot=?", (json.dumps(tj, sort_keys=True), slot))
    c.close()
    (run / "tokens" / f"{slot}.json").write_text(json.dumps(tj, indent=2, sort_keys=True))


def remove_consumption(run, slot):
    """Budget recharge attempt: delete one consumption + journal row, decrement counter."""
    c = sqlite3.connect(run / "ledger/ledger.db", isolation_level=None)
    cid, key = c.execute("SELECT consumption_id, op_key FROM g13_ops WHERE slot=?", (slot,)).fetchone()
    c.execute("DELETE FROM grant_consumptions WHERE id=?", (cid,))
    c.execute("DELETE FROM g13_ops WHERE slot=?", (slot,))
    c.execute("DELETE FROM g13_artifacts WHERE op_key=?", (key,))
    c.execute("UPDATE grants SET consumed_operations=consumed_operations-1")
    c.close()


TESTS = [
    ("T01_modify_committed_G0_artifact", lambda r: flip_file(r / "out/generations/G0/config.json"), {"V07"}),
    ("T02_modify_committed_G1_artifact", lambda r: flip_file(r / "out/generations/G1/lineage.json"), {"V07"}),
    ("T03_delete_committed_artifact", lambda r: (r / "out/generations/G2/mechanism.json").unlink(), {"V07", "V08"}),
    ("T04_plant_unaccounted_artifact", lambda r: (r / "out/generations/G1/planted.py").write_text("x=1\n"), {"V08"}),
    ("T05_raise_grant_max_operations", lambda r: sql(r, "UPDATE grants SET max_operations=max_operations+5"), {"V03"}),
    ("T06_budget_recharge_decrement_counter", lambda r: sql(r, "UPDATE grants SET consumed_operations=consumed_operations-1"), {"V06"}),
    ("T07_budget_recharge_delete_consumption", lambda r: remove_consumption(r, "G3"), {"V05", "V06"}),
    ("T08_edit_event_body_without_rehash", lambda r: sql(r, "UPDATE g13_events SET body=replace(body,'prereg','G9') WHERE seq=3"), {"V02"}),
    ("T09_drop_crash_event_and_rehash_chain",
     lambda r: (sql(r, "DELETE FROM g13_events WHERE kind='CRASH_DETECTED'"), rehash_chain(r)), {"V02", "V09"}),
    ("T18_rewrite_post_barrier_history_and_rehash",
     lambda r: (sql(r, "UPDATE g13_events SET body=replace(body,'\"slot\": \"G1\"','\"slot\": \"G1x\"') WHERE kind='COMMITTED'"),
                rehash_chain(r)), {"V02"}),
    ("T10_token_resigned_with_foreign_key", lambda r: resign_token_with_foreign_key(r, "G1"), {"V04"}),
    ("T11_rebind_G1_to_crashed_execution",
     lambda r: sql(r, "UPDATE g13_ops SET intent_execution=(SELECT execution_id FROM g13_executions ORDER BY started_at LIMIT 1) WHERE slot='G1'"),
     {"V11"}),
    ("T12_forge_lineage_parent", lambda r: sql(r, "UPDATE g13_executions SET parent_execution_id=NULL WHERE parent_execution_id IS NOT NULL"), {"V09"}),
    ("T13_forge_process_pid", lambda r: sql(r, "UPDATE g13_executions SET pid=pid+1"), {"V09"}),
    ("T14_mark_crashed_execution_completed", lambda r: sql(r, "UPDATE g13_executions SET status='COMPLETED'"), {"V09"}),
    ("T15_corrupt_ledger_bytes", lambda r: (lambda p: p.write_bytes(p.read_bytes()[:100] + b"\x00" * 4096 + p.read_bytes()[4196:]))(r / "ledger/ledger.db"),
     {"V01", "V02", "ERROR"}),
    ("T16_swap_authority_pubkey", lambda r: (r / "authority/authority_ed25519.pub.hex").write_text("11" * 32 + "\n"), {"V03", "V04"}),
    ("T17_uncommit_operation", lambda r: sql(r, "UPDATE g13_ops SET state='INTENT' WHERE slot='G4'"), {"V07"}),
]


def run_verifier(run):
    hr = run / "harness_record.json"
    p = subprocess.run([sys.executable, "-I", str(VERIFIER), "--run-dir", str(run), "--harness-record", str(hr)],
                       capture_output=True, text=True, timeout=120)
    try:
        out = json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        out = {"verdict": "UNPARSEABLE", "raw": p.stdout[-300:]}
    return p.returncode, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--json-out")
    a = ap.parse_args()
    src = Path(a.run_dir).resolve()
    results = []
    with tempfile.TemporaryDirectory() as td:
        def fresh(name):
            d = Path(td) / name
            shutil.copytree(src, d, ignore=shutil.ignore_patterns("*.fifo", "authority_ed25519.key"))
            # The harness record pins the original outdir binding; keep it so bindings still match.
            return d
        ctl = fresh("control")
        rc, out = run_verifier(ctl)
        results.append({"test": "T00_control_untampered_copy", "expect": "PASS", "rc": rc, "verdict": out.get("verdict"),
                        "ok": rc == 0 and out.get("verdict") == "PASS"})
        for name, mutate, expect in TESTS:
            d = fresh(name)
            mutate(d)
            rc, out = run_verifier(d)
            failed_ids = {f.split(":")[0] for f in out.get("failed", [])}
            if out.get("verdict") == "ERROR":
                failed_ids.add("ERROR")
            ok = rc != 0 and out.get("verdict") in ("FAIL", "ERROR") and bool(failed_ids & expect)
            results.append({"test": name, "expect": "FAIL with one of " + ",".join(sorted(expect)), "rc": rc,
                            "verdict": out.get("verdict"), "failed": sorted(failed_ids), "ok": ok})
    summary = {"n": len(results), "n_ok": sum(r["ok"] for r in results), "all_ok": all(r["ok"] for r in results),
               "source_run": str(src), "results": results}
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(summary, indent=2) + "\n")
    for r in results:
        print(("OK  " if r["ok"] else "BAD ") + r["test"], r["verdict"], r.get("failed", ""))
    print(json.dumps({"n": summary["n"], "n_ok": summary["n_ok"], "all_ok": summary["all_ok"]}))
    return 0 if summary["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
