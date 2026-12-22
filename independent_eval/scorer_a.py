"""Scorer A: float arithmetic over the custodian's signed outputs."""
from __future__ import annotations

import sys
from pathlib import Path

from .common import Client, Ctx, digest, harden, load_json, verify_record, write_once


def observed_arms(d: dict) -> dict:
    """Arms observed in each run. The raw observations must be exactly those the custodian logged."""
    seen = {}
    for t in d["transcripts"]:
        key = (t["blind"], t["tid"], t["seed"])
        if key in seen:
            raise ValueError("two observation records for one run")
        seen[key] = t["pulls"]
    for o in d["outputs"]:
        pulls = seen.get((o["blind"], o["tid"], o["seed"]))
        if pulls is None or digest(pulls) != o["pulls_sha256"] or len(pulls) != o["n_pulls"]:
            raise ValueError("observations do not match the log")
        if len(pulls) > d["labels"][o["tid"]]["budget"]:
            raise ValueError("more observations than the budget allows")
    if len(seen) != len(d["outputs"]):
        raise ValueError("observations for a run that was never committed")
    return {k: {arm for arm, _ in v} for k, v in seen.items()}


def main(state: str, session: str, grant_file: str) -> None:
    harden()
    ctx = Ctx(state, "scorer_a")
    rules, rules_sha = ctx.rules()
    d = verify_record(Client(ctx.sock("custodian")).call("scoring_inputs", session=session,
                                                         grant=load_json(Path(grant_file), 0)),
                      "scoring_inputs", "custodian", ctx.trust)
    outputs = {(o["blind"], o["tid"], o["seed"]): o for o in d["outputs"]}
    seen, rows = observed_arms(d), []
    for blind in d["blinds"]:
        for tid in sorted(d["labels"]):
            for seed in d["seeds"]:
                o = outputs.get((blind, tid, seed))
                status = o["status"] if o else "UNEXPLAINED_MISSING"
                if status == "OK" and o["choice"] not in seen[(blind, tid, seed)]:
                    raise ValueError("credited choice was never observed")
                q = d["labels"][tid]["qualities"]
                quality = q[o["choice"]] if status == "OK" else (0.0 if status in rules["status_scores"] else None)
                rows.append({"blind": blind, "tid": tid, "seed": seed, "status": status, "quality": quality,
                             "normalized": None if quality is None else quality / max(q)})
    write_once(ctx.exchange() / f"scores_{session}.json",
               ctx.sign("scores", {"session": session, "rules_sha256": rules_sha, "rows": rows}))


if __name__ == "__main__":
    main(*sys.argv[1:])
