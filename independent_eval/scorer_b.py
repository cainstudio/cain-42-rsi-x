"""Scorer B: a separately written exact-rational recomputation. Same author as A, so not independent."""
from __future__ import annotations

import itertools
import sys
from fractions import Fraction
from pathlib import Path

from .common import Client, Ctx, harden, load_json, verify_record, write_once

ZERO_CREDIT = {"INVALID_OUTPUT", "CRASH", "TIMEOUT"}


def score(label: dict, out: dict | None) -> tuple:
    if out is None:
        return "UNEXPLAINED_MISSING", None, None
    if out["status"] in ZERO_CREDIT:
        return out["status"], 0.0, 0.0
    if out["status"] != "OK":
        raise ValueError("status outside frozen rules")
    values = [Fraction(x) for x in label["qualities"]]
    if len(values) != label["n"]:
        raise ValueError("label vector length")
    got, top = values[out["choice"]], sorted(values)[-1]
    return "OK", float(got), float(got / top)


def main(state: str, session: str, grant_file: str) -> None:
    harden()
    ctx = Ctx(state, "scorer_b")
    d = verify_record(Client(ctx.sock("custodian")).call("scoring_inputs", session=session,
                                                         grant=load_json(Path(grant_file), 0)),
                      "scoring_inputs", "custodian", ctx.trust)
    table: dict = {}
    for o in d["outputs"]:
        if table.setdefault(f'{o["blind"]}/{o["tid"]}/{o["seed"]}', o) is not o:
            raise ValueError("duplicate output")
    rows = []
    for blind, tid, seed in itertools.product(d["blinds"], d["labels"], d["seeds"]):
        status, q, norm = score(d["labels"][tid], table.get(f"{blind}/{tid}/{seed}"))
        rows.append(dict(blind=blind, tid=tid, seed=seed, status=status, quality=q, normalized=norm))
    write_once(ctx.exchange() / f"scores_{session}.json",
               ctx.sign("scores", {"session": session, "rules_sha256": ctx.rules()[1], "rows": rows}))


if __name__ == "__main__":
    main(*sys.argv[1:])
