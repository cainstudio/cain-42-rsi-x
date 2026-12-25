"""The inventory must notice a new way to calculate."""
import json, sys
from .conftest import ok, sh


def check(w): return sh(sys.executable, "-B", "scripts/check_execution_paths.py", cwd=w.repo)


def test_inventory(w, attack):
    (w.repo / "experiments/probe/probe.py").unlink(); ok(check(w))                 # the test program itself is not listed
    for name, text in {"experiments/new.py": "import run_campaign2", "new_tool": "#!/bin/sh\npython3 run_campaign2.py", ".github/workflows/nightly.yml": "on:\n schedule: []"}.items():
        f = w.repo / name; f.write_text(text); r = check(w); assert r.returncode == 1 and f"not listed: {name}" in r.stdout; attack("execution bypass", f"newly added entrypoint in the repository: {name}", "inventory check fails", r.stdout); f.unlink()
    f = w.repo / "improver/evaluation_engine/evaluator.py"; old = f.read_text();
    f.write_text(old.replace("require(", "len(")); r = check(w); assert r.returncode == 1 and "can do something else now: improver/evaluation_engine/evaluator.py" in r.stdout; attack("execution bypass", "check removed from the engine", "inventory check fails", r.stdout); f.write_text(old)
    f = w.repo / "governance/execution_paths.json"; j = json.loads(f.read_text()); j["files"]["run_rsix.py"]["class"] = "UNKNOWN"; f.write_text(json.dumps(j)); r = check(w); assert r.returncode == 1 and "no class" in r.stdout
