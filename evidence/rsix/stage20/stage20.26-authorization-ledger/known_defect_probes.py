#!/usr/bin/env python3
"""Demonstrate known gaps and regressions of the Stage 20.26 local-development authorization gate.

Run from a checkout of the commit under test:  python3 -B <this file> --root .
Each probe reports whether the gap is PRESENT. A gap that has been closed reports ABSENT.
Harmless: benign candidates, temporary ledgers, no network. Exit code is 0 when every probe
ran, whatever it found; 2 when a probe could not run.
"""
import argparse, inspect, json, os, sys, tempfile
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--root", type=Path, default=Path(".")); args = ap.parse_args()
sys.path.insert(0, str(args.root.resolve()))
for name in [n for n in os.environ if n.startswith("RSIX_")]:
    del os.environ[name]

from improver.evaluation_engine import evaluator as ev
from improver.evaluation_engine.security_profile import make_receipt, sha256_bytes, sha256_obj
from improver.governance import authorization as gov
import run_rsix

CODE = "def choose_arm(n_arms, budget, pull, rng):\n    pull(0)\n    return 0\n"
MECH = {"id": "probe", "kind": "program", "code": CODE}
TASKS = ev.make_task_suite("probe", "dev", 1, 8)


def scope(tasks=TASKS):
    return dict(action="EXECUTE_PROGRAM_CANDIDATE", candidate_id="probe", candidate_code_sha256=sha256_bytes(CODE.encode()),
                task_spec_sha256=sha256_obj(ev._task_spec_for_auth(tasks, [1])), policy_sha256=sha256_obj({}),
                repo="cainstudio/cain-42-rsi-x", commit="c", generation=None, parent_generation=None)


def denied(result):
    return any("authorization_denied" in str(r) for r in result["failure_reasons"])


def unregistered_authorization(tmp):
    """A caller builds its own authorization; no issuer ever registered it."""
    ledger = gov.AuthorizationLedger(tmp / "a.db")
    made_up = gov.issue_authorization(issued_by="anyone", **scope())
    try:
        return ledger.consume(made_up, execution_id="x", consumed_by="probe", **scope())["status"] == "CONSUMED"
    except gov.AuthorizationError:
        return False


def environment_switch(tmp):
    """RSIX_ENFORCE_AUTHORIZATION=0 lets a program past the gate without authorization."""
    os.environ["RSIX_ENFORCE_AUTHORIZATION"] = "0"
    try:
        return not denied(ev.evaluate_mechanism(MECH, TASKS, [1]))
    finally:
        del os.environ["RSIX_ENFORCE_AUTHORIZATION"]


def direct_solve_task(tmp):
    """solve_task takes a program without asking for authorization."""
    called = []
    original = ev._run_program_mechanism if hasattr(ev, "_run_program_mechanism") else None
    worker = ev._run_program_worker
    ev._run_program_worker = lambda *a, **k: called.append(1) or worker(*a, **k)
    if original:
        ev._run_program_mechanism = lambda *a, **k: called.append(1) or original(*a, **k)
    try:
        ev.solve_task(TASKS[0], MECH, 1)
    except Exception:
        pass
    finally:
        ev._run_program_worker = worker
        if original:
            ev._run_program_mechanism = original
    return bool(called)


def runner_issues_its_own_authorization(tmp):
    """run_generation issues the authorizations that it then consumes."""
    return "issue_local_dev_authorization(" in inspect.getsource(run_rsix.run_generation)


def adoption_gate_off_by_default(tmp):
    """Without an explicit opt-in, a better candidate is adopted with no adoption authorization."""
    original = run_rsix.evaluate_mechanism
    run_rsix.evaluate_mechanism = lambda m, tasks, seeds, **_: {
        "mean_quality": 0.1 if m["id"] == run_rsix.BASELINE_MECHANISM["id"] else 0.9, "by_domain": {}}
    try:
        policy = {**run_rsix.baseline_policy(), "discovery_budget": 2, "invention_quota": 0}
        return run_rsix.run_generation(1, run_rsix.BASELINE_MECHANISM, policy, "probe", tmp / "run", [1], [1])[
            "manifest"]["mechanism_adopted"]
    except (RuntimeError, ValueError):
        return False
    finally:
        run_rsix.evaluate_mechanism = original


def task_content_not_bound(tmp):
    """Two suites with the same task IDs but different hidden qualities get one task hash."""
    import copy
    changed = copy.deepcopy(TASKS)
    changed[0].qualities = [1.0] * changed[0].n
    return scope(TASKS)["task_spec_sha256"] == scope(changed)["task_spec_sha256"]


def unverified_receipt_recorded_as_verified(tmp):
    """The receipt ledger stores a tampered receipt with status VERIFIED."""
    r = make_receipt(candidate={"id": "c", "kind": "param"}, task_spec={}, generation=1, parent_generation=0, policy={},
                     required_profile="VALIDATION_ONLY", actual_profile="VALIDATION_ONLY", controls={}, execution={},
                     result={"mean_quality": 0.1})
    r["result"]["mean_quality"] = 0.99
    try:
        return gov.ReceiptLedger(tmp / "r.db").record(r)["status"] == "VERIFIED"
    except gov.ReceiptReplayError:
        return False


def default_run_crashes_on_invention(tmp):
    """Unless RSIX_COMMIT is set, run_generation raises on the first invented program."""
    original = run_rsix.evaluate_mechanism
    run_rsix.evaluate_mechanism = lambda m, tasks, seeds, **_: {"mean_quality": 0.1, "by_domain": {}}
    try:
        policy = {**run_rsix.baseline_policy(), "discovery_budget": 2, "invention_quota": 2}
        run_rsix.run_generation(1, run_rsix.BASELINE_MECHANISM, policy, "probe", tmp / "run", [1], [1])
        return False
    except gov.AuthorizationError as exc:
        return "scope.commit" in str(exc)
    finally:
        run_rsix.evaluate_mechanism = original


def policy_search_refuses_every_program(tmp):
    """evaluate_policy passes no authorization, so invented programs always score as failures there."""
    seen, original = [], ev.evaluate_mechanism

    def spy(mechanism, *args, **kwargs):
        result = original(mechanism, *args, **kwargs)
        if mechanism.get("kind") == "program":
            seen.append(denied(result))
        return result
    ev.evaluate_mechanism = spy
    try:
        ev.evaluate_policy({**run_rsix.baseline_policy(), "discovery_budget": 2, "invention_quota": 2}, "probe", 1, [1])
    finally:
        ev.evaluate_mechanism = original
    return bool(seen) and all(seen)


def parameter_receipts_fail_the_verifier(tmp):
    """Receipts of parameter candidates, which need no sandbox, are refused by receipt_verifier.py."""
    from verification.receipt_verifier import verify_receipt
    receipt = ev.evaluate_mechanism({"id": "probe", "kind": "param"}, TASKS, [1])["execution_receipt"]
    return "unsatisfied_profile_missing_rejection" in verify_receipt(receipt)["errors"]


PROBES = [default_run_crashes_on_invention, policy_search_refuses_every_program, unregistered_authorization, environment_switch, direct_solve_task, runner_issues_its_own_authorization,
          adoption_gate_off_by_default, task_content_not_bound, unverified_receipt_recorded_as_verified,
          parameter_receipts_fail_the_verifier]
rows, broken = [], False
for probe in PROBES:
    with tempfile.TemporaryDirectory() as tmp:
        try:
            state = "PRESENT" if probe(Path(tmp)) else "ABSENT"
        except Exception as exc:
            state, broken = f"NOT RUN: {type(exc).__name__}: {exc}", True
    rows.append({"gap": probe.__name__, "state": state, "meaning": probe.__doc__.splitlines()[0]})
print(json.dumps({"schema": "rsix.known_defect_probes.v1", "probes": rows}, indent=2))
raise SystemExit(2 if broken else 0)
