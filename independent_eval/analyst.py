"""Statistics on blinded data. Any gap or inconsistency makes the session INVALID, never smaller."""
from __future__ import annotations

import statistics
import sys

from .common import Client, Ctx, Denied, digest, harden, verify_record, write_once


def main(state: str, session: str, registry_name: str) -> None:
    harden()
    ctx = Ctx(state, "analyst")
    why = []
    rec = verify_record(Client(ctx.sock("custodian")).call("session_record", session=session),
                        "session", "custodian", ctx.trust)
    reg = ctx.read_signed("registrar", f"registry_{registry_name}.json", "registry")
    if rec["state"] != "CLOSED":
        why.append(f"session_{rec['state'].lower()}")
    elif rec["close"]["missing"]:
        why.append(f"unexplained_missing_runs:{len(rec['close']['missing'])}")
    if rec["bindings"]["registry_sha256"] != digest(reg) or \
            sorted(rec["blinds"]) != sorted(c["blind"] for c in reg["candidates"]):
        why.append("registry_mismatch")
    if rec["bindings"]["rules_sha256"] != ctx.rules()[1]:
        why.append("rules_mismatch")
    expected = {(b, t, s) for b in rec["blinds"] for t in rec["tasks"] for s in rec["seeds"]}
    status = {(o["blind"], o["tid"], o["seed"]): o["status"] for o in rec["outputs"]}
    rows = []
    try:
        scores = ctx.read_signed("scorer_a", f"scores_{session}.json", "scores")
        adj = ctx.read_signed("adjudicator", f"adjudication_{session}.json", "adjudication")
        rows = scores["rows"]
        got = [(r["blind"], r["tid"], r["seed"]) for r in rows]
        if len(got) != len(set(got)) or set(got) != expected:
            why.append(f"score_coverage_mismatch:expected={len(expected)},got={len(set(got))}")
        if any(status.get(k, "UNEXPLAINED_MISSING") != r["status"] for k, r in zip(got, rows)):
            why.append("score_status_differs_from_custodian_record")
        if adj["verdict"] != "AGREED":
            why.append(f"adjudication_{adj['verdict'].lower()}")
        if adj["scores_sha256"].get("scorer_a") != digest(scores):
            why.append("adjudicated_scores_differ")
    except Denied as d:
        why.append(f"scoring_record_rejected:{d.reason}")
    summary = []
    if not why:
        for b in sorted(rec["blinds"]):
            v = [r["quality"] for r in rows if r["blind"] == b]
            st = [r["status"] for r in rows if r["blind"] == b]
            summary.append({"blind": b, "n": len(v), "mean_quality": statistics.fmean(v),
                            "sd": statistics.stdev(v) if len(v) > 1 else None,
                            "status_counts": {s: st.count(s) for s in sorted(set(st))}})
    write_once(ctx.exchange() / f"analysis_{session}.json", ctx.sign("analysis", {
        "session": session, "registry_sha256": digest(reg), "verdict": "INVALID" if why else "VALID_FIXTURE",
        "reasons": why, "summary": summary, "n_expected": len(expected), "n_rejected_submissions": len(reg["rejected"]),
        "log_checkpoint": Client(ctx.sock("witness")).call("checkpoint"),
        "interpretation": "Test fixture. No scientific inference, effect size or RSI claim may be drawn."}))


if __name__ == "__main__":
    main(*sys.argv[1:])
