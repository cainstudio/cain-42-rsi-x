#!/usr/bin/env python3
"""Every program file of the repository must be listed in governance/execution_paths.json, with what it can do. Fails on a file that is not listed, a listed
file that is gone, or a file whose abilities (read from its source) changed. It reads source text; it does not prove that a guard works. The attack tests do.

  check_execution_paths.py            compare
  check_execution_paths.py --scan     print what was found"""
import ast, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = re.compile(r"^(improver(\.(evaluation_engine|candidate_generation|invention_engine|self_modification).*)?|run_rsix|run_campaign2)$")
STARTERS = {"subprocess", "multiprocessing", "concurrent", "runpy", "importlib", "pty", "asyncio", "sqlite3", "ctypes"}


def look(path):
    text = (ROOT / path).read_text(errors="replace")
    if not path.endswith(".py"):
        called = sorted(set(re.findall(r"[\w./-]+\.py\b", text)))
        return {"kind": "workflow" if "/workflows/" in path else "shell", "starts": called, **({"scheduled": True} if "schedule:" in text else {})}
    try: tree = ast.parse(text)
    except SyntaxError: return {"kind": "does not parse"}
    names, calls, guarded = set(), set(), []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import): names |= {a.name for a in n.names}
        if isinstance(n, ast.ImportFrom) and n.module: names |= {("." * n.level) + n.module}
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("exec", "eval", "compile", "__import__"): calls.add(n.func.id)
        if isinstance(n, ast.FunctionDef) and any(isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == "require" for c in ast.walk(n)): guarded.append(n.name)
    engine = sorted(n for n in names if ENGINE.match(n.lstrip(".")) or n.startswith("."))
    return {"kind": "python", "engine": engine, "starts": sorted({n.split(".")[0] for n in names} & STARTERS | calls), "guarded": sorted(guarded), "main": "__main__" in text}


def files():
    listed = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard"], cwd=ROOT, check=True, capture_output=True, text=True).stdout.split("\0")
    for n in sorted(filter(None, listed)):
        p = ROOT / n
        if p.is_file() and (n.endswith((".py", ".sh", ".bash", ".pyx", ".ipynb")) or "/workflows/" in n or p.stat().st_mode & 0o111 or p.open("rb").read(2) == b"#!"): yield n


if __name__ == "__main__":
    found = {n: look(n) for n in files()}
    if "--scan" in sys.argv: print(json.dumps(found, indent=1)); sys.exit()
    known = json.loads((ROOT / "governance/execution_paths.json").read_text())["files"]; bad = []
    for n in sorted(found.keys() | known.keys()):
        if n not in known: bad.append(f"not listed: {n}")
        elif n not in found: bad.append(f"listed but gone: {n}")
        elif known[n]["found"] != found[n]: bad.append(f"can do something else now: {n}")
        elif known[n]["class"] not in ("PROTECTED AND VERIFIED", "PROTECTED BUT INCOMPLETELY VERIFIED", "UNPROTECTED", "NOT APPLICABLE"): bad.append(f"no class: {n}")
    print("\n".join(bad) or f"{len(found)} program files, all listed"); sys.exit(bool(bad))
