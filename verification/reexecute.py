#!/usr/bin/env python3
"""Run both RSI-X campaigns again and compare every file they write with the published one, byte for byte.

A consistent forgery (changed lineage or statistics, checksums regenerated) passes any test that only reads files.
It fails here, because the numbers have to come out of the code.

Two code versions produced the published record:
  G0-G5   four grammar templates, no `compose_hybrid` operator (published 18 December 2026)
  G6-G10  the code as it is in this repository now
The first is recreated below by removing exactly those later additions. The code of today, run on G0-G5, gives a different
second-order figure (+0.0425 instead of the published +0.0098); both come from 10 episodes and neither establishes RSI.

What this does not show: that the tasks matter outside this synthetic setting, or that nobody changed the code itself.
For the second, compare the commit or the manifest digest with one you got from somewhere else (verify_release.py).
Needs Python 3.12 or newer: older versions add floats differently. Standard library only, about 25 seconds.
"""
import argparse, contextlib, io, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ADDED_TEMPLATES = ("ucb_tuned", "greedy_then_ucb")
IGNORE = {"README.md"}                      # run_rsix.py writes a stub over the front page
VOLATILE = {"reports/summary.json": "generated_at"}
OUTPUTS = ("generations", "results", "inventions", "reports", "experiments")


def child(part, root):
    sys.dont_write_bytecode = True
    os.chdir(root); sys.path.insert(0, root)
    with contextlib.redirect_stdout(io.StringIO()):
        if part == "G0-G5":
            import improver.invention_engine.invent as V, improver.self_modification.self_modify as S
            for name in ADDED_TEMPLATES: del V.GRAMMAR[name]
            del S.DEFAULT_POLICY["operator_weights"]["compose_hybrid"]
            import copy, run_rsix as R
            R.baseline_policy = lambda: {**copy.deepcopy(S.DEFAULT_POLICY), "id": "policy_g0"}
            R.run_all(Path(root))
        else:
            import run_campaign2 as C
            C.main(Path(root))


def snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for d in OUTPUTS for p in (Path(root) / d).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}


def norm(name, raw):
    if name in VOLATILE:
        obj = json.loads(raw); obj.pop(VOLATILE[name], None); return json.dumps(obj, sort_keys=True)
    return raw


def written_by(part, root, work):
    """Run in a copy whose old outputs are marked, so a file the run never writes is not counted as reproduced."""
    copy = Path(work) / part; shutil.copytree(root, copy, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    old = {p: p.stat().st_mtime_ns for d in OUTPUTS for p in (copy / d).rglob("*") if p.is_file()}
    for p in old: os.utime(p, ns=(1, 1))
    return copy, subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "--child", part, "--root", str(copy)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)


def reexecute(root):
    root = Path(root).resolve(); report = dict(ok=False, errors=[], reproduced={})
    if sys.version_info < (3, 12):
        report["errors"].append("NOT RUN: Python 3.12 or newer is needed"); return report
    published = snapshot(root)
    with tempfile.TemporaryDirectory() as work:
        runs = [(part, *written_by(part, root, work)) for part in ("G0-G5", "G6-G10")]
        for part, copy, proc in runs:
            err = proc.communicate(timeout=600)[1]
            if proc.returncode: report["errors"].append(f"{part}: run failed: {err.strip().splitlines()[-1] if err.strip() else proc.returncode}"); continue
            new = {n: b for n, b in snapshot(copy).items() if (copy / n).stat().st_mtime_ns != 1}
            bad = sorted(n for n, b in new.items() if n not in published or norm(n, b) != norm(n, published[n]))
            report["reproduced"][part] = dict(files_written=len(new), identical=len(new) - len(bad))
            report["errors"] += [f"{part}: {n} differs from what the code produces" for n in bad]
            need = [f"generations/G{g}/lineage.json" for g in (range(6) if part == "G0-G5" else range(6, 11))]
            report["errors"] += [f"{part}: run did not produce {n}" for n in need if n not in new]
    report["ok"] = not report["errors"]
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default="."); ap.add_argument("--child", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.child: child(a.child, a.root); sys.exit(0)
    out = reexecute(a.root); print(json.dumps(out, indent=2)); sys.exit(not out["ok"])
