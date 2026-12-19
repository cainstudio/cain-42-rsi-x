#!/usr/bin/env python3
"""Tamper-detection test for RSI-X evidence package.

It copies the package to /tmp, tampers with a result, and asserts the offline verifier fails.
Also checks that checksum mismatch is detected.
"""
from __future__ import annotations
import argparse, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    return r.returncode, r.stdout + r.stderr

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)/"RSI-X"
        shutil.copytree(root, work, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        # baseline should pass
        rc, out = run([sys.executable, "verification/offline_verifier.py", "--root", str(work)], cwd=work)
        baseline = json.loads(out) if out.strip().startswith('{') else {"ok": rc==0, "raw": out[-500:]}
        if not baseline.get("ok"):
            print(json.dumps({"ok":False,"stage":"baseline","detail":baseline}, indent=2))
            return 1

        # tamper 1: change a number in summary without updating checksum
        summary = json.loads((work/"reports/summary.json").read_text())
        summary["g5_mean"] = summary["g5_mean"] + 0.12345
        (work/"reports/summary.json").write_text(json.dumps(summary, indent=2))
        rc1, out1 = run([sys.executable, "verification/offline_verifier.py", "--root", str(work)], cwd=work)
        t1 = json.loads(out1) if out1.strip().startswith('{') else {"ok": rc1==0}
        detected1 = (rc1 != 0) and (not t1.get("ok"))

        # tamper 2: change lineage
        shutil.copytree(root, work2:=Path(td)/"RSI-X2", ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        lin = json.loads((work2/"generations/G3/lineage.json").read_text())
        lin["inherited_mechanism"] = "TAMPERED"
        (work2/"generations/G3/lineage.json").write_text(json.dumps(lin, indent=2))
        # update checksum for that file to simulate subtle tamper? no - leave checksum stale to detect
        rc2, out2 = run([sys.executable, "verification/offline_verifier.py", "--root", str(work2)], cwd=work2)
        t2 = json.loads(out2) if out2.strip().startswith('{') else {"ok": rc2==0}
        detected2 = (rc2 != 0) and (not t2.get("ok"))

        # tamper 3: delete invention file
        shutil.copytree(root, work3:=Path(td)/"RSI-X3", ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        cands = list((work3/"inventions/candidates").glob("*.json"))
        if cands: cands[0].unlink()
        rc3, out3 = run([sys.executable, "verification/offline_verifier.py", "--root", str(work3)], cwd=work3)
        t3 = json.loads(out3) if out3.strip().startswith('{') else {"ok": rc3==0}
        detected3 = (rc3 != 0) and (not t3.get("ok"))

        ok = detected1 and detected2 and detected3
        print(json.dumps({"ok": ok, "baseline_ok": baseline.get("ok"),
                          "tamper_summary_detected": detected1,
                          "tamper_lineage_detected": detected2,
                          "tamper_missing_invention_detected": detected3}, indent=2))
        return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
