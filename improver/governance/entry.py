"""No experiment script starts without a recorded, signed approval.

Every experiment script imports `improver`, and `improver/__init__.py` calls `guard()` before anything else happens. So old and frozen
scripts are covered without changing them. Refused by default: any script under experiments/ or evidence/ and any run_campaign*.py. Free are
only the programs in FREE, which read, check or repeat stored results. `run_rsix.py` and `manager.py` ask for their own approvals.

An approval holds for one start of exactly this: script, arguments, commit without changed programs, and state of the ledger.

    export RSIX_SCRIPT_LEDGER_DIR=...              a folder outside the repository
    export RSIX_APPROVER_PUBLIC_KEY_FILE=...       approver.pub; the private key belongs to the person who decides, on another machine
    export RSIX_SCRIPT_LEDGER_HEAD=...             printed by the last start; needed as soon as the ledger exists
    python3 -B SCRIPT ARGUMENTS                    the first start only writes a request; sign it with scripts/sign_approval.py, start again

The approver's key must be listed in improver/governance/script_approvers.json of the commit that runs, by the sha256 of its file. Whoever starts a
script can therefore not name an own key and sign the own request. The list is empty until the owner adds a key in a reviewed commit; until then no
script starts. A key added in a local commit works on that machine, but every receipt names that commit, and a reviewer sees that it was never reviewed.

This stops starts by mistake or by an obedient program. It does not stop the administrator of the machine, who can change this file or call the
functions from other code. Results without a receipt of this ledger are not evidence of an approved run.

The approved script runs as a child of the process that used the approval, so its real end is recorded: exit code, or the signal that killed it.
"""
from __future__ import annotations
import hashlib, json, multiprocessing, os, re, subprocess, sys, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APPROVERS = "improver/governance/script_approvers.json"
E = "evidence/rsix/stage20/"
M, A = E + "stage20.33-meta-learning/", E + "stage20.33-adaptive-improver/"
# path -> None (always free) or the first arguments with which it only reads
FREE = {E + "build_inventory.py": None, E + "negative-pilot-diagnosis/diagnose.py": None, E + "stage20.26-authorization-ledger/known_defect_probes.py": None,
        E + "stage20.32-measurable-improvement/governance_invariants.py": None, A + "explore.py": ("analyze",),
        M + "manager.py": None, M + "operators.py": ("show",), M + "recursion_arms.py": ("show",), **{M + n + ".py": None for n in
        ("analyze", "audit_explore_A", "audit_recursion", "benchmark", "decide", "exam_design", "player_equivalence", "results", "stats")}}

# Frozen files that this check cannot reach, because they never load this package. Their contents are checksummed evidence and stay as they are.
NOT_COVERED = {"experiments/campaign4c/run_campaign4c_dev.py": "loads an old package from a fixed folder outside the repository; does not start where that folder is missing",
               "experiments/campaign4b/run_campaign4b_dev_pilot_instrumented.py": "the same; repeats its stored result",
               "experiments/baseline_snapshot/code/run_rsix.py": "complete old program with its own package, kept to repeat G0 to G5",
               "experiments/campaign4b_confirmatory/run_promotion_gate_validation.py": "simulates a decision rule with random numbers, runs no search",
               A + "record_run.py": "starts run_rsix.py, which needs approvals; signs them with a test key on the same machine",
               M + "record_run.py": "starts run_rsix.py, which needs approvals; signs them with a test key on the same machine"}


def needs_approval(path, args) -> str | None:
    """The script's path in the repository if it may not start freely, else None."""
    try:
        name = Path(path).resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return None
    if not (name.startswith(("experiments/", "evidence/")) or re.fullmatch(r"run_campaign[^/]*\.py", name)):
        return None
    if name in FREE and (FREE[name] is None or (args and args[0] in FREE[name])):
        return None
    return name


def _digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _git(*args):
    run = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=30)
    if run.returncode:
        raise PermissionError("script_refused:no_git_commit")
    return run.stdout


def _files():
    """Hash of every file in the repository that differs from the commit: what a script has written."""
    names = [n for n in _git("status", "--porcelain", "-z", "--no-renames", "--untracked-files=all").split("\0") if n]
    return {n[3:]: hashlib.sha256((ROOT / n[3:]).read_bytes()).hexdigest() if (ROOT / n[3:]).is_file() else None for n in names}


def approver_key(path):
    """Text of the approver's public key, if this commit lists it. Read from the commit, so a changed file on disk counts for nothing."""
    text = Path(path).read_text()
    try:
        listed = json.loads(_git("show", f"HEAD:{APPROVERS}"))
        keys = [a["public_key_sha256"] for a in listed["approvers"] if a["status"] == "active"]
        good = listed["schema"] == "rsix.script_approvers.v1" and all(isinstance(k, str) and re.fullmatch("[0-9a-f]{64}", k) for k in keys)
    except (ValueError, KeyError, TypeError):
        good = False
    if not good:
        raise PermissionError("script_refused:list_of_approvers_unusable")
    if hashlib.sha256(text.encode()).hexdigest() not in keys:
        raise PermissionError(f"script_refused:approver_key_is_not_listed_in_{APPROVERS}")
    return text


def permit(name, args):
    """Use up one signed approval and record the start. Returns the start's number, the new ledger head, and the function that records the end."""
    from . import authorization as gov
    folder, key, head = (os.environ.get(k) for k in ("RSIX_SCRIPT_LEDGER_DIR", "RSIX_APPROVER_PUBLIC_KEY_FILE", "RSIX_SCRIPT_LEDGER_HEAD"))
    if not folder or not key or not Path(key).is_file():
        raise PermissionError("script_refused:needs RSIX_SCRIPT_LEDGER_DIR and RSIX_APPROVER_PUBLIC_KEY_FILE, see improver/governance/entry.py")
    key, folder = approver_key(key), Path(folder).resolve()
    if folder == ROOT or ROOT in folder.parents:
        raise PermissionError("script_refused:ledger_folder_inside_the_repository")
    if _git("status", "--porcelain", "--untracked-files=all", "--", "*.py", "*.c").strip():
        raise PermissionError("script_refused:program_differs_from_the_commit")
    folder.mkdir(parents=True, exist_ok=True); path = folder / "scripts.sqlite3"; old = path.exists()
    if old and not head:
        raise PermissionError("script_refused:RSIX_SCRIPT_LEDGER_HEAD_is_needed")
    ledger = gov.AuthorizationLedger(path, approver_public_key=key, **({"expected_head": head} if old else {})); ledger.recover()
    before = _files(); now = ledger.head
    scope = {"candidate_id": f"script:{name}", "candidate_code_sha256": hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), "task_spec_sha256": _digest({"arguments": args}),
             "policy_sha256": _digest({"kind": "experiment_script", "ledger_head": now, "files_already_changed": before}), "repo": "cainstudio/cain-42-rsi-x", "commit": _git("rev-parse", "HEAD").strip(), "generation": None, "parent_generation": None}
    try:
        auth = gov.SignedApprover(ledger, folder / "approvals").approve(gov.EXECUTE, scope, {"script": name, "arguments": args, "ledger_head": now, "files_already_changed": before})
    except gov.ApprovalDenied as exc:
        print(f"ledger head, keep it somewhere else: {ledger.head}", file=sys.stderr)
        raise PermissionError(f"script_refused:approval_needed, sign {folder / 'approvals' / str(exc).split(':')[-1]}.request.json") from None
    run = f"script-{uuid.uuid4().hex}"; ledger.begin_execution(auth, execution_id=run, bound_head=now, **scope)
    print(f"approved start recorded, ledger head: {ledger.head}", file=sys.stderr)

    def finish(code):
        after = _files(); body = {"schema": "rsix.script_receipt.v1", "receipt_id": uuid.uuid4().hex, "candidate": {"id": scope["candidate_id"], "code_sha256": scope["candidate_code_sha256"]}, "task": {"task_spec_sha256": scope["task_spec_sha256"]},
                "policy": {"sha256": scope["policy_sha256"]}, "evaluator_commit": scope["commit"], "generation": None, "parent_generation": None,
                "execution": {"authorization": {"execution_id": run, "authorization_id": auth["authorization_id"]}, "n_failures": int(code != 0)}, "result": {"arguments": args, "exit_code": code, "files_written": {k: v for k, v in after.items() if before.get(k) != v}}}
        state = ledger.finish_execution(run, {**body, "receipt_hash": _digest(body)}); print(f"{state.lower()}, ledger head: {ledger.head}", file=sys.stderr); return state
    return run, ledger.head, finish


def approved_child(name, args):
    """True if the parent process used an approval for exactly this script, these arguments and this commit, and the start is still open."""
    from . import authorization as gov
    run = os.environ.get("RSIX_SCRIPT_RUN")
    if not run:
        return False
    ledger = gov.AuthorizationLedger(Path(os.environ["RSIX_SCRIPT_LEDGER_DIR"]) / "scripts.sqlite3", approver_public_key=approver_key(os.environ["RSIX_APPROVER_PUBLIC_KEY_FILE"]), expected_head=os.environ.get("RSIX_SCRIPT_LEDGER_HEAD") or "0")
    data = ledger.export(); row = next((e for e in data["executions"] if e["execution_id"] == run), None)
    if not row or row["state"] != "STARTED" or row["owner"] != gov._process_identity(os.getppid()):
        raise PermissionError("script_refused:no_open_start_by_the_parent_process")
    scope = json.loads(next(a["auth_json"] for a in data["authorizations"] if a["authorization_id"] == row["authorization_id"]))["scope"]
    if (scope["candidate_id"], scope["candidate_code_sha256"], scope["task_spec_sha256"], scope["commit"]) != (f"script:{name}", hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), _digest({"arguments": args}), _git("rev-parse", "HEAD").strip()):
        raise PermissionError("script_refused:start_was_approved_for_something_else")
    return True


def guard():
    """Called on the first import of `improver`."""
    main = getattr(sys.modules.get("__main__"), "__file__", None)
    if not main or multiprocessing.parent_process() is not None:      # worker processes belong to a start that was already checked
        return
    name, args = needs_approval(main, sys.argv[1:]), sys.argv[1:]
    if not name:
        return
    try:
        if approved_child(name, args):
            return
        run, head, finish = permit(name, args)
        child = subprocess.Popen([sys.executable, *sys.orig_argv[1:]], env={**os.environ, "RSIX_SCRIPT_RUN": run, "RSIX_SCRIPT_LEDGER_HEAD": head})
        while True:
            try:
                code = child.wait(); break
            except KeyboardInterrupt:      # the child gets it too; wait for its end and record it
                continue
        finish(code)
    except (PermissionError, OSError, ValueError, LookupError, subprocess.SubprocessError) as exc:      # AuthorizationError is a ValueError
        print(f"{name}: {exc}", file=sys.stderr); raise SystemExit(3) from None
    raise SystemExit(code if code >= 0 else 128 - code)
