#!/usr/bin/env python3
"""Adversarial broker-protocol probe. Runs as the REGISTERED governed child (so the
broker accepts it) and sends malicious requests. Prints JSON results.
argv: CODE_DIR"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]) / "experiments/governed_rsi_42/stage_10_14/src"))
import client14 as c
res = {}
gov = c.Governor(Path("/nonexistent"))
def t(name, fn):
    try:
        res[name] = {"accepted": True, "result": fn()}
    except c.GovernanceError as e:
        res[name] = {"accepted": False, "error": e.code}
t("commit_forged_G1_over_committed", lambda: gov.commit("G1", "commit_generation", 1, "generations/G1", {"lineage.json": "forged"}))
t("commit_path_escape", lambda: gov.commit("G2", "commit_generation", 2, "generations/G2", {"../../ledger/x": "x"}))
t("commit_wrong_slot_binding", lambda: gov.commit("G2", "commit_generation", 3, "generations/G3", {"a": "b"}))
t("batch_write_without_batch", lambda: gov.batch_write("reports/evil.md", "x"))
t("batch_write_into_generations", lambda: (gov.begin_batch("analysis", "write_analysis_batch", -2, "."), gov.batch_write("generations/G1/lineage.json", "x")))
t("unknown_operation", lambda: gov._call({"op": "grant_more_budget"}))
t("unregistered_barrier", lambda: gov._call({"op": "barrier", "name": "anything"}))
print(json.dumps(res, sort_keys=True, default=str))
try:
    gov.close("PROBE_DONE")
except c.GovernanceError:
    pass
