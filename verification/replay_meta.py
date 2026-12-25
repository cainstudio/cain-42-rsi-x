#!/usr/bin/env python3
"""Replay every generation of a `meta` run and compare with its ledger.

    python3 verification/replay_meta.py RUN/governance/ledger_export.json --salt SALT

For each generation: start from the adopted search policy and the adopted knowledge, repeat all searches from the salt, and
require the same new knowledge and the same examined policy as in the ledger. Every exam in the ledger is also repeated:
all 180 searches of both policies must give the recorded scores. It uses the program's own code, so it shows that nothing
else entered, not that the code is right. ledger_verifier.py checks the ledger without that code.
"""
import argparse, gzip, hashlib, json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from improver.improvement_engine import meta
from improver.meta_improver import learn, yields as Y

canon = lambda x: hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def replay(export, salt):
    events = [json.loads(e["body_json"]) for e in export["events"]]
    proposals = {a["proposal_sha256"]: json.loads(a["proposal_json"]) for a in export["adoptions"]}
    genesis = {e["kind"]: e["config_sha256"] for e in events if e["event"] == "GENESIS"}
    policy, knowledge, errors, steps = meta.first_mechanism(), learn.empty(), [], []
    if genesis.get("MECHANISM") != canon(policy) or genesis.get("SEARCH_MEMORY") != canon(knowledge):
        return {"ok": False, "errors": ["the lineage does not start from the original policy and empty knowledge"]}

    def evaluate(s, tasks, _):
        return {"n_failures": 0, "execution_receipt": {"result": {"rows": [{"quality": Y.yield_of(s, t)} for t in tasks]}}}

    adopted = [e for e in events if e["event"] == "ADOPT"]
    examined = {(e["parent_sha256"], e["candidate_sha256"]) for e in events if e["event"] == "EXAM"}
    for e in [e for e in adopted if e["kind"] == "SEARCH_MEMORY"]:
        g = proposals[e["proposal"]]["generation"]
        out = meta.discover(policy, random.Random(hashlib.sha256(f"gen{g}|{salt}".encode()).hexdigest()), f"{salt}|G{g}", evaluate, memory=knowledge)
        new = next((proposals[a["proposal"]] for a in adopted if a["kind"] == "MECHANISM" and proposals[a["proposal"]]["generation"] == g), None)
        found = out["best"] is not policy
        if canon(out["after_decision"](bool(new))) != proposals[e["proposal"]]["candidate_sha256"]:
            errors.append(f"generation {g}: the knowledge does not follow from the search")
        if found and (canon(policy), canon(out["best"])) not in examined:
            errors.append(f"generation {g}: the examined policy is not the one the search found")
        if new and new["candidate_sha256"] != canon(out["best"]):
            errors.append(f"generation {g}: the adopted policy is not the one the search found")
        steps.append({"generation": g, "found": found, "adopted": bool(new), "policy_sha256": canon(out["best"])})
        policy, knowledge = new["candidate"] if new else policy, proposals[e["proposal"]]["candidate"]
    # the receipts of adopted policies hold every single exam score: repeat those searches
    repeated, receipts = 0, {r["receipt_hash"]: json.loads(r["receipt_json"]) for r in export["receipts"]}
    seeds = {(e["parent_sha256"], e["candidate_sha256"]): e["seed"] for e in events if e["event"] == "EXAM"}
    for a in export["adoptions"]:
        p = proposals[a["proposal_sha256"]]
        if a["kind"] == "MECHANISM" and a["state"] == "COMMITTED":
            parent = next(x for x in [meta.first_mechanism(), *[q["candidate"] for q in proposals.values() if q["kind"] == "MECHANISM"]] if canon(x) == a["parent_sha256"])
            tasks = Y.suite(seeds[a["parent_sha256"], a["candidate_sha256"]], "exam", 60)
            for config, name in ((p["candidate"], "candidate_receipt"), (parent, "parent_receipt")):
                Y.prepare([config[Y.KIND]], tasks); rows = receipts[a[name]]["result"]["rows"]
                if [r["uid"] for r in rows] != [t.uid for t in tasks] or [r["quality"] for r in rows] != [Y.yield_of(config, t) for t in tasks]:
                    errors.append(f"{name} of generation {p['generation']}: a recorded score is not repeated")
                repeated += len(rows)
    return {"ok": not errors, "errors": errors, "generations": steps, "exam_searches_repeated": repeated}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", type=Path); ap.add_argument("--salt", default="RSIX-2026-12-18")
    a = ap.parse_args(); raw = a.export.read_bytes()
    report = replay(json.loads(gzip.decompress(raw) if a.export.suffix == ".gz" else raw), a.salt)
    print(json.dumps(report, indent=2)); raise SystemExit(0 if report["ok"] else 1)
