#!/usr/bin/env python3
"""Remove one governance defence at a time from a copy and confirm that the remediation tests then fail."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
L, G, S, R, C = (f"governance/{x}.py" for x in ("ledger", "gateway", "signing", "receipt", "checkpoint"))
CONTROLS = [
    ("A", "gateway demands an anchor", G, "if self.ledger.anchor is None:", "if False:"),
    ("A", "consume checks receipt state", L, '            if state != "ISSUED":\n                raise AuthorizationError("receipt_not_consumable"', '            if False:\n                raise AuthorizationError("receipt_not_consumable"'),
    ("A", "cross-process lock", L, "fcntl.flock(f, fcntl.LOCK_EX)", "pass"),
    ("A", "receipt bound to ledger", R, 'if expected_ledger_id is not None and receipt["ledger_id"] != expected_ledger_id:', "if False:"),
    ("A", "log and database must agree", L, "return logged if logged is not None and row is not None and row[0] == logged else \"INCONSISTENT\"", "return row[0] if row else logged"),
    ("A", "receipt bound to execution", R, 'if expected_execution_id is not None and receipt["execution_id"] != expected_execution_id:', "if False:"),
    ("B", "signature checked", S, "if not signature_ok(rtype, body, signature, k[\"public_key_pem\"]):", "if False:"),
    ("B", "old algorithm refused", R, 'if receipt.get("signature_alg") != SIGNATURE_ALG or receipt.get("receipt_version") != RECEIPT_VERSION:', "if False:"),
    ("B", "revoked key refused", S, 'if k["status"] == "REVOKED":', "if False:"),
    ("B", "key role enforced", S, 'if k["role"] != role:', "if False:"),
    ("B", "key operations enforced", S, 'if operation is not None and operation not in k["operations"]:', "if False:"),
    ("C", "ledger compared with checkpoint", L, 'if cp["seq"] >= len(entries):', "if False:"),
    ("C", "head compared with checkpoint", L, 'if cp["head"] != entries[cp["seq"]]["entry_hash"]:', "if False:"),
    ("C", "checkpoint freshness", C, 'if body["ledger_id"] != ledger_id or body["nonce"] != nonce:', "if False:"),
    ("C", "authority only moves forward", C, "if seq != len(hs) or prev != (hs[-1] if hs else ZERO):", "if False:"),
]


def source_hash(root=ROOT):
    return hashlib.sha256(b"".join(p.read_bytes() for d in ("governance", "tests/governance")
                                   for p in sorted((root / d).glob("*.py")))).hexdigest()


def run(c):
    group, name, rel, old, new = c
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        for d in ("governance", "tests", "verification"):
            shutil.copytree(ROOT / d, t / d, ignore=shutil.ignore_patterns("__pycache__", "independent_eval"))
        text = (t / rel).read_text()
        if text.count(old) != 1:
            return {"group": group, "defence": name, "detected": False, "note": "patch did not apply"}
        (t / rel).write_text(text.replace(old, new))
        cls = {"A": ["ReceiptReplay"], "B": ["ReceiptAuthenticity"], "C": ["LedgerTruncation"]}[group]
        p = subprocess.run([sys.executable, "-B", "-m", "unittest", *(f"tests.governance.test_remediation.{x}" for x in cls)],
                           cwd=t, capture_output=True, text=True, timeout=120)
        failed = sorted({x.split()[1] for x in p.stderr.splitlines() if x.startswith(("FAIL:", "ERROR:"))})
        return {"group": group, "defence": name, "detected": bool(failed), "failing_tests": failed}


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        out = list(ex.map(run, CONTROLS))
    for r in out:
        print("ok  " if r["detected"] else "WEAK", r["group"], r["defence"], "->", ", ".join(r.get("failing_tests", [])) or r.get("note", "no test failed"))
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps({"source_sha256": source_hash(), "controls": out, "effective": sum(r["detected"] for r in out), "run": len(out)}, indent=1) + "\n")
    sys.exit(not all(r["detected"] for r in out))
