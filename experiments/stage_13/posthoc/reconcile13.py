"""Post-run reconciliation of the Stage 13 confirmatory run (read-only on RUN_DIR).
python3 -I reconcile13.py RUN_DIR OUT_JSON"""
import json, sys, collections
from pathlib import Path
O = Path(sys.argv[1]); out = Path(sys.argv[2])
ev = [json.loads(l) for l in open(O / "auth_ledger.jsonl")]
g = json.loads((O / "grant_used.json").read_text()); P = json.loads((O / "prereg_frozen.json").read_text())
R = json.loads((O / "RESULTS.json").read_text())
slots = {e["detail"]["slot"]: e["detail"] for e in ev if e["event"] == "COMMIT_GEN"}
disk = mism = runs = 0; lineages = set()
for ph in ("phase_a", "phase_b"):
    for a in P[ph]["arms"]:
        for r in range(P["replicates"]):
            lineages.add(f"{ph}|{a}|rep{r}")
            for gg in range(P[ph]["G"]):
                c = json.loads((O / "lineages" / ph / a / f"rep{r}" / f"G{gg}.json").read_text())
                disk += 1; runs += c["record"]["compute_runs"]
                s = slots.get(f"{ph}|{a}|rep{r}|G{gg}")
                mism += (not s) or s["checkpoint_hash"] != c["hash"] or s["oracle_runs"] != c["record"]["compute_runs"]
per_gen_b = P["phase_b"]["expected_runs_per_gen"]
rec = {
    "ledger_events": dict(collections.Counter(e["event"] for e in ev)),
    "ledger_closed": ev[-1]["event"] == "RUN_CLOSED", "ledger_close_detail": ev[-1]["detail"],
    "resume_event": next(e["detail"] for e in ev if e["event"] == "RESUMED_AFTER_INTERRUPTION"),
    "planned": {"lineages": len(lineages), "generations": sum(len(P[ph]["arms"]) * P["replicates"] * P[ph]["G"] for ph in ("phase_a", "phase_b"))},
    "checkpoints_on_disk": disk, "ledger_commits": len(slots), "checkpoint_ledger_mismatches": mism,
    "oracle_runs_in_checkpoints": runs, "oracle_runs_in_ledger": sum(d["oracle_runs"] for d in slots.values()),
    "grant_limits": {"max_oracle_runs": g["max_oracle_runs"], "max_generations": g["max_generations"], "max_lineages": g["max_lineages"]},
    "grant_consumption": {"oracle_runs": sum(d["oracle_runs"] for d in slots.values()), "generations": len(slots), "lineages": len({d["lineage"] for d in slots.values()})},
    "equal_compute": R["equal_compute"],
    "untouched_test_entries": len(R["test_means"]), "untouched_test_suites_per_entry": sorted({len(v) for v in R["test_means"].values()}),
    "unledgered_compute_disclosure": {
        "phase_b_runs_checkpointed_but_unledgered_at_interruption": R["meta"]["resume"]["phase_b_unledgered_oracle_runs_before_resume"],
        "status_after_resume": "all ledgered at batch completion (counted once; the checkpoints were reconciled, not recomputed)",
        "lost_in_flight_generations_max": P["workers"],
        "lost_in_flight_oracle_runs_upper_bound": P["workers"] * per_gen_b,
        "note": "Generations in progress when the processes died had no checkpoint; they were recomputed after the resume. Their partial compute before the interruption is real but appears in no ledger. Upper bound: one generation per worker.",
    },
}
rec["reconciled"] = (rec["ledger_closed"] and mism == 0 and disk == len(slots) == rec["planned"]["generations"]
                     and runs == rec["oracle_runs_in_ledger"] <= g["max_oracle_runs"] and rec["grant_consumption"]["lineages"] == rec["planned"]["lineages"])
out.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n"); print(json.dumps({k: rec[k] for k in ("reconciled", "checkpoints_on_disk", "ledger_commits", "oracle_runs_in_ledger", "grant_consumption")}))
