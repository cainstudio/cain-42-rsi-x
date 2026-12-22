"""Compares the two score files. Records every disagreement; never resolves one."""
from __future__ import annotations

import sys

from .common import Ctx, Denied, digest, harden, write_once


def main(state: str, session: str) -> None:
    harden()
    ctx = Ctx(state, "adjudicator")
    rules, rules_sha = ctx.rules()
    recs, problems = {}, []
    for r in ("scorer_a", "scorer_b"):
        try:
            recs[r] = ctx.read_signed(r, f"scores_{session}.json", "scores")
            if recs[r]["session"] != session or recs[r]["rules_sha256"] != rules_sha:
                raise Denied("scores_for_other_session_or_rules")
        except Denied as d:
            problems.append({"scorer": r, "problem": d.reason})
    out = []
    if not problems:
        a, b = ({(x["blind"], x["tid"], x["seed"]): x for x in recs[r]["rows"]} for r in ("scorer_a", "scorer_b"))
        if len(a) != len(recs["scorer_a"]["rows"]) or len(b) != len(recs["scorer_b"]["rows"]):
            problems.append({"problem": "duplicate_rows"})
        for k in sorted(set(a) | set(b)):
            x, y = a.get(k), b.get(k)
            same = x and y and x["status"] == y["status"] and all(
                x[f] == y[f] or (None not in (x[f], y[f]) and abs(x[f] - y[f]) <= rules["scorer_tolerance"])
                for f in ("quality", "normalized"))
            if not same:
                out.append({"run": list(k), "scorer_a": x, "scorer_b": y})
    write_once(ctx.exchange() / f"adjudication_{session}.json", ctx.sign("adjudication", {
        "session": session, "verdict": "SCORER_FAILURE" if problems else "DISPUTED" if out else "AGREED",
        "problems": problems, "disagreements": out, "scores_sha256": {r: digest(v) for r, v in recs.items()}}))


if __name__ == "__main__":
    main(*sys.argv[1:])
