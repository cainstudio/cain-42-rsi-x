"""Linux-only execution boundary for the RSI-X Python mechanism grammar."""
from __future__ import annotations

import ast
import ctypes
import errno
import hashlib
import json
import math
import os
import platform
import select
import secrets
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import suppress
from pathlib import Path

SOURCE_LIMIT = 8192
WALL_SECONDS = 3
FRAME_LIMIT = 256
PROTOCOL_VERSION = 1
WORKER_UID = 65534
WORKER = Path(__file__).with_name("_sandbox_worker.py")
NODES = {
    ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Assign, ast.AugAssign, ast.For, ast.While,
    ast.If, ast.Break, ast.Return, ast.Expr, ast.Call, ast.keyword, ast.Attribute, ast.Name,
    ast.Constant, ast.Subscript, ast.Slice, ast.List, ast.Tuple, ast.Lambda, ast.ListComp, ast.comprehension,
    ast.IfExp, ast.Load, ast.Store, ast.Compare, ast.BinOp, ast.UnaryOp, ast.BoolOp,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.USub, ast.UAdd, ast.Not,
    ast.And, ast.Or, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
}


class SandboxRejected(RuntimeError):
    """A stable failure classification; rejected runs never yield a score."""


def validate_source(source: str) -> None:
    if type(source) is not str or len(source) > SOURCE_LIMIT or not source.isascii():
        raise SandboxRejected("invalid_source")
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        raise SandboxRejected("invalid_syntax") from exc
    if (len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef)
            or tree.body[0].name != "choose_arm"
            or [a.arg for a in tree.body[0].args.args] != ["n_arms", "budget", "pull", "rng"]):
        raise SandboxRejected("invalid_entrypoint")
    for i, node in enumerate(ast.walk(tree)):
        if i >= 768 or type(node) not in NODES:
            raise SandboxRejected("unsupported_syntax")
        if isinstance(node, ast.FunctionDef) and (node.decorator_list or node.returns
                                                 or getattr(node, "type_params", ())):
            raise SandboxRejected("unsupported_function")
        if isinstance(node, ast.arguments) and (node.posonlyargs or node.kwonlyargs or node.vararg
                                                or node.kwarg or node.defaults):
            raise SandboxRejected("unsupported_arguments")
        if isinstance(node, (ast.Name, ast.arg, ast.FunctionDef)):
            name = node.id if isinstance(node, ast.Name) else node.arg if isinstance(node, ast.arg) else node.name
            if name.startswith("_") or (isinstance(node, ast.arg) and node.annotation is not None):
                raise SandboxRejected("unsupported_identifier")
        if isinstance(node, ast.Attribute):
            allowed = {"math": {"sqrt", "log", "exp"}, "rng": {"random", "randrange"}, "alive": {"sort"}}
            if (not isinstance(node.value, ast.Name) or node.attr not in allowed.get(node.value.id, ())
                    or not isinstance(node.ctx, ast.Load)):
                raise SandboxRejected("unsupported_attribute")
        if isinstance(node, ast.Constant):
            if type(node.value) not in {int, float, bool} or not -65536 <= node.value <= 65536:
                raise SandboxRejected("invalid_constant")
        if isinstance(node, ast.keyword) and node.arg != "key":
            raise SandboxRejected("unsupported_keyword")


def _export_filter(fd: int) -> None:
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes, lib.seccomp_init.restype = [ctypes.c_uint32], ctypes.c_void_p
    lib.seccomp_release.argtypes, lib.seccomp_release.restype = [ctypes.c_void_p], None
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_export_bpf.argtypes = [ctypes.c_void_p, ctypes.c_int]
    ctx = lib.seccomp_init(0x7FFF0000)  # SCMP_ACT_ALLOW
    if not ctx:
        raise SandboxRejected("isolation_unavailable")
    try:
        for name in (
            b"socket", b"socketpair", b"clone", b"clone3", b"fork", b"vfork", b"ptrace",
            b"unshare", b"setns", b"mount", b"umount2", b"pivot_root", b"chroot", b"bpf",
            b"perf_event_open", b"io_uring_setup", b"process_vm_readv", b"process_vm_writev",
            b"keyctl", b"add_key", b"request_key", b"open_by_handle_at",
        ):
            nr = lib.seccomp_syscall_resolve_name(name)
            if nr < 0 or lib.seccomp_rule_add(ctx, 0x00050000 | errno.EPERM, nr, 0):
                raise SandboxRejected("isolation_unavailable")
        if lib.seccomp_export_bpf(ctx, fd):
            raise SandboxRejected("isolation_unavailable")
        os.lseek(fd, 0, os.SEEK_SET)
    finally:
        lib.seccomp_release(ctx)


def _command(fd: int, worker_fd: int) -> list[str]:
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise SandboxRejected("isolation_unavailable")
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    interpreter = f"/usr/bin/python{version}"
    stdlib = f"/usr/lib/python{version}"
    mounts = [interpreter, stdlib, "/lib64/ld-linux-x86-64.so.2"]
    mounts += [f"/usr/lib/x86_64-linux-gnu/{name}" for name in
               ("libc.so.6", "libm.so.6", "libz.so.1", "libexpat.so.1")]
    command = ["/usr/bin/bwrap", "--unshare-all", "--unshare-user", "--disable-userns",
               "--uid", "65534", "--gid", "65534", "--cap-drop", "ALL", "--clearenv",
               "--setenv", "LC_ALL", "C", "--die-with-parent", "--seccomp", str(fd)]
    for item in mounts:
        command.extend(("--ro-bind", item, item))
    command.extend(("--perms", "0444", "--ro-bind-data", str(worker_fd), "/worker.py",
                    "--remount-ro", "/", "--chdir", "/",
                    "--", interpreter, "-I", "-S", "-B", "/worker.py"))
    return command


def _launch(worker: Path = WORKER) -> subprocess.Popen:
    if os.geteuid() == 0:
        identity = {"user": WORKER_UID, "group": WORKER_UID, "extra_groups": ()}
    elif os.geteuid() == os.getegid() == WORKER_UID and not os.getgroups():
        identity = {}
    else:
        raise SandboxRejected("isolation_unavailable")
    try:
        with tempfile.TemporaryFile() as filter_file, worker.open("rb") as bootstrap:
            fd, worker_fd = filter_file.fileno(), bootstrap.fileno()
            _export_filter(fd)
            return subprocess.Popen(_command(fd, worker_fd), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, env={}, pass_fds=(fd, worker_fd), cwd="/",
                                    start_new_session=True, **identity)
    except (OSError, AttributeError) as exc:
        raise SandboxRejected("isolation_unavailable") from exc


def _read_frame(proc: subprocess.Popen, buffer: bytearray, end: float):
    while b"\n" not in buffer:
        remaining = end - time.monotonic()
        if remaining <= 0 or not select.select([proc.stdout], [], [], remaining)[0]:
            raise SandboxRejected("wall_timeout")
        chunk = os.read(proc.stdout.fileno(), FRAME_LIMIT + 1 - len(buffer))
        if not chunk:
            raise SandboxRejected("worker_closed")
        buffer.extend(chunk)
        if len(buffer) > FRAME_LIMIT:
            raise SandboxRejected("oversized_output")
    line, tail = buffer.split(b"\n", 1)
    buffer[:] = tail
    try:
        result = json.loads(line.decode("ascii"))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise SandboxRejected("malformed_output") from exc
    if type(result) is not list:
        raise SandboxRejected("malformed_output")
    return result


def _send(proc: subprocess.Popen, message) -> None:
    proc.stdin.write(json.dumps(message, ensure_ascii=True, allow_nan=False).encode("ascii") + b"\n")
    proc.stdin.flush()


def execute(source: str, n_arms: int, budget: int, pull, rng) -> int:
    validate_source(source)
    if type(n_arms) is not int or type(budget) is not int or not 1 <= n_arms <= 256 or not 1 <= budget <= 1024:
        raise SandboxRejected("invalid_input")
    proc = _launch()
    end = time.monotonic() + WALL_SECONDS
    buffer = bytearray()
    used = 0
    header = [PROTOCOL_VERSION, secrets.token_hex(16), hashlib.sha256(source.encode("ascii")).hexdigest()]
    try:
        try:
            ready = _read_frame(proc, buffer, end)
        except SandboxRejected as exc:
            raise SandboxRejected("isolation_unavailable") from exc
        if ready != ["ready", PROTOCOL_VERSION] or buffer:
            raise SandboxRejected("isolation_unavailable")
        _send(proc, [*header, source, n_arms, budget])
        for _ in range(8 * budget + 17):
            frame = _read_frame(proc, buffer, end)
            if not frame or type(frame[0]) is not int or frame[:3] != header:
                raise SandboxRejected("identity_mismatch")
            frame = frame[3:]
            if len(frame) == 1 and frame[0] in ("memory_limit", "worker_error", "invalid_result"):
                raise SandboxRejected(frame[0])
            if len(frame) == 2 and type(frame[1]) is int:
                operation, arg = frame
                if operation == "result" and 0 <= arg < n_arms:
                    proc.stdin.close()
                    if proc.wait(timeout=max(0, end - time.monotonic())) != 0:
                        raise SandboxRejected("worker_error")
                    if buffer or proc.stdout.read(1):
                        raise SandboxRejected("trailing_output")
                    return arg
                if operation == "pull" and 0 <= arg < n_arms and used < budget:
                    used += 1
                    observation = pull(arg)
                    if type(observation) not in (int, float) or not math.isfinite(observation):
                        raise SandboxRejected("invalid_observation")
                    _send(proc, [*header, observation])
                    continue
                if operation == "randrange" and 1 <= arg <= n_arms:
                    _send(proc, [*header, rng.randrange(arg)])
                    continue
            if frame == ["random"]:
                _send(proc, [*header, rng.random()])
                continue
            raise SandboxRejected("invalid_worker_request")
        raise SandboxRejected("rpc_budget_exceeded")
    except subprocess.TimeoutExpired as exc:
        raise SandboxRejected("wall_timeout") from exc
    except (OSError, ValueError) as exc:
        raise SandboxRejected("protocol_failure") from exc
    finally:
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        proc.wait()
        with suppress(OSError):
            proc.stdin.close()
        proc.stdout.close()
