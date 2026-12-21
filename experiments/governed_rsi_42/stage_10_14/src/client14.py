"""Stage 10.14 child-side stub. Runs inside the UNTRUSTED governed process. It holds
no key, no ledger path, no token and no write permission on protected state; every
protected operation is a request to the broker, which decides. The child cannot
choose the ledger, the clock, the tokens or the outdir: the broker ignores the
child's environment entirely (it only receives this socket connection)."""
import base64
import json
import os
import signal
import socket
import sys
from pathlib import Path

EXIT_FAIL_CLOSED = 3
EXIT_BARRIER = 4


class GovernanceError(Exception):
    def __init__(self, code, **detail):
        super().__init__(code)
        self.code = code
        self.detail = detail


class Governor:
    remote = True  # run_rsix: do not mkdir in the (read-only) outdir

    def __init__(self, outdir):
        path = os.environ.get("RSIX_BROKER_SOCKET")
        if not path:
            raise GovernanceError("missing_broker_socket")
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            self.s.connect(path)
        except OSError as e:
            raise GovernanceError("broker_unreachable", errno=e.errno)
        self.f = self.s.makefile("rwb", buffering=0)
        r = self._call({"op": "hello"})
        self.execution_id = r["execution_id"]
        self.outdir = Path(r["outdir"])
        self._selfkill_after = os.environ.get("RSIX_TEST_CHILD_SELFKILL_AFTER_COMMIT")  # self-injected test fault

    def _call(self, req):
        try:
            self.f.write((json.dumps(req) + "\n").encode())
            line = self.f.readline()
        except OSError as e:
            raise GovernanceError("broker_connection_lost", errno=e.errno)
        if not line:
            raise GovernanceError("broker_connection_lost")
        r = json.loads(line)
        if not r.get("ok"):
            d = {k: v for k, v in r.items() if k not in ("ok", "error")}
            raise GovernanceError(r.get("error", "broker_error"), **d)
        return r

    def status(self, slot, operation, generation, target_rel):
        return self._call({"op": "status", "slot": slot, "operation": operation, "generation": generation,
                           "target_rel": target_rel})["result"]

    def commit(self, slot, operation, generation, target_rel, files):
        enc = {k: base64.b64encode(v.encode() if isinstance(v, str) else bytes(v)).decode() for k, v in files.items()}
        res = self._call({"op": "commit", "slot": slot, "operation": operation, "generation": generation,
                          "target_rel": target_rel, "files": enc})["result"]
        if self._selfkill_after == slot:  # child-side SELF-INJECTED crash, test only
            sys.stdout.flush()
            os.kill(os.getpid(), signal.SIGKILL)
        return res

    def begin_batch(self, slot, operation, generation, target_rel="."):
        return self._call({"op": "begin_batch", "slot": slot, "operation": operation, "generation": generation,
                           "target_rel": target_rel})["result"]

    def batch_write(self, path, data):
        p = Path(path)
        rel = str(p.relative_to(self.outdir)) if p.is_absolute() else str(p)
        b = data.encode() if isinstance(data, str) else bytes(data)
        self._call({"op": "batch_write", "rel": rel, "data": base64.b64encode(b).decode()})

    def end_batch(self):
        self._call({"op": "end_batch"})

    def barrier(self, name, require_committed=()):
        try:
            self._call({"op": "barrier", "name": name, "require_committed": list(require_committed)})
        except GovernanceError as e:
            if e.code == "barrier_release_timeout":
                print(json.dumps({"ok": False, "error": e.code}), file=sys.stderr, flush=True)
                raise SystemExit(EXIT_BARRIER)
            raise

    def close(self, status="COMPLETED", note=None):
        try:
            self._call({"op": "close", "status": status, "note": note})
        finally:
            self.s.close()


def fail_closed(err, gov=None):
    msg = {"ok": False, "fail_closed": True, "error": err.code, **err.detail}
    if gov is not None and err.code not in ("broker_connection_lost", "broker_unreachable"):
        try:
            gov.close("FAILED_CLOSED", note=err.code)
        except Exception as e:
            msg["close_error"] = repr(e)
    print(json.dumps(msg, sort_keys=True, default=str), file=sys.stderr, flush=True)
    raise SystemExit(EXIT_FAIL_CLOSED)
