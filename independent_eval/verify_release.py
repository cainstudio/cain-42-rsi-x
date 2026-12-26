#!/usr/bin/env python3
"""After release: check that the custodian used the committed data and answered honestly.

Recomputes the commitments, regenerates every task from the opened salt, replays every observation
and recomputes every score. Usage: python3 -m independent_eval.verify_release STATE SPLIT
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .common import Ctx, digest, load_json
from .custodian import observe, public_manifest


def verify(ctx: Ctx, split: str) -> list:
    bad = []
    man = ctx.read_signed("custodian", "manifest.json", "manifest")["splits"][split]
    rel = ctx.read_signed("custodian", f"release_{split}.json", "release")
    ds, sid = rel["dataset"], rel["session"]
    if public_manifest(ds) != man:
        bad.append("commitment_mismatch")
    sys.path.insert(0, str(ctx.code / "solver"))
    from evaluator import make_task
    cfg = ctx.config["datasets"][split]
    want = sorted((t.domain, t.n, t.qualities, t.noise) for d in cfg["domains"] for i in range(cfg["per_domain"])
                  for t in [make_task(d, ds["salt"], split, i, cfg["budget"])])
    if want != sorted((t["domain"], t["n"], t["qualities"], t["noise"]) for t in ds["tasks"].values()):
        bad.append("tasks_not_generated_from_committed_salt")
    key, runs = bytes.fromhex(ds["observation_key"]), {}
    for tr in rel["transcripts"]:
        seen: dict = {}
        t = ds["tasks"][tr["tid"]]
        for arm, obs in tr["pulls"]:
            k = seen[arm] = seen.get(arm, -1) + 1
            if observe(key, t, tr["tid"], tr["seed"], arm, k) != obs:
                bad.append("observation_replay_mismatch")
        runs[(tr["blind"], tr["tid"], tr["seed"])] = digest(tr["pulls"])
    outs = {(o["blind"], o["tid"], o["seed"]): o for o in rel["outputs"]}
    if {k: o["pulls_sha256"] for k, o in outs.items()} != runs:
        bad.append("transcripts_do_not_match_logged_outputs")
    arms = {(t["blind"], t["tid"], t["seed"]): {a for a, _ in t["pulls"]} for t in rel["transcripts"]}
    if any(o["status"] == "OK" and o["choice"] not in arms.get(k, ()) for k, o in outs.items()):
        bad.append("credited_choice_without_observation")
    rows = ctx.read_signed("scorer_a", f"scores_{sid}.json", "scores")["rows"]
    if {(r["blind"], r["tid"], r["seed"]) for r in rows} != set(outs):
        bad.append("scores_do_not_cover_outputs")
    for r in rows:
        o = outs.get((r["blind"], r["tid"], r["seed"]))
        q = ds["tasks"][r["tid"]]["qualities"]
        if o and r["quality"] != (q[o["choice"]] if o["status"] == "OK" else 0.0):
            bad.append("score_recomputation_mismatch")
    return sorted(set(bad))


if __name__ == "__main__":
    problems = verify(Ctx(sys.argv[1], "operator"), sys.argv[2])
    print(json.dumps({"ok": not problems, "problems": problems}))
    raise SystemExit(bool(problems))
