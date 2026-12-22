"""Scorer A: float arithmetic over the custodian's signed outputs."""
from __future__ import annotations

import sys
from pathlib import Path

from .common import Client, Ctx, harden, load_json, verify_record, write_once


def main(state: str, session: str, grant_file: str) -> None:
    harden()
    ctx = Ctx(state, "scorer_a")
    rules, rules_sha = ctx.rules()
    d = verify_record(Client(ctx.sock("custodian")).call("scoring_inputs", session=session,
                                                         grant=load_json(Path(grant_file), 0)),
                      "scoring_inputs", "custodian", ctx.trust)
    outputs = {(o["blind"], o["tid"], o["seed"]): o for o in d["outputs"]}
    rows = []
    for blind in d["blinds"]:
        for tid in sorted(d["labels"]):
            for seed in d["seeds"]:
                o = outputs.get((blind, tid, seed))
                status = o["status"] if o else "UNEXPLAINED_MISSING"
                q = d["labels"][tid]["qualities"]
                quality = q[o["choice"]] if status == "OK" else (0.0 if status in rules["status_scores"] else None)
                rows.append({"blind": blind, "tid": tid, "seed": seed, "status": status, "quality": quality,
                             "normalized": None if quality is None else quality / max(q)})
    write_once(ctx.exchange() / f"scores_{session}.json",
               ctx.sign("scores", {"session": session, "rules_sha256": rules_sha, "rows": rows}))


if __name__ == "__main__":
    main(*sys.argv[1:])
