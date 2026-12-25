#!/usr/bin/env python3
"""Run both RSI-X campaigns again and compare every file they write with the published one, byte for byte.

A consistent forgery (changed lineage or statistics, checksums regenerated) passes any test that only reads files.
It fails here, because the numbers have to come out of the code.

Two code versions produced the published record, and each is run unmodified:
  G0-G5   verification/first_campaign_code, whose files match the hashes published on 19 December 2026
  G6-G10  the code in this repository now, starting from the G5 that the first run just produced
Every published output is deleted from the working copy first. Today's code run on G0-G5 gives a different second-order
figure (+0.0425 instead of the published +0.0098); neither supports RSI.

Files that neither campaign writes are not reproduced here. They are counted under "not_regenerated" and listed with the
reason in verification/NOT_REGENERATED.md.

What this does not show: that the tasks matter outside this synthetic setting, or that nobody changed the code itself.
For the second, compare the commit or the manifest digest with one you got from somewhere else (verify_release.py).
Needs Python 3.12 or newer: older versions add floats differently. Standard library only, about 25 seconds.
"""
import argparse, collections, contextlib, hashlib, io, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

FIRST = Path("verification/first_campaign_code")
FIRST_SUMS = Path("experiments/baseline_snapshot/SHA256SUMS.txt")
IGNORE = {"README.md"}                      # run_rsix.py writes a stub over the front page
VOLATILE = {"reports/summary.json": "generated_at"}
OUTPUTS = ("generations", "results", "inventions", "reports", "experiments")


def child(part, root):
    if Path(root).resolve() != Path(__file__).resolve().parents[1]:        # it may calculate without an approval, so never for another folder
        sys.exit("a part of the replay runs only in the copy that this file belongs to")
    sys.dont_write_bytecode = True
    os.chdir(root); sys.path.append(root)          # last: a file there must not replace a standard module
    with contextlib.redirect_stdout(io.StringIO()):
        if part == "G0-G5":
            import run_rsix as R; R.run_all(Path(root))
        else:
            import run_campaign2 as C; C.main(Path(root))


def snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for d in OUTPUTS for p in (Path(root) / d).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}


def norm(name, raw):
    if name in VOLATILE:
        obj = json.loads(raw); obj.pop(VOLATILE[name], None); return json.dumps(obj, sort_keys=True)
    return raw


def first_code(root):
    """The first campaign's files, refused unless each one has the hash published with that campaign."""
    want = {n: h for h, n in (l.split(None, 1) for l in (root / FIRST_SUMS).read_text().splitlines() if l.strip())
            if n == "run_rsix.py" or n.startswith("improver/")}
    return want, [n for n, h in want.items() if not (root / FIRST / n).is_file()
                  or hashlib.sha256((root / FIRST / n).read_bytes()).hexdigest() != h]


def use_code(copy, source):
    shutil.rmtree(copy / "improver"); (copy / "run_rsix.py").unlink()
    shutil.copytree(source / "improver", copy / "improver", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(source / "run_rsix.py", copy / "run_rsix.py")


def reexecute(root):
    root = Path(root).resolve(); report = dict(ok=False, errors=[], reproduced={}, not_regenerated={})
    if sys.version_info < (3, 12):
        report["errors"].append("NOT RUN: Python 3.12 or newer is needed"); return report
    published = snapshot(root); want, bad = first_code(root)
    if len(want) != 12 or bad:
        report["errors"].append(f"first campaign code does not match its published hashes: {bad}"); return report
    with tempfile.TemporaryDirectory() as work:
        copy = Path(work).resolve() / "chain"; shutil.copytree(root, copy, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        for d in OUTPUTS:
            for p in (copy / d).rglob("*"):
                if p.is_file() or p.is_symlink(): p.unlink()
        before = {}
        for part, source in (("G0-G5", root / FIRST), ("G6-G10", root)):
            use_code(copy, source)
            run = subprocess.run([sys.executable, "-I", "-S", "-B", str(copy / "verification/reexecute.py"), "--child", part, "--root", str(copy)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=600)
            if run.returncode:
                report["errors"].append(f"{part}: run failed: {(run.stderr.strip().splitlines() or [run.returncode])[-1]}"); return report
            now = snapshot(copy); new = {n: b for n, b in now.items() if before.get(n) != b}; before = now
            differ = sorted(n for n, b in new.items() if n not in published or norm(n, b) != norm(n, published[n]))
            report["reproduced"][part] = dict(files_written=len(new), identical=len(new) - len(differ))
            report["errors"] += [f"{part}: {n} differs from what the code produces" for n in differ]
            need = [f"generations/G{g}/lineage.json" for g in (range(6) if part == "G0-G5" else range(6, 11))]
            report["errors"] += [f"{part}: run did not produce {n}" for n in need if n not in new]
        rest = sorted(set(published) - set(before))
    report["not_regenerated"] = {"files": len(rest), "folders": dict(sorted(collections.Counter("/".join(n.split("/")[:2]) for n in rest).items()))}
    report["ok"] = not report["errors"]
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default="."); ap.add_argument("--child", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.child: child(a.child, a.root); sys.exit(0)
    out = reexecute(a.root); print(json.dumps(out, indent=2)); sys.exit(not out["ok"])
