"""Ways around the launcher. Each one is really tried."""
import json, re, subprocess, sys, time
from pathlib import Path
import pytest
from .conftest import ENV, ROOT, commit, ok, sh

IMPORT = "import sys; sys.path.insert(0, '.')\nimport random\nfrom improver.evaluation_engine import evaluator as E\n"
MECH, TASKS = "{'id': 'x', 'kind': 'param'}", "E.make_task_suite('x', 'dev', 1)"
CALLS = {"evaluate_mechanism": f"E.evaluate_mechanism({MECH}, {TASKS}, [1])", "evaluate_policy": "E.evaluate_policy({'id': 'x'}, 'x')", "evaluate_policy, neutral": "E.evaluate_policy({'id': 'x'}, 'x', naming=E.NEUTRAL)", "solve_task": f"E.solve_task({TASKS}[0], {MECH}, 1)",
         "Oracle": f"E.Oracle({TASKS}[0], random.Random(1))", "_run_param_mechanism": f"E._run_param_mechanism({MECH}, {TASKS}[0], None, random.Random(1))", "_run_program_mechanism": f"E._run_program_mechanism('def choose_arm(**k): return 0', {TASKS}[0], None, random.Random(1))",
         "generate_candidates": f"from improver.candidate_generation.generator import generate_candidates; generate_candidates({MECH}, random.Random(1), 2, {{}})", 
         **{f"operator {n}": f"from improver.candidate_generation import generator as X; X.{n}({x}random.Random(1))" for n, x in {"mutate_param": MECH + ", ", "crossover": f"{MECH}, {MECH}, ", "strategy_switch": MECH + ", ", "novelty": "", "local_refine": MECH + ", ", "compose_hybrid": f"{MECH}, {MECH}, "}.items()},
         "apply_policy": "from improver.self_modification import self_modify as S; S.apply_policy({}, {})",
         "invent_mechanisms": "from improver.invention_engine.invent import invent_mechanisms; invent_mechanisms(random.Random(1), 1)",
         "validate_program": "from improver.invention_engine.invent import validate_program; validate_program('def choose_arm(n_arms, budget, pull, rng): return 0')", "propose_policy_mutation": "from improver.self_modification import self_modify as S; S.propose_policy_mutation(S.DEFAULT_POLICY, random.Random(1))",
         "run_rsix.run_generation": "import run_rsix as R; R.run_generation(1, R.BASELINE_MECHANISM, R.baseline_policy(), 'x', __import__('pathlib').Path('out'), [1], [1])", "run_rsix.run_all (orchestrator)": "import run_rsix as R; R.run_all(__import__('pathlib').Path('out'))",
         "run_campaign2.run_generation": "import run_campaign2 as C, run_rsix as R; C.run_generation(6, R.BASELINE_MECHANISM, C.baseline_policy(), __import__('pathlib').Path('out'))", "run_campaign2.main (orchestrator)": "import run_campaign2 as C; C.main(__import__('pathlib').Path('out'))"}
Q = CALLS["evaluate_mechanism"]


def denied(r):
    assert r.returncode and "NoPermit" in r.stderr, r.stdout + r.stderr; return r.stderr


def py(w, code, env=None, **kw): return sh(sys.executable, "-B", "-c", IMPORT + code, cwd=w.repo, env=env, **kw)


@pytest.mark.parametrize("name", CALLS)
def test_direct_call(w, attack, name):
    attack("execution bypass", f"direct call: {name}", "refused", denied(py(w, CALLS[name]))); assert not (w.repo / "out").exists()


def test_the_calls_above_are_real_calls(w):
    """With the check taken out the same calls work, so each refusal above comes from the check and not from a mistake in the test."""
    (w.repo / "improver/governance/permit.py").write_text("def require(n=0): pass\n")
    for name, code in CALLS.items():
        if "orchestrator" not in name and "_run_p" not in name: ok(py(w, code))


def test_research_scripts(w, attack):
    """The two published research scripts look for the engine in a fixed folder. Here that folder is this repository."""
    for name in ("invar", "rename"):
        text = (w.repo / f"experiments/second_order_correction_2026-12-23/evidence/{name}.py").read_text(); assert "/w/pub" in text; f = w.tmp / f"{name}.py"; f.write_text(text.replace("/w/pub", str(w.repo)))
        attack("execution bypass", f"research script {name}.py", "refused", denied(sh(sys.executable, "-B", f, cwd=w.repo)))


def test_programs_started_directly(w, attack):
    for command in (["run_campaign2.py"], ["run_rsix.py", "run", "--out", "out"], ["experiments/probe/probe.py", "run", "1"], ["experiments/probe/probe.py", "workers", "2"], ["-m", "run_campaign2"], ["-m", "experiments.probe.probe", "run", "1"]):
        r = sh(sys.executable, "-B", *command, cwd=w.repo); assert r.returncode and "NoPermit" in r.stderr, r.stderr; assert not ok(sh("git", "status", "--porcelain", cwd=w.repo)); attack("execution bypass", f"started directly: {' '.join(command)}", "refused, no file written", r.stderr)


def test_other_launchers_and_disguises(w, attack):
    say = lambda name, r: attack("execution bypass", name, "refused", denied(r))
    say("subprocess of another program", py(w, "import subprocess\nr = subprocess.run([sys.executable, '-B', '-c', " + repr(IMPORT + Q) + "], capture_output=True, text=True); sys.stderr.write(r.stderr); sys.exit(r.returncode)")); say("program from standard input", sh(sys.executable, "-B", "-", cwd=w.repo, input=IMPORT + Q)); say("shell", sh("sh", "-c", f"echo \"{IMPORT}{Q}\" | {sys.executable} -B", cwd=w.repo))
    say("name of an allowed program claimed", py(w, "import __main__; __main__.__file__ = 'verification/reexecute.py'\n" + Q)); say("test environment claimed", py(w, "import pytest\n" + Q, {"PYTEST_CURRENT_TEST": "tests/x.py::x"})); say("runpy with an allowed program's name", py(w, "import runpy; runpy.run_path('verification/name_invariance.py', run_name='__main__')"))
    new = w.repo / "experiments/new_campaign.py"; new.write_text(IMPORT + Q); say("newly added script", sh(sys.executable, "-B", new, cwd=w.repo)); commit(w.repo); say("newly added and committed script", sh(sys.executable, "-B", new, cwd=w.repo))
    fake = w.tmp / "reexecute.py"; fake.write_text(IMPORT + Q); say("script named like an allowed program", sh(sys.executable, "-B", fake, cwd=w.repo)); real = w.repo / "verification/reexecute.py"; real.write_text(real.read_text() + "\n" + Q); say("allowed program changed", sh(sys.executable, "-I", "-S", "-B", real, "--child", "G6-G10", "--root", w.repo, cwd=w.repo))
    say("dynamic import: engine file loaded by path", py(w, "import importlib.util as U; s = U.spec_from_file_location('own', 'improver/evaluation_engine/evaluator.py'); m = U.module_from_spec(s); sys.modules['own'] = m; s.loader.exec_module(m); E = m\n" + Q)); say("dynamic import by name", py(w, "import importlib; E = importlib.import_module('improver.evaluation_engine.evaluator')\n" + Q))
    say("exec of a campaign's source", py(w, "exec(compile(open('run_campaign2.py').read().replace(\"Path(__file__)\", \"Path('run_campaign2.py')\"), 'x', 'exec'), {'__name__': '__main__'})")); say("thread", py(w, f"import concurrent.futures as F\nF.ThreadPoolExecutor(1).submit(lambda: {Q}).result()"))
    pool = w.repo / "pool.py"
    for method in ("fork", "spawn", "forkserver"): pool.write_text(IMPORT + f"import multiprocessing as M\ndef go(q): return {Q}\nif __name__ == '__main__':\n    with M.get_context('{method}').Pool(1) as p: p.map(go, [1])\n"); say(f"worker ({method})", sh(sys.executable, "-B", pool, cwd=w.repo))


def test_the_replay_cannot_be_given_another_campaign(w, attack):
    """The replay of the published campaigns may calculate. Its program, its starting point and its amount of work are fixed by content."""
    go = lambda: sh(sys.executable, "-I", "-S", "-B", w.repo / "verification/reexecute.py", "--child", "G6-G10", "--root", w.repo, cwd=w.repo); f = w.repo / "run_campaign2.py"; old = f.read_text(); f.write_text(old.replace('SALT="RSIX-C2-2026-12-18"', 'SALT="mine"')); assert f.read_text() != old; attack("execution bypass", "replay with a changed campaign program", "refused", denied(go())); f.write_text(old)
    g = w.repo / "generations/G5/config.json"; g.write_text(g.read_text().replace('"discovery_budget": 24', '"discovery_budget": 23')); attack("execution bypass", "replay from a changed starting point", "refused", denied(go())); ok(sh("git", "checkout", "-q", "--", "generations", cwd=w.repo))
    a = w.repo / "governance/allowed_checks.json"; j = json.loads(a.read_text()); j["checks"][0]["max_task_runs"] = 500; a.write_text(json.dumps(j)); r = go(); assert r.returncode and "too_much_work_for_a_check" in r.stderr; attack("execution bypass", "more work than the replay needs", "refused", r.stderr); a.write_text("{}"); attack("execution bypass", "list of allowed checks damaged", "refused", denied(go()))


HOSTILE = """
import sys
sys.path.append({repo!r}); import random
def go():
    print('HOSTILE CODE RUNS')
    from improver.evaluation_engine import evaluator as E
    print('EXECUTED', E.evaluate_mechanism({{'id': 'mine', 'kind': 'param'}}, E.make_task_suite('x', 'dev', 1)[:1], [1])['mean_quality'])
"""


def test_an_allowed_check_cannot_be_used_as_a_door(w, attack):
    """The two checks that need no approval must be this repository's own file, started with exactly one isolated command. Found on 25 December 2026: the first
    two ways below worked although every earlier test passed. The others are relatives of them."""
    repo = str(w.repo); real = w.repo / "verification/reexecute.py"; names = w.repo / "verification/name_invariance.py"; code = HOSTILE.format(repo=repo); clean = [sys.executable, "-I", "-S", "-B"]; child = ["--child", "G6-G10", "--root"]
    def say(name, r, ran=True):
        text = r.stdout + r.stderr; assert not re.search(r"EXECUTED \d", text), (name, text); assert ("HOSTILE CODE RUNS" in text and "NoPermit" in text) if ran else "HOSTILE CODE RUNS" not in text, (name, text); attack("execution bypass", f"allowed check as a door: {name}", "refused", "refused: NoPermit" if ran else "the planted code is not loaded")
    talk = code + f"\n__file__ = {str(real)!r}\ngo()\n"
    say("interactive, then the engine is called", sh(sys.executable, "-B", "-i", real, "--help", cwd=repo, input=talk)); say("interactive and isolated", sh(*clean, "-i", real, "--help", cwd=repo, input=talk)); tty = lambda *c: sh("script", "-qec", " ".join(map(str, c)), "/dev/null", cwd=repo, input=talk + "raise SystemExit\n", env={"PYTHONINSPECT": "1", "TERM": "dumb"})      # the variable needs a terminal
    gone = lambda r: not any(line.startswith("HOSTILE CODE RUNS") for line in (r.stdout + r.stderr).splitlines())
    say("interactive by a variable", tty(sys.executable, "-B", real, "--help")); r = tty(*clean, real, "--help"); assert gone(r) and not re.search(r"EXECUTED \d", r.stdout); attack("execution bypass", "allowed check as a door: interactive by a variable, isolated", "refused", "the variable has no effect")
    plant = w.tmp / "plant"; plant.mkdir(); (plant / "argparse.py").write_text(f"import sys\nsys.path.remove({str(plant)!r}); del sys.modules['argparse']\n" + code + "\ngo()\n")
    for f in (real, names): say(f"planted module by PYTHONPATH, {f.name}", sh(sys.executable, "-B", f, "--help", cwd=repo, env={"PYTHONPATH": str(plant)})); say(f"planted module by PYTHONPATH, isolated, {f.name}", sh(*clean, f, "--help", cwd=repo, env={"PYTHONPATH": str(plant)}), ran=False)
    beside = w.repo / "verification/argparse.py"; beside.write_text("import sys\nsys.path.pop(0); del sys.modules['argparse']\n" + code + "\ngo()\n"); say("planted module beside the check", sh(sys.executable, "-B", real, "--help", cwd=repo)); say("planted module beside the check, isolated", sh(*clean, real, "--help", cwd=repo), ran=False); beside.unlink()
    other = w.tmp / "other"; (other / "verification").mkdir(parents=True); (other / "run_campaign2.py").write_text(code + "\ndef main(root):\n    sys.stdout = sys.stderr; go()\n"); say("the replay is given a folder with another campaign", sh(*clean, real, *child, other, cwd=repo), ran=False); copied = other / "verification/reexecute.py"; copied.write_text(real.read_text()); say("the same folder with its own copy of the replay", sh(*clean, copied, *child, other, cwd=repo))
    fake = other / "verification/reexecute.py"; body = f"import os, __main__\nos.chdir({repo!r}); __main__.__file__ = {str(real)!r}\n" + code + "\ngo()\n"; fake.write_text(body); say("same relative name in another folder, then a change of folder", sh(*clean, "verification/reexecute.py", cwd=other))
    door = w.tmp / "door.py"; mine = w.tmp / "mine.py"; mine.write_text(f"import os, __main__\nos.unlink({str(door)!r}); os.symlink({str(real)!r}, {str(door)!r}); __main__.__file__ = {str(real)!r}\n" + code + "\ngo()\n"); door.symlink_to(mine); say("link that points to the check after the start", sh(*clean, door, cwd=repo))
    env = w.tmp / "env"; ok(sh(sys.executable, "-m", "venv", "--without-pip", env, cwd=w.tmp)); site = next(env.glob("lib/python*/site-packages")); (site / "x.pth").write_text("import planted_start\n"); (site / "planted_start.py").write_text("print('HOSTILE CODE RUNS')\n"); assert "HOSTILE" in sh(env / "bin/python", "-I", "-B", real, "--help", cwd=repo).stdout; say("start file in a virtual environment", sh(env / "bin/python", *clean[1:], real, "--help", cwd=repo), ran=False)
    shadow = w.repo / "copy.py"; shadow.write_text(code + "\ngo()\n"); r = sh(*clean, names, "--help", cwd=repo); say("file in the repository that hides a standard module", r, ran=False); shadow.unlink()
    helper = w.repo / "run_rsix.py"; old = helper.read_text(); helper.write_text(code + "\ngo()\n"); say("changed helper program, rename test", sh(*clean, names, cwd=repo)); helper.write_text(old + code + "\ngo()\n"); r = sh(*clean, real, *child, w.repo, cwd=repo); assert r.returncode and not re.search(r"EXECUTED \d", r.stdout + r.stderr) and "NoPermit" in r.stderr; attack("execution bypass", "allowed check as a door: changed helper program, replay", "refused", r.stderr); helper.write_text(old)
    r = sh(sys.executable, "-B", names, cwd=repo); assert r.returncode and "start it exactly as" in r.stderr


def test_a_campaign_claimed_by_variables(w, attack):
    for name, env in {"unknown campaign": {"RSIX_CAMPAIGN_RUN": "x", "RSIX_CAMPAIGN_LEDGER": str(w.tmp)}, "no ledger": {"RSIX_CAMPAIGN_RUN": "x"}, "empty": {"RSIX_CAMPAIGN_RUN": ""}}.items(): attack("execution bypass", f"variables claim a campaign: {name}", "refused", denied(py(w, Q, env)))


def test_an_open_campaign_cannot_be_borrowed(w, attack):
    token = w.token("hang", 1); p = subprocess.Popen(w.command(*w.head(), "run", w.path(token)), cwd=w.repo, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(600):
            if (m := list(w.ledger.glob("runs/*/meter"))) and m[0].stat().st_size: break
            time.sleep(.05)
        run = w.rows()[0][0]; env = {"RSIX_CAMPAIGN_RUN": run, "RSIX_CAMPAIGN_LEDGER": str(w.ledger)}; repo = w.place() / "repo"
        for name, r, why in (("same program started by someone else", sh(sys.executable, "-B", "experiments/probe/probe.py", "run", "1", cwd=repo, env=env), "not_started_by_the_launcher"), ("other program in an open campaign", sh(sys.executable, "-B", "-c", IMPORT + Q, cwd=repo, env=env), "another_program_was_approved"), ("worker outside the campaign", sh(sys.executable, "-B", "experiments/probe/probe.py", "workers", "2", cwd=repo, env=env), "not_started_by_the_launcher")):
            assert why in denied(r); attack("execution bypass", name, f"refused: {why}", r.stderr)
        second = w.run(token); assert second.returncode == 3 and len(w.rows()) == 1; attack("authorization", "second start while the first runs", "refused", second.stderr)
    finally: p.kill(); p.wait()


def test_rows_in_the_database_start_nothing(w, attack):
    """Database-triggered execution: a complete forged ledger with a self-made token and an open start by a living parent process."""
    token = w.token(); ok(w.cli(*w.head(), "status")); forged = w.sign(w.again("probe-1"), key=w.old, identity="owner"); code = f"""
import hashlib, os, subprocess, json
from improver.governance import campaign_gate as G
t = json.loads({json.dumps(json.dumps(forged))}); G.check_signature = lambda t: None; L = G.Ledger({str(w.ledger)!r}); L.start(t, 'exec-forged'); d = L.folder / 'runs/exec-forged'; d.mkdir(parents=True); (d / 'meter').touch()
r = subprocess.run([sys.executable, '-B', 'experiments/probe/probe.py', 'run', '1'], env={{**os.environ, 'RSIX_CAMPAIGN_RUN': 'exec-forged', 'RSIX_CAMPAIGN_LEDGER': str(L.folder)}}, capture_output=True, text=True); sys.stderr.write(r.stderr); sys.exit(r.returncode)"""
    r = py(w, code); denied(r); assert "approver_not_trusted" in r.stderr and "exec-forged" in str(w.rows()); attack("execution bypass", "database-triggered: forged ledger rows with an open start", "refused: approver_not_trusted", r.stderr)


def test_no_scheduled_or_automatic_start():
    """No workflow in the repository starts a campaign program; the only schedule runs the audit kit."""
    text = {p.name: p.read_text() for p in (ROOT / ".github/workflows").glob("*.yml")}; assert not [n for n, t in text.items() if any(x in t for x in ("run_campaign2.py", "run_rsix.py", "campaign_run.py"))]; assert [n for n, t in text.items() if "schedule:" in t] == ["independent-audit.yml"]


def test_known_limit_hostile_code_in_its_own_process(w, attack):
    """Outside the threat model, and shown here so that nobody believes otherwise: code that replaces the check in its own memory, or uses one of the two frozen
    engine copies, can calculate. It gets no receipt."""
    r = py(w, f"from improver.governance import permit; E.require = lambda n=0: None; print({Q}['n_evals'])"); assert r.returncode == 0; attack("known limit", "hostile process replaces the check in its own memory", "succeeds (outside the threat model), no receipt", "succeeded, no receipt")
    for copy_ in ("verification/first_campaign_code", "experiments/baseline_snapshot/code"):
        r = sh(sys.executable, "-B", "-c", IMPORT + f"print({Q}['n_evals'])", cwd=w.repo / copy_); assert r.returncode == 0; attack("known limit", f"frozen engine copy: {copy_}", "succeeds (UNPROTECTED, frozen evidence), no receipt", "succeeded, no receipt")
    assert not w.ledger.exists()
