#!/usr/bin/env python3
"""Would the attack tests notice if one check were missing? Switch off each check of the gate, the permit and the verifier, one at a time, in a
throwaway clone, and run the attack tests. A check whose removal no test notices is reported as a blind spot.

    python3 -B scripts/test_the_tests.py --list
    python3 -B scripts/test_the_tests.py --to RESULTS.jsonl [--jobs 5] [--only ID ...]      about an hour; finished lines in RESULTS are kept

Every condition of `need(A and B, ...)` is its own change: the condition is still computed, but its answer is replaced by true. In permit.py the
conditions in front of `raise NoPermit` are replaced by false. After a change the reviewed hashes are renewed, so that a test does not fail only because
the file is no longer the reviewed one. Unchanged copies run in between as controls: if one of them fails, the results mean nothing.
"""
import argparse, ast, hashlib, json, os, queue, re, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
FILES = {"improver/governance/permit.py": "permit", "improver/governance/campaign_gate.py": "gate", "verification/campaign_receipt_verifier.py": "verifier"}
ORDER = {"permit": ["bypass", "ledger", "crash", "tokens", "evidence", "rename", "format", "paths"], "gate": ["tokens", "ledger", "crash", "evidence", "bypass", "rename", "format", "paths"], "verifier": ["witness_log", "evidence", "tokens", "format", "crash", "ledger", "rename", "paths", "bypass"]}


def changes():
    """(id, file, line, condition, start, end, new text). Positions are bytes in the file."""
    out = []
    for name, short in FILES.items():
        data = (ROOT / name).read_bytes(); starts = [0]
        for line in data.splitlines(keepends=True): starts.append(starts[-1] + len(line))
        at = lambda n: (starts[n.lineno - 1] + n.col_offset, starts[n.end_lineno - 1] + n.end_col_offset); found = []
        for node in ast.walk(ast.parse(data)):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "need":
                parts = node.args[0].values if isinstance(node.args[0], ast.BoolOp) and isinstance(node.args[0].op, ast.And) else [node.args[0]]
                found += [(p, "True") for p in parts]
            if isinstance(node, ast.If) and any(isinstance(b, ast.Raise) and "NoPermit" in ast.unparse(b) for b in node.body):
                parts = node.test.values if isinstance(node.test, ast.BoolOp) and isinstance(node.test.op, ast.Or) else [node.test]
                found += [(p, "False") for p in parts]
        for p, value in sorted(found, key=lambda f: at(f[0])):
            a, b = at(p); text = data[a:b].decode()
            # `0 and x` would skip the computation, and with it names set by `:=`
            out.append((f"{short}-{hashlib.sha256(f'{p.lineno}:{p.col_offset}:{text}'.encode()).hexdigest()[:8]}", name, p.lineno, text, a, b, f"(({text}), {value})[1]"))
    return out


def test(folder, order):
    """The first failing test, or None. Stops at the first failure."""
    for part in order:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("RSIX_", "PYTEST_", "GIT_"))} | {"TMPDIR": str(folder)}
        r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", f"tests/authorization_v2/test_{part}.py"], cwd=folder / "repo", env=env, capture_output=True, text=True)
        for old in folder.glob("pytest-of-*"): shutil.rmtree(old, ignore_errors=True)
        if r.returncode: return (re.findall(r"^(?:FAILED|ERROR) (\S+)", r.stdout, re.M) or [f"{part}: exit {r.returncode}"])[0].split("/")[-1]
    return None


def one(change, folder):
    repo = folder / "repo"; subprocess.run(["git", "checkout", "-q", "."], cwd=repo, check=True); begin = time.time()
    if change[1]:
        data = (repo / change[1]).read_bytes(); (repo / change[1]).write_bytes(data[:change[4]] + change[6].encode() + data[change[5]:])
        compile((repo / change[1]).read_bytes(), change[1], "exec")
        for s in ("update_allowed_checks", "list_execution_paths", "update_pins"):
            r = subprocess.run([sys.executable, "-B", f"scripts/{s}.py"], cwd=repo, capture_output=True, text=True)
            if s != "list_execution_paths" and r.returncode: raise SystemExit(f"{s}: {r.stderr}")
    noticed = test(folder, ORDER[change[0].split("-")[0]] if change[1] else ORDER["gate"])
    return {"id": change[0], "file": change[1], "line": change[2], "check": change[3], "noticed_by": noticed, "seconds": round(time.time() - begin)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--list", action="store_true"); ap.add_argument("--to", type=Path); ap.add_argument("--jobs", type=int, default=5); ap.add_argument("--only", nargs="*"); a = ap.parse_args()
    todo = changes(); assert len({c[0] for c in todo}) == len(todo)
    if a.list or not a.to:
        for c in todo: print(c[0], f"{c[1]}:{c[2]}", c[3][:150])
        print(len(todo), "checks"); return 0
    controls = [(f"control-{i}", None, 0, "nothing changed", 0, 0, "") for i in range(5)]
    for i, c in enumerate(controls): todo.insert(i * len(todo) // len(controls), c)
    done = {json.loads(l)["id"] for l in a.to.read_text().splitlines()} if a.to.exists() else set(); q = queue.Queue(); lock = threading.Lock()
    for c in todo:
        if c[0] not in done and (not a.only or c[0] in a.only): q.put(c)
    with tempfile.TemporaryDirectory() as d:
        def work(n):
            folder = Path(d) / str(n); folder.mkdir(); subprocess.run(["git", "clone", "-q", str(ROOT), str(folder / "repo")], check=True)
            while True:
                try: c = q.get_nowait()
                except queue.Empty: return
                r = one(c, folder)
                with lock, open(a.to, "a") as f: f.write(json.dumps(r) + "\n"); print(r["id"], r["noticed_by"] or "NOT NOTICED", f"{r['seconds']} s", flush=True)
        jobs = [threading.Thread(target=work, args=(n,)) for n in range(a.jobs)]; [j.start() for j in jobs]; [j.join() for j in jobs]
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
