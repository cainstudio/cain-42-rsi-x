"""Single fail-closed launcher for the RSI-X Python candidate worker."""
from __future__ import annotations

import hashlib
import os
import secrets
import select
import signal
import subprocess
import sys
import time
from contextlib import ExitStack, suppress
from datetime import datetime, timezone
from pathlib import Path

from improver.evaluation_engine.security_profile import make_attested_receipt
from improver.invention_engine.isolation import LEVEL, NAMESPACES, UID, IsolationError, verify_runtime
from improver.invention_engine.worker import LIMITS, REQUEST_LIMIT, canonical, strict_json

FILES = ("worker.py", "sandbox.py", "isolation.py")
FRAME_LIMIT = 256 * 1024
WALL_TIMEOUT = 15
BWRAP = Path("/usr/bin/bwrap")
ROOT = Path(__file__).resolve().parents[2]
CONTROLS = ("bubblewrap", "namespaces", "identity", "read_only_mounts", "no_extra_fds",
            "no_new_privs", "seccomp", "resource_limits", "bounded_protocol", "timeout")
EXECUTION_POLICY = {"id": "rsix-local-execution-v2", "required_profile": LEVEL,
                    "controls": list(CONTROLS), "wall_timeout_seconds": WALL_TIMEOUT}


def _process(host):
    if sys.platform != "linux" or not BWRAP.is_file():
        raise IsolationError("bubblewrap_unavailable")
    if os.geteuid() == 0:
        identity = {"user": UID, "group": UID, "extra_groups": ()}
    elif os.geteuid() == os.getegid() == UID and not os.getgroups():
        identity = {}
    else:
        raise IsolationError("host_worker_identity_unavailable")
    command = [str(BWRAP), "--unshare-all", "--unshare-user", "--disable-userns", "--uid", str(UID),
               "--gid", str(UID), "--cap-drop", "ALL", "--clearenv", "--setenv", "LC_ALL", "C",
               "--die-with-parent", "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib",
               "--ro-bind", "/lib64", "/lib64", "--proc", "/proc"]
    with ExitStack() as stack:
        files = [stack.enter_context(Path(__file__).with_name(name).open("rb")) for name in FILES]
        for name, stream in zip(FILES, files, strict=True):
            command.extend(("--perms", "0444", "--ro-bind-data", str(stream.fileno()),
                            f"/app/improver/invention_engine/{name}"))
        command.extend(("--remount-ro", "/", "--chdir", "/", "--", "/usr/bin/python3", "-I", "-B", "-S",
                        "/app/improver/invention_engine/worker.py", "--parent-namespaces", canonical(host).decode()))
        return subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, env={}, cwd="/", start_new_session=True,
                                pass_fds=tuple(stream.fileno() for stream in files), **identity)


def _remaining(end):
    remaining = end - time.monotonic()
    if remaining <= 0:
        raise IsolationError("worker_timeout")
    return remaining


def _frame(proc, buf, end):
    fd = proc.stdout.fileno()
    while b"\n" not in buf:
        if not select.select([fd], [], [], _remaining(end))[0]:
            raise IsolationError("worker_timeout")
        data = os.read(fd, FRAME_LIMIT + 1 - len(buf))
        if not data:
            raise IsolationError("worker_closed")
        buf.extend(data)
        if len(buf) > FRAME_LIMIT:
            raise IsolationError("worker_oversized_frame")
    raw, rest = buf.split(b"\n", 1)
    buf[:] = rest
    try:
        message = strict_json(raw.decode("utf-8"))
    except (ValueError, RecursionError) as exc:
        raise IsolationError("worker_malformed_frame") from exc
    if type(message) is not dict:
        raise IsolationError("worker_malformed_frame")
    return message


def _send(proc, raw, end):
    fd = proc.stdin.fileno()
    os.set_blocking(fd, False)
    data = memoryview(raw)
    while data:
        if not select.select([], [fd], [], _remaining(end))[1]:
            raise IsolationError("worker_timeout")
        try:
            data = data[os.write(fd, data):]
        except BlockingIOError:
            continue


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def worker_request(payload, seeds):
    """What the worker is told: the code and the size of each task. No task id, no hidden values, no evaluation seed."""
    return {"version": 2, "execution_id": payload["execution_id"], "code": payload["code"], "timeout_s": payload["timeout_s"],
            "required": payload["required"],
            "tasks": [{"n": t["n"], "budget": t["budget"], "rng_seed": s} for t, s in zip(payload["tasks"], seeds, strict=True)]}


def _oracles(payload):
    """The hidden task values and their noise stay in this process."""
    from improver.evaluation_engine.evaluator import Task, make_oracle
    oracles, seeds = [], []
    for task in payload["tasks"]:
        oracle, rng = make_oracle(Task(**task), payload["seed"], payload["mechanism_id"], payload.get("pairing"))
        seeds.append(rng.randrange(2**31))  # drawn first, so results equal those of earlier stages
        oracles.append(oracle)
    return oracles, seeds


def _serve(proc, buf, end, oracles):
    """Answer pulls until the worker sends its final message. The budget is enforced here."""
    current = 0
    while True:
        message = _frame(proc, buf, end)
        if set(message) != {"task", "pull"}:
            return message
        index, arm = message["task"], message["pull"]
        if (type(index) is not int or not current <= index < len(oracles) or type(arm) is not int
                or not 0 <= arm < oracles[index].task.n or oracles[index].used >= oracles[index].task.budget):
            raise IsolationError("worker_protocol")
        current = index
        _send(proc, canonical({"reward": oracles[index].pull(arm)}) + b"\n", end)


def _rows(payload, oracles, choices):
    if type(choices) is not list or len(choices) != len(oracles):
        raise IsolationError("receipt_coverage")
    rows = []
    for task, oracle, choice in zip(payload["tasks"], oracles, choices, strict=True):
        if type(choice) is not int or not 0 <= choice < task["n"]:
            raise IsolationError("receipt_row")
        choice = oracle.real(choice)
        quality, best = task["qualities"][choice], max(task["qualities"])
        rows.append({"uid": task["uid"], "domain": task["domain"], "choice": choice, "quality": quality, "best": best,
                     "regret": best - quality, "used": oracle.used, "budget": task["budget"],
                     "normalized": quality / best if best > 0 else 0.0})
    return rows


def verify_receipt(receipt, wire, choices, host_namespaces, ready):
    if type(receipt) is not dict:
        raise IsolationError("receipt_missing")
    verify_runtime(receipt.get("runtime"), host_namespaces)
    expected = {"version": 2, "scope": "evaluation_only", "execution_id": wire["execution_id"], "required": LEVEL,
                "runtime": ready["runtime"], "limits": LIMITS,
                "source_sha256": hashlib.sha256(wire["code"].encode("utf-8")).hexdigest(),
                "request_sha256": digest(wire), "choices_sha256": digest(choices), "status": "completed"}
    if canonical(receipt) != canonical(expected):
        raise IsolationError("receipt_mismatch")


def implementation_hashes():
    paths = [f"improver/invention_engine/{name}" for name in (*FILES, "launch.py")]
    paths.append("improver/evaluation_engine/evaluator.py")
    paths.append("improver/evaluation_engine/security_profile.py")
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in paths}


def implementation_commit(implementation=None):
    command = ["/usr/bin/git", "rev-parse", "--verify", "HEAD"]
    try:
        result = subprocess.run(command, cwd=ROOT, env={"PATH": "/usr/bin:/bin"}, check=True,
                                capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise IsolationError("implementation_commit_unavailable") from exc
    if len(result) != 40 or any(c not in "0123456789abcdef" for c in result):
        raise IsolationError("implementation_commit_unavailable")
    if implementation is not None:
        for path, expected in implementation.items():
            try:
                blob = subprocess.run(["/usr/bin/git", "cat-file", "blob", f"{result}:{path}"],
                                      cwd=ROOT, env={"PATH": "/usr/bin:/bin"}, check=True,
                                      capture_output=True, timeout=3).stdout
            except (OSError, subprocess.SubprocessError) as exc:
                raise IsolationError("implementation_commit_unavailable") from exc
            if hashlib.sha256(blob).hexdigest() != expected:
                raise IsolationError("implementation_commit_mismatch")
    return result


def execute(payload, *, required, authorize=None):
    if required != LEVEL:
        raise IsolationError("isolation_downgrade_refused")
    payload = {"generation": None, "parent_generation": None, **payload,
               "version": 2, "required": required, "execution_id": secrets.token_hex(16)}
    generation, parent = payload["generation"], payload["parent_generation"]
    if (any(value is not None and (type(value) is not str or not value) for value in (generation, parent))
            or (parent is not None and (generation is None or parent == generation))):
        raise IsolationError("execution_generation_invalid")
    request_hash = digest(payload)
    try:
        authorized = callable(authorize) and authorize(request_hash) is True
    except Exception as exc:
        raise IsolationError("authorization_unavailable") from exc
    if not authorized:
        raise IsolationError("authorization_required")
    try:
        oracles, seeds = _oracles(payload)
        wire = worker_request(payload, seeds)
    except (KeyError, TypeError, ValueError) as exc:
        raise IsolationError("request_malformed") from exc
    data = canonical(wire) + b"\n"
    if len(data) > REQUEST_LIMIT:
        raise IsolationError("request_too_large")
    if sys.platform != "linux" or not BWRAP.is_file():
        raise IsolationError("bubblewrap_unavailable")
    try:
        host = {name: os.readlink(f"/proc/self/ns/{name}") for name in NAMESPACES}
        implementation = implementation_hashes()
        commit = implementation_commit(implementation)
    except OSError as exc:
        raise IsolationError("worker_prerequisites_unavailable") from exc
    try:
        proc = _process(host)
    except OSError as exc:
        raise IsolationError("worker_launch_failed") from exc
    end = time.monotonic() + WALL_TIMEOUT
    buf = bytearray()
    try:
        ready = _frame(proc, buf, end)
        if ready.get("ok") is False:
            code = ready.get("error")
            allowed = {"worker_identity", "worker_capabilities", "worker_initialization",
                       "seccomp_library_unavailable", "seccomp_policy_creation", "seccomp_policy_rule",
                       "seccomp_unknown_syscall", "seccomp_installation", "seccomp_verification",
                       "seccomp_probe_unexpected", "seccomp_probe_allowed", "worker_namespaces",
                       "worker_mounts", "worker_inherited_descriptor", "worker_resource_limits"}
            raise IsolationError(code if isinstance(code, str) and code in allowed else "worker_startup_failed")
        if (set(ready) != {"ready", "runtime", "limits"} or type(ready["ready"]) is not int
                or ready["ready"] != 1 or ready["limits"] != LIMITS or buf):
            raise IsolationError("worker_startup_failed")
        verify_runtime(ready["runtime"], host)
        _send(proc, data, end)
        response = _serve(proc, buf, end, oracles)
        if set(response) != {"ok", "choices", "receipt"} or response["ok"] is not True:
            raise IsolationError("worker_rejected")
        proc.stdin.close()
        exit_status = proc.wait(timeout=_remaining(end))
        if exit_status != 0:
            raise IsolationError("worker_exit_nonzero")
        if buf or os.read(proc.stdout.fileno(), 1):
            raise IsolationError("worker_trailing_output")
        verify_receipt(response["receipt"], wire, response["choices"], host, ready)
        rows = _rows(payload, oracles, response["choices"])
        evidence = {"receipt": response["receipt"], "startup": ready, "parent_namespaces": host,
                    "implementation": implementation, "task_sha256": [digest(t) for t in payload["tasks"]],
                    "bubblewrap": "activated", "wall_timeout_seconds": WALL_TIMEOUT,
                    "worker_exit_status": exit_status,
                    "authorization": {"source": "trusted_local_callback", "request_sha256": request_hash},
                    "execution_policy": {"id": EXECUTION_POLICY["id"], "sha256": digest(EXECUTION_POLICY)},
                    "outcome": "completed_before_deadline", "schema": "rsix-execution-v2",
                    "profile": {"required": required, "actual": LEVEL, "controls_required": list(CONTROLS),
                                "controls_established": list(CONTROLS), "controls_failed": [], "rejection": None},
                    "created_at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
                    "evaluator_commit": commit, "worker_commit": commit}
        evidence["receipt_sha256"] = digest(evidence)
        try:
            receipt = make_attested_receipt(evidence, payload, rows)
        except Exception as exc:
            raise IsolationError("receipt_generation_failed") from exc
        return rows, receipt
    except subprocess.TimeoutExpired as exc:
        raise IsolationError("worker_timeout") from exc
    except (OSError, ValueError) as exc:
        raise IsolationError("worker_io_failed") from exc
    finally:
        if proc.poll() is None:
            with suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()
        proc.stdin.close()
        proc.stdout.close()
