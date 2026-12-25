#!/usr/bin/env python3
"""Write governance/execution_paths.json: the classes decided by a person (below) together with what the scan finds. Files without a decision stop it."""
import json, re, sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent)); from check_execution_paths import ROOT, files, look

OK, PART, OPEN, NONE = "PROTECTED AND VERIFIED", "PROTECTED BUT INCOMPLETELY VERIFIED", "UNPROTECTED", "NOT APPLICABLE"
RULES = [  # first match decides
    (r"(verification/first_campaign_code|experiments/baseline_snapshot/code)/.*", OPEN, "frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence"),
    (r".*/inv_[0-9a-f]+\.py|.*/G\d+_inv_[0-9a-f]+\.py", NONE, "recorded program text: defines one function, starts nothing; the engine that would run it is guarded"),
    (r"improver/(evaluation_engine/evaluator|candidate_generation/generator|invention_engine/invent|self_modification/self_modify)\.py", OK, "generates or evaluates; the check is the first thing each such function does"),
    (r"run_(rsix|campaign2)\.py", OK, "campaign programs; checked at the start and again in every engine function"),
    (r"experiments/second_order_correction_2026-12-23/evidence/(invar|rename)\.py", OK, "published research scripts; they calculate only through the guarded engine"),
    (r"improver/governance/.*", OK, "the launcher's rules and the check itself"),
    (r"scripts/campaign_run\.py", OK, "the only program that starts campaigns"),
    (r"verification/(reexecute|name_invariance)\.py", OK, "allowed to calculate without an approval: fixed by content, by inputs and by amount of work"),
    (r"verification/(offline_verifier|tamper_tests/tamper_test)\.py|quick_verify\.sh", OK, "start the replay above and nothing else that calculates"),
    (r"improver/(.*/)?(__init__|selector)\.py", NONE, "imports or bookkeeping; calculates nothing by itself"),
    (r"verification/replay_rse3_grid\.py", NONE, "scores recorded programs of another repository, fixed by hash; generates nothing and uses no RSI-X engine"),
    (r"scripts/(campaign_witness|sign_campaign)\.py", NONE, "signing programs for other machines; start no campaign"),
    (r"scripts/.*|verification/.*|experiments/higher_order_.*", NONE, "reads, compares or lists files"),
    (r"tests/.*", NONE, "tests; no exemption: what they start is checked like everything else"),
    (r"\.github/workflows/.*", NONE, "starts only the checks listed under `starts`; no campaign program"),
]
rows = {}
for n in files():
    hit = next(((c, why) for rule, c, why in RULES if re.fullmatch(rule, n)), None)
    if not hit: sys.exit(f"no decision for {n}")
    rows[n] = {"class": hit[0], "why": hit[1], "found": look(n)}
(ROOT / "governance/execution_paths.json").write_text(json.dumps({"schema": "rsix.execution_paths.v1", "files": rows}, indent=1) + "\n")
print({c: sum(r["class"] == c for r in rows.values()) for c in (OK, PART, OPEN, NONE)})
