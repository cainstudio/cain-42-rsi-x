import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from improver.invention_engine.sandbox import validate_program, compile_program, run_choose_arm


def test_rejects_import():
    ok, reason = validate_program("import os\ndef choose_arm(n_arms,budget,pull,rng):\n    return 0\n")
    assert not ok
    assert "import" in reason.lower() or "not_allowed" in reason.lower()


def test_rejects_open_and_dunder():
    bad = "def choose_arm(n_arms,budget,pull,rng):\n    return open('/etc/passwd').read()\n"
    ok, _ = validate_program(bad)
    assert not ok


def test_rejects_exec_eval():
    ok, _ = validate_program("def choose_arm(n_arms,budget,pull,rng):\n    return eval('1')\n")
    assert not ok


def test_rejects_attribute_escape():
    bad = "def choose_arm(n_arms,budget,pull,rng):\n    return (1).__class__\n"
    ok, _ = validate_program(bad)
    assert not ok


def test_accepts_minimal_valid_program():
    code = """def choose_arm(n_arms, budget, pull, rng):
    best = 0
    bestv = -1.0
    for i in range(n_arms):
        v = pull(i)
        if v > bestv:
            bestv = v
            best = i
    return best
"""
    ok, reason = validate_program(code)
    assert ok, reason


def test_compile_and_run_valid_program():
    code = """def choose_arm(n_arms, budget, pull, rng):
    for i in range(min(n_arms, budget)):
        pull(i)
    return 0
"""
    fn = compile_program(code)
    calls = {"n": 0}
    def pull(i):
        calls["n"] += 1
        return 0.0
    r = run_choose_arm(fn, n_arms=3, budget=5, pull=pull, rng_seed=1, timeout_s=1.0)
    assert r == 0
    assert calls["n"] >= 1


def test_validation_never_runs_the_candidate():
    # Stage 20.31 (from the Stage 20.24 checkpoint): validation is static. An endless loop passes it and is stopped
    # by the isolated worker instead; see tests/governance/test_real_loop.py::test_endless_candidate_is_stopped.
    ok, _ = validate_program("""def choose_arm(n_arms, budget, pull, rng):
    while True:
        pass
    return 0
""")
    assert ok
