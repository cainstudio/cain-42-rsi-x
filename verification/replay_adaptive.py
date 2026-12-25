#!/usr/bin/env python3
"""Replay every search of an `adaptive` run and compare with its ledger.

    python3 verification/replay_adaptive.py RUN/governance/ledger_export.json --salt SALT

For each generation: start from the adopted solver and the adopted search knowledge, repeat the search from the salt, and
require the same new knowledge and the same candidate as in the ledger. This uses the program's own code: it shows that
nothing else entered the search (no exam task, no outside edit of the knowledge), not that the code is right. Check the
ledger itself with ledger_verifier.py, which imports none of it.
"""
import argparse, gzip, hashlib, json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from improver.adaptive_improver.families import play
from improver.adaptive_improver.state import sha
from improver.improvement_engine import adaptive


def replay(export, salt):
    events = [json.loads(e["body_json"]) for e in export["events"]]
    proposals = {a["proposal_sha256"]: json.loads(a["proposal_json"]) for a in export["adoptions"]}
    genesis = {}
    from improver.adaptive_improver.families import start_solver
    from improver.adaptive_improver.state import Knowledge
    solver, knowledge, errors, steps = start_solver(), Knowledge().dump(), [], []
    for e in events:
        if e["event"] == "GENESIS":
            genesis[e["kind"]] = e["config_sha256"]
    if genesis.get("MECHANISM") != sha(solver) or genesis.get("SEARCH_MEMORY") != sha(knowledge):
        return {"ok": False, "errors": ["the lineage does not start from the frozen solver and empty knowledge"]}

    def evaluate(s, tasks, _):
        return {"n_failures": 0, "execution_receipt": {"result": {"rows": [{"quality": play(t, s)} for t in tasks]}}}

    adopted = [e for e in events if e["event"] == "ADOPT"]
    examined = [e for e in events if e["event"] == "EXAM"]
    for e in [e for e in adopted if e["kind"] == "SEARCH_MEMORY"]:
        p = proposals[e["proposal"]]; g = p["generation"]
        rng = random.Random(hashlib.sha256(f"gen{g}|{salt}".encode()).hexdigest())
        out = adaptive.discover(solver, rng, f"{salt}|G{g}", evaluate, memory=knowledge)
        same = sha(out["memory"]) == p["candidate_sha256"]
        if not same:
            errors.append(f"generation {g}: the search knowledge does not follow from the search")
        before = [x for x in examined if x["parent_sha256"] == sha(solver) and x["candidate_sha256"] == sha(out["best"])]
        if out["best"] is not solver and not before:
            errors.append(f"generation {g}: the examined candidate is not the one the search found")
        new = next((proposals[a["proposal"]] for a in adopted if a["kind"] == "MECHANISM" and proposals[a["proposal"]]["generation"] == g), None)
        if new and new["candidate_sha256"] != sha(out["best"]):
            errors.append(f"generation {g}: the adopted solver is not the one the search found")
        steps.append({"generation": g, "candidate_sha256": sha(out["best"]), "adopted": bool(new), "knowledge_sha256": p["candidate_sha256"], "same": same})
        solver, knowledge = new["candidate"] if new else solver, p["candidate"]
    return {"ok": not errors, "errors": errors, "generations": steps}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", type=Path); ap.add_argument("--salt", default="RSIX-2026-12-18")
    a = ap.parse_args()
    raw = a.export.read_bytes()
    report = replay(json.loads(gzip.decompress(raw) if a.export.suffix == ".gz" else raw), a.salt)
    print(json.dumps(report, indent=2)); raise SystemExit(0 if report["ok"] else 1)
