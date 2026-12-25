"""Worker-only seccomp policy and receipt validation for live candidate runs."""
from __future__ import annotations

import ctypes
import errno
import hashlib
import json
import os
import re
import socket

LEVEL = "OS_ISOLATED_UNPRIVILEGED_SECCOMP"
POLICY = "rsix-linux-worker-v1"
CLASSIFICATION = "deny_list_defense_in_depth"
UID = 65534
NAMESPACES = ("user", "pid", "net", "mnt")
DENIED = (
    "socket", "connect", "bind", "listen", "accept", "accept4", "sendto", "sendmsg", "sendmmsg",
    "recvmsg", "recvmmsg", "ptrace", "process_vm_readv", "process_vm_writev", "execve", "execveat",
    "fork", "vfork", "clone", "clone3", "unshare", "setns", "mount", "umount2", "pivot_root", "chroot",
    "reboot", "kexec_load", "kexec_file_load", "init_module", "finit_module", "delete_module",
    "keyctl", "add_key", "request_key", "open", "openat", "openat2", "creat", "seccomp",
    "io_uring_setup", "io_uring_enter", "io_uring_register",
)
POLICY_SHA256 = hashlib.sha256(json.dumps({
    "id": POLICY, "classification": CLASSIFICATION, "deny_errno": errno.EPERM,
    "deny": DENIED, "prctl_denied": [22, 38],
}, sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()


class IsolationError(RuntimeError):
    pass


class _Arg(ctypes.Structure):
    _fields_ = [("arg", ctypes.c_uint), ("op", ctypes.c_uint),
                ("datum_a", ctypes.c_uint64), ("datum_b", ctypes.c_uint64)]


def _status(stream):
    stream.seek(0)
    return dict(line.split(":\t", 1) for line in stream.read().splitlines() if ":\t" in line)


def install(host_namespaces):
    kernel = os.uname().release
    if os.getuid() != UID or os.geteuid() != UID or os.getgid() != UID or os.getegid() != UID or os.getgroups():
        raise IsolationError("worker_identity")
    try:
        lib = ctypes.CDLL("libseccomp.so.2", use_errno=True)
        libc = ctypes.CDLL(None, use_errno=True)
    except OSError as exc:
        raise IsolationError("seccomp_library_unavailable") from exc
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    lib.seccomp_init.argtypes, lib.seccomp_init.restype = [ctypes.c_uint32], ctypes.c_void_p
    lib.seccomp_release.argtypes, lib.seccomp_release.restype = [ctypes.c_void_p], None
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add_array.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int,
                                           ctypes.c_uint, ctypes.POINTER(_Arg)]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    namespaces = {name: os.readlink(f"/proc/self/ns/{name}") for name in NAMESPACES}
    if namespaces.keys() != host_namespaces.keys() or any(
        namespaces[name] == host_namespaces[name] for name in NAMESPACES
    ):
        raise IsolationError("worker_namespaces")
    if any(not os.statvfs(path).f_flag & os.ST_RDONLY for path in ("/", "/usr", "/lib", "/lib64", "/app")):
        raise IsolationError("worker_mounts")
    for entry in os.listdir("/proc/self/fd"):
        if int(entry) > 2:
            try:
                os.close(int(entry))
            except OSError as exc:
                if exc.errno != errno.EBADF:
                    raise
    with open("/proc/self/status", encoding="ascii") as status:
        before = _status(status)
        if any(int(before[field], 16) for field in ("CapEff", "CapPrm", "CapInh", "CapAmb", "CapBnd")):
            raise IsolationError("worker_capabilities")
        ctx = lib.seccomp_init(0x7FFF0000)
        if not ctx:
            raise IsolationError("seccomp_policy_creation")
        try:
            for name in (*DENIED, "prctl"):
                nr = lib.seccomp_syscall_resolve_name(name.encode("ascii"))
                if nr < 0:
                    raise IsolationError("seccomp_unknown_syscall")
                rules = [_Arg(0, 4, option, 0) for option in (22, 38)] if name == "prctl" else [None]
                for arg in rules:
                    if lib.seccomp_rule_add_array(ctx, 0x00050000 | errno.EPERM, nr, int(arg is not None),
                                                  ctypes.byref(arg) if arg is not None else None):
                        raise IsolationError("seccomp_policy_rule")
            if libc.prctl(38, 1, 0, 0, 0) != 0 or lib.seccomp_load(ctx) != 0:
                raise IsolationError("seccomp_installation")
        finally:
            lib.seccomp_release(ctx)
        after = _status(status)
    mode, nnp = libc.prctl(21, 0, 0, 0, 0), libc.prctl(39, 0, 0, 0, 0)
    count_before, count_after = int(before["Seccomp_filters"]), int(after["Seccomp_filters"])
    if mode != 2 or nnp != 1 or count_after != count_before + 1:
        raise IsolationError("seccomp_verification")
    try:
        with socket.socket():
            pass
    except OSError as exc:
        if exc.errno != errno.EPERM:
            raise IsolationError("seccomp_probe_unexpected") from exc
    else:
        raise IsolationError("seccomp_probe_allowed")
    try:
        fd = os.open("/proc/self/status", os.O_RDONLY)
    except OSError as exc:
        if exc.errno != errno.EPERM:
            raise IsolationError("seccomp_probe_unexpected") from exc
    else:
        os.close(fd)
        raise IsolationError("seccomp_probe_allowed")
    return {"level": LEVEL, "policy": POLICY, "policy_sha256": POLICY_SHA256,
            "policy_classification": CLASSIFICATION, "uid": UID, "gid": UID, "groups": [],
            "read_only_mounts": True, "extra_fds": [], "kernel": kernel,
            "cap_eff": after["CapEff"], "pid": os.getpid(), "namespaces": namespaces,
            "seccomp_mode": mode, "no_new_privs": nnp, "filters_before": count_before,
            "filters_after": count_after, "socket_errno": errno.EPERM, "open_errno": errno.EPERM}


def verify_runtime(runtime, host_namespaces):
    if not isinstance(runtime, dict) or set(host_namespaces) != set(NAMESPACES):
        raise IsolationError("runtime_evidence_missing")
    expected = {"level": LEVEL, "policy": POLICY, "policy_sha256": POLICY_SHA256,
                "policy_classification": CLASSIFICATION, "uid": UID, "gid": UID, "groups": [],
                "read_only_mounts": True, "extra_fds": [],
                "seccomp_mode": 2, "no_new_privs": 1, "socket_errno": errno.EPERM, "open_errno": errno.EPERM}
    for key, value in expected.items():
        if type(runtime.get(key)) is not type(value) or runtime[key] != value:
            raise IsolationError("runtime_evidence_mismatch")
    try:
        first, last = runtime["filters_before"], runtime["filters_after"]
        ns = runtime["namespaces"]
        if (type(runtime["pid"]) is not int or runtime["pid"] < 1
                or runtime["cap_eff"] != "0000000000000000"
                or type(first) is not int or type(last) is not int or first < 0 or last != first + 1
                or set(ns) != set(NAMESPACES)
                or not isinstance(runtime["kernel"], str) or not runtime["kernel"]
                or any(not isinstance(ns[name], str) or not isinstance(host_namespaces[name], str)
                       or not re.fullmatch(rf"{name}:\[[0-9]+\]", ns[name])
                       or not re.fullmatch(rf"{name}:\[[0-9]+\]", host_namespaces[name])
                       or ns[name] == host_namespaces[name] for name in NAMESPACES)):
            raise IsolationError("runtime_evidence_mismatch")
    except (KeyError, TypeError) as exc:
        raise IsolationError("runtime_evidence_missing") from exc
