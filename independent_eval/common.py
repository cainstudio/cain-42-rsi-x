"""Shared primitives: canonical encoding, Ed25519 (openssl CLI), safe file I/O, local RPC."""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
import re
import socket
import socketserver
import stat
import struct
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from governance.receipt import canonical_json

MAX_REQUEST = 1 << 20
MAX_RESPONSE = 1 << 26
HEX64 = re.compile(r"^[0-9a-f]{64}$")
BLIND = re.compile(r"^c[0-9a-f]{16}$")
TASK = re.compile(r"^t[0-9]{3,5}$")
SPLIT = re.compile(r"^(calibration|confirmatory|transfer)$")


class Denied(Exception):
    """Fail-closed refusal with a stable machine-readable reason."""

    def __init__(self, reason: str, **details: Any):
        super().__init__(reason)
        self.reason = reason
        self.details = details


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(obj: Any) -> str:
    return sha256(canonical_json(obj))


# --------------------------------------------------------------------------- signing
def _memfd(data: bytes) -> int:
    fd = os.memfd_create("rsix", 0)
    os.write(fd, data) if data else None
    os.lseek(fd, 0, os.SEEK_SET)
    return fd


def _openssl(args: List[str], fds: Tuple[int, ...] = ()) -> subprocess.CompletedProcess:
    return subprocess.run(["openssl", *args], capture_output=True, pass_fds=fds, timeout=30)


def gen_key(path: Path) -> str:
    """Create an Ed25519 private key at path (0600) and return the public PEM."""
    old = os.umask(0o077)
    try:
        r = _openssl(["genpkey", "-algorithm", "ed25519", "-out", str(path)])
    finally:
        os.umask(old)
    if r.returncode:
        raise RuntimeError("keygen failed")
    return _openssl(["pkey", "-in", str(path), "-pubout"]).stdout.decode()


def sign_record(rtype: str, body: Dict[str, Any], signer: str, key_path: Path) -> Dict[str, Any]:
    msg = _memfd(canonical_json({"type": rtype, "signer": signer, "body": body}))
    try:
        r = _openssl(["pkeyutl", "-sign", "-rawin", "-inkey", str(key_path), "-in", f"/dev/fd/{msg}"], (msg,))
    finally:
        os.close(msg)
    if r.returncode or len(r.stdout) != 64:
        raise RuntimeError("signing failed")
    return {"type": rtype, "signer": signer, "body": body, "signature": r.stdout.hex()}


def verify_record(rec: Any, rtype: str, signer: str, trust: Dict[str, str]) -> Dict[str, Any]:
    """Return the body iff rec is a valid rtype record signed by the pinned key of signer."""
    if not isinstance(rec, dict) or set(rec) != {"type", "signer", "body", "signature"}:
        raise Denied("malformed_record")
    if rec["type"] != rtype or rec["signer"] != signer or not isinstance(rec["body"], dict):
        raise Denied("record_type_or_signer_mismatch")
    if signer not in trust:
        raise Denied("signer_not_trusted")
    try:
        sig = bytes.fromhex(rec["signature"])
    except (TypeError, ValueError):
        raise Denied("invalid_signature")
    fds = [_memfd(canonical_json({"type": rtype, "signer": signer, "body": rec["body"]})),
           _memfd(sig), _memfd(trust[signer].encode())]
    try:
        r = _openssl(["pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", f"/dev/fd/{fds[2]}",
                      "-sigfile", f"/dev/fd/{fds[1]}", "-in", f"/dev/fd/{fds[0]}"], tuple(fds))
    finally:
        for fd in fds:
            os.close(fd)
    if len(sig) != 64 or r.returncode != 0:
        raise Denied("invalid_signature")
    return rec["body"]


# --------------------------------------------------------------------------- files
def safe_read(path: Path, owner_uid: Optional[int] = None, limit: int = MAX_RESPONSE) -> bytes:
    """Read a regular, singly linked file without following a final symlink."""
    try:
        fd = os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError as exc:
        raise Denied("unreadable_file", errno=exc.errno)
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:  # before fdopen, which raises on a directory
        os.close(fd)
        raise Denied("not_a_plain_file")
    with os.fdopen(fd, "rb") as f:
        if owner_uid is not None and st.st_uid != owner_uid:
            raise Denied("wrong_file_owner")
        if st.st_size > limit:
            raise Denied("file_too_large")
        return f.read(limit + 1)


def write_once(path: Path, obj: Any, mode: int = 0o640) -> None:
    """Durably publish JSON at path. Refuses to overwrite."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as f:
        os.fchmod(f.fileno(), mode)
        f.write(json.dumps(obj, sort_keys=True, indent=1).encode())
        f.flush()
        os.fsync(f.fileno())
    try:
        os.link(tmp, path)  # atomic and fails if path exists
    except FileExistsError:
        raise Denied("output_already_exists", name=path.name)
    finally:
        os.unlink(tmp)


def load_json(path: Path, owner_uid: Optional[int] = None) -> Any:
    try:
        return json.loads(safe_read(path, owner_uid))
    except (ValueError, RecursionError):
        raise Denied("malformed_json")


def tree_hash(root: Path) -> str:
    """Hash of every file in a staged code tree, by relative path."""
    out = []
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise Denied("symlink_in_code_tree")
        if p.is_file():
            out.append([str(p.relative_to(root)), sha256(p.read_bytes())])
    return digest(out)


def harden() -> None:
    """No core dumps, not ptrace-attachable by same-uid processes, no privilege gain."""
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl(4, 0, 0, 0, 0)   # PR_SET_DUMPABLE
    libc.prctl(38, 1, 0, 0, 0)  # PR_SET_NO_NEW_PRIVS


# --------------------------------------------------------------------------- context
class Ctx:
    """Paths, pinned keys and uids for one deployment, as seen by one role."""

    def __init__(self, state: str, role: str):
        self.state = Path(state)
        self.role = role
        self.config = load_json(self.state / "trust/config.json", 0)
        self.trust = load_json(self.state / "trust/trust.json", 0)
        self.uids = self.config["uids"]
        self.roles = {v: k for k, v in self.uids.items()}
        self.code = self.state / "code"
        self.key = self.state / "private" / role / "key.pem"

    def private(self) -> Path:
        return self.state / "private" / self.role

    def exchange(self, role: Optional[str] = None) -> Path:
        return self.state / "exchange" / (role or self.role)

    def sock(self, service: str) -> str:
        return str(self.state / "run" / service / "sock")

    def sign(self, rtype: str, body: Dict[str, Any]) -> Dict[str, Any]:
        return sign_record(rtype, body, self.role, self.key)

    def read_signed(self, role: str, name: str, rtype: str) -> Dict[str, Any]:
        rec = load_json(self.exchange(role) / name, self.uids[role])
        return verify_record(rec, rtype, role, self.trust)

    def rules(self) -> Tuple[Dict[str, Any], str]:
        raw = (self.code / "independent_eval/SCORING_RULES.json").read_bytes()
        return json.loads(raw), sha256(raw)


# --------------------------------------------------------------------------- RPC
class Client:
    def __init__(self, path: str, timeout: float = 60.0):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.settimeout(timeout)
        self.s.connect(path)
        self.f = self.s.makefile("rb")

    def raw(self, line: bytes) -> Dict[str, Any]:
        self.s.sendall(line + b"\n")
        resp = self.f.readline(MAX_RESPONSE)
        if not resp.endswith(b"\n"):
            raise ConnectionError("service closed the connection")
        return json.loads(resp)

    def call(self, op: str, **kw: Any) -> Any:
        r = self.raw(json.dumps({"op": op, **kw}).encode())
        if not r.get("ok"):
            raise Denied(r.get("error", "unknown"), **r.get("details", {}))
        return r["result"]

    def close(self) -> None:
        self.f.close()
        self.s.close()


def serve(sock_path: str, dispatch: Callable[[int, Dict[str, Any]], Any],
          on_denied: Callable[[int, str, str], None], on_fatal: Callable[[BaseException], None]) -> None:
    class Handler(socketserver.StreamRequestHandler):
        timeout = 120

        def handle(self) -> None:
            raw = self.request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
            _, uid, _ = struct.unpack("3i", raw)
            while True:
                try:
                    line = self.rfile.readline(MAX_REQUEST + 1)
                except OSError:
                    return
                if not line:
                    return
                op = "?"
                try:
                    if not line.endswith(b"\n"):
                        raise Denied("request_too_large")
                    try:
                        req = json.loads(line)
                    except (ValueError, RecursionError):
                        raise Denied("malformed_request")
                    if not isinstance(req, dict) or not isinstance(req.get("op"), str):
                        raise Denied("malformed_request")
                    op = req["op"][:64]
                    resp = {"ok": True, "result": dispatch(uid, req)}
                except Denied as d:
                    resp = {"ok": False, "error": d.reason, "details": d.details}
                    try:
                        on_denied(uid, op, d.reason)
                    except BaseException as exc:
                        on_fatal(exc)
                except (KeyError, TypeError, ValueError, AttributeError) as exc:
                    resp = {"ok": False, "error": "malformed_request", "details": {}}
                    try:
                        on_denied(uid, op, f"malformed_request:{type(exc).__name__}")
                    except BaseException as exc2:
                        on_fatal(exc2)
                except BaseException as exc:
                    on_fatal(exc)
                    return
                try:
                    self.wfile.write(json.dumps(resp).encode() + b"\n")
                except OSError:
                    return
                if resp.get("error") == "request_too_large":
                    return

    class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
        daemon_threads = True
        request_queue_size = 64

    try:
        os.unlink(sock_path)
    except FileNotFoundError:
        pass
    with Server(sock_path, Handler) as srv:
        os.chmod(sock_path, 0o666)  # reachable by every uid so refusals are logged; ACL is SO_PEERCRED
        srv.serve_forever()
