"""Second log keeper under its own uid. Holds (seq, hash) only, so custodian rollback is visible."""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from typing import Any, Dict

from .common import HEX64, Ctx, Denied, harden, serve


def main(state: str) -> None:
    harden()
    ctx = Ctx(state, "witness")
    path = ctx.private() / "witness.jsonl"
    hashes = [json.loads(l)["hash"] for l in path.read_text().splitlines()] if path.exists() else []
    alerts = ctx.private() / "alerts.jsonl"
    lock = threading.Lock()

    def put(p, obj) -> None:
        with p.open("a") as f:
            f.write(json.dumps(obj, sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def dispatch(uid: int, req: Dict[str, Any]) -> Any:
        role = ctx.roles.get(uid, "operator" if uid == 0 else None)
        op = req["op"]
        with lock:
            if op == "append":
                if role != "custodian":
                    raise Denied("peer_not_permitted")
                seq, h = req["seq"], req["hash"]
                if type(seq) is not int or not HEX64.match(h):
                    raise Denied("malformed_request")
                if 0 <= seq < len(hashes) and hashes[seq] == h:
                    return {"seq": seq}
                if seq != len(hashes):
                    raise Denied("witness_conflict", seq=seq, have=len(hashes))
                put(path, {"seq": seq, "hash": h, "ts": time.time()})
                hashes.append(h)
                return {"seq": seq}
            if op in ("entries", "checkpoint"):
                if role not in ("custodian", "analyst", "operator"):
                    raise Denied("peer_not_permitted")
                if op == "entries":
                    return {"hashes": hashes}
                return ctx.sign("checkpoint", {"n": len(hashes), "head": hashes[-1] if hashes else None,
                                               "ts": time.time()})
        raise Denied("operation_not_defined")

    serve(ctx.sock("witness"), dispatch,
          lambda uid, op, why: put(alerts, {"ts": time.time(), "uid": uid, "op": op, "reason": why}),
          lambda exc: os._exit(70))


if __name__ == "__main__":
    main(sys.argv[1])
