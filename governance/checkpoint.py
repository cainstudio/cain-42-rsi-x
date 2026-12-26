"""Terminal commitments for the audit ledger, kept outside the ledger by a separate process.

The authority remembers the head of each ledger and only moves forward. It signs the current head together
with a nonce chosen by the asker, so an old checkpoint cannot be passed off as the current one.

  python3 -m governance.checkpoint --state DIR --key KEY --socket PATH --writer-uid UID

Run it under a uid, and preferably on a host, that the ledger writer does not control. On the same host
under the same administrator it catches rollback by the ledger writer, but not by that administrator.
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import secrets
import socket
import socketserver
import struct
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .receipt import AuthorizationError, canonical_json
from .signing import TrustStore, key_id, public_key, sign

RTYPE = "cain42.ledger_checkpoint.v1"
HEX64 = re.compile(r"^[0-9a-f]{64}$")
LEDGER_ID = re.compile(r"^L[0-9a-f]{32}$")
ZERO = "0" * 64


class CheckpointAuthority:
    def __init__(self, state_dir: str | Path, key_path: str | Path):
        self.dir, self.key = Path(state_dir), Path(key_path)
        self.kid = key_id(public_key(self.key))
        self.path = self.dir / "heads.jsonl"
        self.lock = threading.Lock()
        self.lockfile = (self.dir / "lock").open("w")
        try:
            fcntl.flock(self.lockfile, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise AuthorizationError("checkpoint_state_in_use")
        self.heads: Dict[str, List[str]] = {}
        raw = self.path.read_bytes() if self.path.exists() else b""
        good, _, torn = raw.rpartition(b"\n")
        for line in good.splitlines():
            try:
                e = json.loads(line)
                hs = self.heads.setdefault(e["ledger_id"], [])
                if e["seq"] != len(hs) or not HEX64.match(e["head"]):
                    raise ValueError
                hs.append(e["head"])
            except (ValueError, KeyError, TypeError):
                raise AuthorizationError("checkpoint_state_corrupt")
        if torn:  # an unacknowledged write
            os.truncate(self.path, len(good) + 1 if good else 0)

    def close(self) -> None:
        self.lockfile.close()

    def advance(self, ledger_id: str, seq: int, prev: str, head: str) -> Dict[str, Any]:
        if not (isinstance(ledger_id, str) and LEDGER_ID.match(ledger_id) and type(seq) is int
                and isinstance(head, str) and HEX64.match(head)):
            raise AuthorizationError("checkpoint_request_malformed")
        with self.lock:
            hs = self.heads.get(ledger_id, [])
            if 0 <= seq < len(hs) and hs[seq] == head:
                return {"seq": seq}  # a repeated, identical request
            if seq != len(hs) or prev != (hs[-1] if hs else ZERO):
                raise AuthorizationError("checkpoint_conflict", {"seq": seq, "anchored": len(hs)})
            with self.path.open("ab") as f:
                f.write(canonical_json({"ledger_id": ledger_id, "seq": seq, "head": head, "ts": time.time()}) + b"\n")
                f.flush()
                os.fsync(f.fileno())
            self.heads.setdefault(ledger_id, hs).append(head)
            return {"seq": seq}

    def current(self, ledger_id: str, nonce: str) -> Dict[str, Any]:
        with self.lock:
            hs = self.heads.get(ledger_id)
            if not hs:
                raise AuthorizationError("checkpoint_unknown_ledger")
            body = {"ledger_id": ledger_id, "seq": len(hs) - 1, "head": hs[-1], "nonce": str(nonce)[:128],
                    "issued_at_utc": time.time()}
        return {"body": body, "key_id": self.kid, "signature": sign(RTYPE, body, self.key)}


class Anchor:
    """What a ledger needs from its anchor. Subclasses supply the transport."""

    def __init__(self, trust: TrustStore):
        self.trust = trust

    def _call(self, op: str, **kw: Any) -> Any:
        raise NotImplementedError

    def advance(self, ledger_id: str, seq: int, prev: str, head: str) -> None:
        self._call("advance", ledger_id=ledger_id, seq=seq, prev=prev, head=head)

    def current(self, ledger_id: str) -> Dict[str, Any]:
        nonce = secrets.token_hex(16)
        body = verify_checkpoint(self._call("current", ledger_id=ledger_id, nonce=nonce), self.trust)
        if body["ledger_id"] != ledger_id or body["nonce"] != nonce:
            raise AuthorizationError("checkpoint_stale_or_for_other_ledger")
        return body


def verify_checkpoint(rec: Any, trust: TrustStore, historical: bool = False) -> Dict[str, Any]:
    if not isinstance(rec, dict) or set(rec) != {"body", "key_id", "signature"} or not isinstance(rec["body"], dict):
        raise AuthorizationError("checkpoint_malformed")
    trust.verify(RTYPE, rec["body"], rec["signature"], rec["key_id"], role="checkpoint",
                 at_utc=float(rec["body"].get("issued_at_utc", 0)), historical=historical)
    return rec["body"]


class LocalAnchor(Anchor):
    """Authority in the caller's own process. For tests only: it is no separate trust boundary."""

    def __init__(self, authority: CheckpointAuthority, trust: TrustStore):
        super().__init__(trust)
        self.authority = authority

    def _call(self, op: str, **kw: Any) -> Any:
        return getattr(self.authority, op)(**kw)


class SocketAnchor(Anchor):
    def __init__(self, path: str, trust: TrustStore):
        super().__init__(trust)
        self.path = path

    def _call(self, op: str, **kw: Any) -> Any:
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.settimeout(10)
                s.connect(self.path)
                s.sendall(json.dumps({"op": op, **kw}).encode() + b"\n")
                with s.makefile("rb") as f:
                    r = json.loads(f.readline(65536))
        except (OSError, ValueError):
            raise AuthorizationError("checkpoint_anchor_unavailable")
        if not isinstance(r, dict) or not r.get("ok"):
            raise AuthorizationError(str(r.get("error", "checkpoint_refused")) if isinstance(r, dict) else "checkpoint_refused")
        return r["result"]


def serve(authority: CheckpointAuthority, path: str, writer_uids: List[int]) -> None:
    class Handler(socketserver.StreamRequestHandler):
        timeout = 10

        def handle(self) -> None:
            _, uid, _ = struct.unpack("3i", self.request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            try:
                req = json.loads(self.rfile.readline(65536))
                op = req.pop("op")
                if op == "advance":
                    if uid not in writer_uids:
                        raise AuthorizationError("checkpoint_writer_not_permitted")
                    out = authority.advance(**req)
                elif op == "current":
                    out = authority.current(**req)
                else:
                    raise AuthorizationError("checkpoint_unknown_operation")
                resp = {"ok": True, "result": out}
            except AuthorizationError as e:
                resp = {"ok": False, "error": e.reason}
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                resp = {"ok": False, "error": "checkpoint_request_malformed"}
            try:
                self.wfile.write(json.dumps(resp).encode() + b"\n")
            except OSError:
                pass

    class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
        daemon_threads = True
        request_queue_size = 64

    if os.path.exists(path):
        os.unlink(path)
    with Server(path, Handler) as srv:
        os.chmod(path, 0o666)  # reading a checkpoint is open; writing is limited by peer uid
        srv.serve_forever()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    for x in ("--state", "--key", "--socket"):
        ap.add_argument(x, required=True)
    ap.add_argument("--writer-uid", type=int, action="append", required=True)
    a = ap.parse_args()
    os.umask(0o077)
    serve(CheckpointAuthority(a.state, a.key), a.socket, a.writer_uid)
