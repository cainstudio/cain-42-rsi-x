"""The check inside the calculation: without a permit nothing is generated or evaluated, whoever calls the function.

Every function of the engine that generates or evaluates starts with `require()`. Two situations are accepted, everything else is refused:

  1. This process belongs to a campaign that scripts/campaign_run.py started. A variable only says where to look. The ledger is read again, its
     history is checked, the approver's signature is checked with the key in governance/trust.json, the start must still be open, the launcher
     must be alive and above this process, and the running program must be the approved one.
  2. The process is one of the two checks in governance/allowed_checks.json: the replay of the two published campaigns and the rename test. It must be
     this repository's own file, with the SHA-256 given there, started with exactly `python -I -S -B <full path>`: not interactive, no variables, no
     start files, no planted modules. The files the checks depend on are fixed there too, and so is the largest amount of work.

There is no variable, argument or test setting that turns this off. Not covered: code that changes these files, replaces this module in memory or
brings an engine, a Python or a system library of its own. Such a run has no receipt that verification/campaign_receipt_verifier.py accepts.
"""
from __future__ import annotations
import fcntl, hashlib, json, multiprocessing, os, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_state = {}


class NoPermit(PermissionError):
    pass


def _stat(pid):
    """(parent, start time) of a running process, else None."""
    try:
        f = Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()
        return None if f[0] in ("Z", "X") else (int(f[1]), f[19])
    except (OSError, IndexError, ValueError):
        return None


def identity(pid) -> str | None:
    s = _stat(pid)
    return f"{Path('/proc/sys/kernel/random/boot_id').read_text().strip()}:{pid}:{s[1]}" if s else None


def alive(owner: str) -> bool:
    return identity(int(owner.split(":")[1])) == owner


def descends_from(owner: str) -> bool:
    pid = os.getpid()
    for _ in range(64):
        s = _stat(pid)
        if not s or s[0] <= 1:
            return False
        pid = s[0]
        if identity(pid) == owner:
            return True
    return False


def _command(pid) -> Path | None:
    """The program file with which the kernel says the process was started; None for `-c`, `-m`, standard input and the like."""
    try:
        args = Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="replace").split("\0")[1:-1]; at = 0
        while at < len(args) and args[at].startswith("-"):
            if args[at] == "-" or args[at].startswith(("-c", "-m")) or (not args[at].startswith("--") and set(args[at][1:]) & set("cm") and args[at][1] not in "XW"):
                return None
            at += 2 if args[at] in ("-X", "-W", "--check-hash-based-pycs") else 1
        return (Path(f"/proc/{pid}/cwd").resolve() / args[at]).resolve() if at < len(args) else None
    except (OSError, ValueError):
        return None


def program() -> Path | None:
    """The started program. What the process says about itself must agree with the kernel; a multiprocessing worker counts as its parent's program."""
    main = getattr(sys.modules.get("__main__"), "__file__", None)
    if not main:
        return None
    path, pid, found = Path(main).resolve(), os.getpid(), [_command(os.getpid())]
    while multiprocessing.parent_process() is not None and len(found) < 6 and (s := _stat(pid)) and s[0] > 1:
        pid = s[0]; found.append(_command(pid))
    return path if path in found else None


def _campaign():
    from . import campaign_gate as G
    folder, run = Path(os.environ["RSIX_CAMPAIGN_LEDGER"]), os.environ["RSIX_CAMPAIGN_RUN"]
    conn = sqlite3.connect(f"file:{folder / 'campaigns.sqlite3'}?mode=ro", uri=True, timeout=30)
    try:
        conn.row_factory = sqlite3.Row; conn.execute("BEGIN"); ledger, _, events = G.check_history(conn)
        row = conn.execute("SELECT * FROM executions JOIN tokens USING (authorization_id) WHERE execution_id=?", (run,)).fetchone()
    finally:
        conn.close()
    if not row or row["state"] != "STARTED":
        raise NoPermit("no_open_start")
    token = json.loads(row["token_json"]); G.check_signature(token); b = token["binding"]
    if b["ledger_id"] != ledger:
        raise NoPermit("token_of_another_ledger")
    if program() != (ROOT / b["target"]["entrypoint"]).resolve():
        raise NoPermit("another_program_was_approved")
    if not descends_from(row["owner"]):
        raise NoPermit("not_started_by_the_launcher")
    start = next(e["hash"] for e in events if json.loads(e["body_json"]).get("execution_id") == run)
    G.check_witness(token, json.loads(row["witness_json"] or "null"), start)
    return {"token": token, "owner": row["owner"], "meter": folder / "runs" / run / "meter", "limit": b["compute_ceiling"]["max_task_runs"]}


def _allowed_check():
    """The words of the start are compared as the kernel has them. Nothing is resolved: a relative name or a link could mean another file by now."""
    path = program(); sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest(); hint = ""
    try:
        words = Path("/proc/self/cmdline").read_bytes().decode().split("\0")[1:5]
        for check in json.loads((ROOT / "governance/allowed_checks.json").read_text())["checks"]:
            mine = ROOT / check["program"]
            if path == mine and words != ["-I", "-S", "-B", str(mine)]: hint = f": start it exactly as: python3 -I -S -B {mine}"
            elif path == mine and sha(mine) == check["sha256"] and all(sha(ROOT / n) == h for n, h in check["needs"].items()):
                return {"limit": check["max_task_runs"], "used": 0}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    raise NoPermit(f"no_campaign_without_authorization:{path.name if path else 'no program file'}{hint}: start campaigns with scripts/campaign_run.py")


def _find():
    if "RSIX_CAMPAIGN_RUN" in os.environ:
        try:
            return _campaign()
        except NoPermit:
            raise
        except Exception as exc:          # a damaged or missing ledger is a refusal, never a permit
            raise NoPermit(f"ledger_unusable:{type(exc).__name__}") from exc
    return _allowed_check()


def current() -> dict:
    """The permit of this process; found once, and again after a fork."""
    if _state.get("pid") != os.getpid():
        found = _find(); _state.clear(); _state.update(pid=os.getpid(), permit=found)
    return _state["permit"]


def require(task_runs: int = 0) -> None:
    """Refuse, or count `task_runs` units of work. A campaign's units are counted over all its processes."""
    p = current()
    if not task_runs:
        return
    if "token" not in p:
        p["used"] += task_runs
        if p["used"] > p["limit"]:
            raise NoPermit("too_much_work_for_a_check")
        return
    if not alive(p["owner"]):
        raise NoPermit("launcher_is_gone")
    if "fd" not in p:
        p["fd"] = os.open(p["meter"], os.O_WRONLY | os.O_APPEND)
    fcntl.flock(p["fd"], fcntl.LOCK_EX)
    try:
        used = os.fstat(p["fd"]).st_size; over = used + task_runs > p["limit"]
        os.write(p["fd"], b"." * (max(p["limit"] + 1 - used, 0) if over else task_runs))      # one more than allowed marks the campaign as failed for good
    finally:
        fcntl.flock(p["fd"], fcntl.LOCK_UN)
    if over:
        raise NoPermit("compute_ceiling_reached")
