#!/usr/bin/env python3
"""Tamper tests AGAINST the Stage 10.14 verifier (verify14.py).

  python3 -I tamper14.py --complete RUN_DIR --quarantine RUN_DIR --failclosed RUN_DIR \
        --trusted-keys TRUSTED_KEYS.json --out RESULTS.json

Copies exported runs to a scratch dir, applies one tamper per test, runs verify14.py
as a separate process, and requires the expected verdict AND that the expected
check(s) are among the failures (so a test cannot pass for an unrelated reason).

Class i  (honest keys): attacker edits evidence but holds no signing key.
Class ii (supervisor key COMPROMISED): attacker also rewrites the event chain, the
         anchors and the harness record, re-seals with their own key, and that key is
         placed in the trusted-key file. Detection must then come from the semantic
         checks (authority-signed grant/tokens, accounting, lineage, recovery rules).
Like verify14.py this imports nothing from the CAIN-42 runtime; the attacker logic
(re-chaining, re-sealing) is written here independently.
"""
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

HERE = Path(__file__).resolve().parent
VERIFY = HERE / "verify14.py"
GENESIS = "0" * 64


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def h(b):
    return hashlib.sha256(b).hexdigest()


def tree(root):
    root = Path(root)
    return {str(p.relative_to(root)): h(p.read_bytes()) for p in sorted(root.rglob("*")) if p.is_file()} if root.exists() else {}


class Rogue:
    def __init__(self):
        self.sk = Ed25519PrivateKey.generate()
        self.pub = self.sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        self.fpr = h(self.pub)[:16]

    def sign(self, body):
        body = {k: v for k, v in body.items() if k != "signature"}
        body["issuer_fpr"] = self.fpr
        return {**body, "signature": self.sk.sign(canon(body)).hex()}


def sql(run, *stmts):
    c = sqlite3.connect(str(run / "ledger/ledger.db"), isolation_level=None)
    for st in stmts:
        if isinstance(st, tuple):
            c.execute(*st)
        else:
            c.execute(st)
    c.close()


def rechain(run):
    """Attacker recomputes every event hash, rewrites anchors at the same positions and
    the harness record's final head."""
    c = sqlite3.connect(str(run / "ledger/ledger.db"), isolation_level=None)
    rows = c.execute("SELECT seq,ts,execution_id,kind,body FROM g14_events ORDER BY seq").fetchall()
    c.execute("BEGIN")
    c.execute("DELETE FROM g14_events")
    prev, hashes = GENESIS, []
    for i, (seq, ts, ex, kind, body) in enumerate(rows, 1):
        hh = h(canon([i, ts, ex, kind, body, prev]))
        c.execute("INSERT INTO g14_events(seq,ts,execution_id,kind,body,prev_hash,hash) VALUES(?,?,?,?,?,?,?)", (i, ts, ex, kind, body, prev, hh))
        prev = hh
        hashes.append(hh)
    consumed = c.execute("SELECT consumed_operations FROM grants").fetchone()[0]
    c.execute("COMMIT")
    c.execute("VACUUM")
    c.close()
    anchors = [json.loads(l) for l in (run / "anchors/anchors.jsonl").read_text().splitlines() if l.strip()]
    for a in anchors:
        a["n_events"] = min(a["n_events"], len(hashes))
        a["chain_head"] = hashes[a["n_events"] - 1]
        a["consumed"] = min(a["consumed"], consumed)
    anchors[-1]["n_events"], anchors[-1]["chain_head"] = len(hashes), hashes[-1]
    (run / "anchors/anchors.jsonl").write_text("".join(json.dumps(a, sort_keys=True) + "\n" for a in anchors))
    hr = json.loads((run / "harness_record.json").read_text())
    hr["final_chain_head"] = hashes[-1]
    hr["final_consumed"] = consumed
    (run / "harness_record.json").write_text(json.dumps(hr, indent=2, sort_keys=True) + "\n")


def reseal(run, rogue, tk_path):
    seal = json.loads((run / "seal.json").read_text())
    seal.update({"ledger_sha256": h((run / "ledger/ledger.db").read_bytes()),
                 "anchors_sha256": h((run / "anchors/anchors.jsonl").read_bytes()),
                 "harness_record_sha256": h((run / "harness_record.json").read_bytes()),
                 "out_manifest_root": h(canon(sorted(tree(run / "out").items()))),
                 "quarantine_manifest_root": h(canon(sorted(tree(run / "quarantine").items())))})
    (run / "seal.json").write_text(json.dumps(rogue.sign(seal), indent=2, sort_keys=True) + "\n")
    (run / "public/supervisor_ed25519.pub.hex").write_text(rogue.pub.hex() + "\n")
    tk = json.loads(tk_path.read_text())
    tk[json.loads((run / "harness_record.json").read_text())["run_id"]]["supervisor"] = rogue.fpr
    tk_path.write_text(json.dumps(tk, indent=2, sort_keys=True) + "\n")


def compromise(run, tk, rogue):
    rechain(run)
    reseal(run, rogue, tk)


def first_file(run, prefix):
    return sorted(p for p in (run / "out").rglob("*") if p.is_file() and str(p.relative_to(run / "out")).startswith(prefix))[0]


# each: (id, class, base, description, mutate(run, tk, rogue), expected verdict, required failing checks)
def T(run, tk, rogue):  # noqa: N802  (placeholder for no-op)
    pass


def t01(r, tk, ro): f = first_file(r, "generations/G1/"); f.write_bytes(f.read_bytes() + b" ")
def t02(r, tk, ro): first_file(r, "generations/G2/").unlink()
def t03(r, tk, ro): (r / "out/generations/G3/planted.json").write_text("{}")
def t04(r, tk, ro): sql(r, "UPDATE g14_artifacts SET sha256='" + "0" * 64 + "' WHERE rowid=(SELECT MIN(rowid) FROM g14_artifacts)")
def t05(r, tk, ro):
    hr = json.loads((r / "harness_record.json").read_text()); hr["executions"][0]["child_pid"] += 1
    (r / "harness_record.json").write_text(json.dumps(hr, indent=2, sort_keys=True) + "\n")
def t06(r, tk, ro):  # anchor log truncated to its first entry (hides everything after grant registration)
    lines = (r / "anchors/anchors.jsonl").read_text().splitlines(); (r / "anchors/anchors.jsonl").write_text(lines[0] + "\n")
def t07(r, tk, ro):
    s = json.loads((r / "seal.json").read_text()); s["signature"] = ("1" if s["signature"][0] != "1" else "2") + s["signature"][1:]
    (r / "seal.json").write_text(json.dumps(s))
def t08(r, tk, ro):  # rogue re-seal, trusted-key file NOT updated
    rechain(r)
    seal = json.loads((r / "seal.json").read_text())
    (r / "seal.json").write_text(json.dumps(ro.sign(seal)))
    (r / "public/supervisor_ed25519.pub.hex").write_text(ro.pub.hex() + "\n")
def t09(r, tk, ro):
    sql(r, "DELETE FROM g14_events WHERE kind='CRASH_DETECTED'"); compromise(r, tk, ro)
def t10(r, tk, ro):
    sql(r, ("INSERT INTO grant_consumptions(grant_id,auth_id,operation,target_state,experiment_id,generation,consumed_at_utc_epoch,consumer) "
            "SELECT grant_id,'fabricated',operation,target_state,experiment_id,generation,consumed_at_utc_epoch,consumer FROM grant_consumptions WHERE id=3",),
        "UPDATE grants SET consumed_operations=consumed_operations+1"); compromise(r, tk, ro)
def t11(r, tk, ro): sql(r, "UPDATE grants SET max_operations=100"); compromise(r, tk, ro)
def t12(r, tk, ro):
    c = sqlite3.connect(str(r / "ledger/ledger.db")); tj = c.execute("SELECT token_json FROM g14_ops WHERE slot='G2'").fetchone()[0]; c.close()
    t = json.loads(tj); t["generation"] = 9
    sql(r, ("UPDATE g14_ops SET token_json=? WHERE slot='G2'", (json.dumps(t, sort_keys=True),))); compromise(r, tk, ro)
def t13(r, tk, ro): sql(r, "UPDATE g14_ops SET disposition='COMPLETED_FROM_DISK' WHERE slot='G3'"); compromise(r, tk, ro)
def t14(r, tk, ro):
    sql(r, "UPDATE g14_executions SET uid=(SELECT uid FROM g14_executions ORDER BY started_at LIMIT 1) "
           "WHERE execution_id=(SELECT execution_id FROM g14_executions ORDER BY started_at DESC LIMIT 1)"); compromise(r, tk, ro)
def t15(r, tk, ro):
    f = r / "out/generations/G2/lineage.json"; d = json.loads(f.read_text()); d["parent_generation"] = 0
    b = (json.dumps(d, indent=2, ensure_ascii=False) + "\n").encode(); f.write_bytes(b)
    c = sqlite3.connect(str(r / "ledger/ledger.db"), isolation_level=None)
    key = c.execute("SELECT op_key FROM g14_ops WHERE slot='G2'").fetchone()[0]
    c.execute("UPDATE g14_artifacts SET sha256=?, size=? WHERE op_key=? AND rel_path='generations/G2/lineage.json'", (h(b), len(b), key))
    arts = sorted([list(a) for a in c.execute("SELECT rel_path,sha256,size FROM g14_artifacts WHERE op_key=? ORDER BY rel_path", (key,))])
    msha = h(canon(arts))
    auth = c.execute("SELECT auth_id FROM g14_ops WHERE slot='G2'").fetchone()[0]
    c.execute("UPDATE g14_ops SET manifest_sha256=? WHERE slot='G2'", (msha,))
    for seq, body in c.execute("SELECT seq, body FROM g14_events WHERE kind='AUTH_CONSUMED'").fetchall():
        bd = json.loads(body)
        if bd["auth_id"] == auth:
            bd["manifest_sha256"] = msha
            c.execute("UPDATE g14_events SET body=? WHERE seq=?", (json.dumps(bd, sort_keys=True), seq))
    c.close(); compromise(r, tk, ro)
def t16(r, tk, ro):
    f = sorted(p for p in (r / "quarantine").rglob("*") if p.is_file())[0]; f.write_bytes(f.read_bytes() + b"x"); compromise(r, tk, ro)
def t17(r, tk, ro):
    hr = json.loads((r / "harness_record.json").read_text()); hr["expected"] = {"outcome": "COMPLETE", "consumed": hr["expected"]["consumed"]}
    (r / "harness_record.json").write_text(json.dumps(hr, indent=2, sort_keys=True) + "\n"); compromise(r, tk, ro)
def t18(r, tk, ro):  # quarantined op re-presented as committed: delete quarantine evidence
    sql(r, "DELETE FROM g14_quarantine_files", "DELETE FROM g14_quarantine")
    shutil.rmtree(r / "quarantine"); (r / "quarantine").mkdir(); compromise(r, tk, ro)
def t19(r, tk, ro): compromise(r, tk, ro)  # control: compromised key, no semantic change -> PASS


TESTS = [
    ("T00", "-", "complete", "control: unmodified", T, "PASS", []),
    ("T01", "i", "complete", "output file modified", t01, "FAIL", ["V01", "V07"]),
    ("T02", "i", "complete", "output file deleted", t02, "FAIL", ["V01", "V07"]),
    ("T03", "i", "complete", "unaccounted file planted", t03, "FAIL", ["V01", "V07"]),
    ("T04", "i", "complete", "ledger artifact hash edited", t04, "FAIL", ["V01", "V07"]),
    ("T05", "i", "complete", "harness record pid edited", t05, "FAIL", ["V01", "V09"]),
    ("T06", "i", "complete", "anchor log truncated to first entry", t06, "FAIL", ["V01", "V02"]),
    ("T07", "i", "complete", "seal signature corrupted", t07, "FAIL", ["V01"]),
    ("T08", "i", "complete", "rogue key re-seal, trusted keys unchanged", t08, "FAIL", ["V01"]),
    ("T09", "ii", "complete", "CRASH_DETECTED deleted, chain rehashed", t09, "FAIL", ["V09"]),
    ("T10", "ii", "complete", "fabricated extra consumption", t10, "FAIL", ["V05"]),
    ("T11", "ii", "complete", "grant budget inflated in ledger row", t11, "FAIL", ["V03"]),
    ("T12", "ii", "complete", "journaled token field altered", t12, "FAIL", ["V04"]),
    ("T13", "ii", "complete", "fake COMPLETED_FROM_DISK disposition", t13, "FAIL", ["V10"]),
    ("T14", "ii", "complete", "execution UID duplicated", t14, "FAIL", ["V09"]),
    ("T15", "ii", "complete", "generation lineage rewritten with consistent hashes", t15, "FAIL", ["V09"]),
    ("T16", "ii", "quarantine", "quarantined file modified", t16, "FAIL", ["V08"]),
    ("T17", "ii", "failclosed", "fail-closed run reported as COMPLETE", t17, "FAIL", ["V11"]),
    ("T18", "ii", "quarantine", "quarantine evidence deleted", t18, "FAIL", ["V05"]),
    ("T19", "ii", "complete", "control: compromised key, no semantic change", t19, "PASS", []),
]


def main(argv):
    a = dict(zip(argv[1::2], argv[2::2]))
    bases = {"complete": Path(a["--complete"]), "quarantine": Path(a["--quarantine"]), "failclosed": Path(a["--failclosed"])}
    tk_src = Path(a["--trusted-keys"])
    results = []
    with tempfile.TemporaryDirectory(prefix="tamper14_") as td:
        for tid, cls, base, desc, fn, want, must in TESTS:
            run = Path(td) / tid / bases[base].name
            shutil.copytree(bases[base], run)
            tk = Path(td) / tid / "TRUSTED_KEYS.json"
            shutil.copy(tk_src, tk)
            fn(run, tk, Rogue())
            p = subprocess.run([sys.executable, "-I", str(VERIFY), str(run), "--trusted-keys", str(tk)], capture_output=True, text=True, timeout=300)
            try:
                rep = json.loads(p.stdout)
            except ValueError:
                rep = {"verdict": "UNPARSEABLE", "failed_checks": [], "stderr": p.stderr[-500:]}
            ok = rep["verdict"] == want and set(must) <= set(rep["failed_checks"])
            results.append({"id": tid, "class": cls, "base": base, "tamper": desc, "expected": want, "must_fail": must,
                            "verdict": rep["verdict"], "failed_checks": rep["failed_checks"], "pass": ok})
            print(f"{tid} {'PASS' if ok else 'FAIL'} [{cls}] {desc}: verdict={rep['verdict']} failed={rep['failed_checks']}", flush=True)
    out = {"suite": "verifier_tamper", "passed": sum(r["pass"] for r in results), "total": len(results), "results": results,
           "bases": {k: str(v) for k, v in bases.items()}}
    Path(a["--out"]).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(f"TAMPER {out['passed']}/{out['total']}")
    return 0 if out["passed"] == out["total"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
