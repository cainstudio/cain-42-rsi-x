"""Read-only audit of the interrupted Stage 13 confirmatory run. Writes nothing inside OUTDIR."""
import json, sys, collections
from pathlib import Path
code = Path(sys.argv[1]).resolve(); outdir = Path(sys.argv[2]).resolve(); report = Path(sys.argv[3])
sys.path.insert(0, str(code)); sys.path.insert(0, str(code / "src"))
import run13 as R
A12, C12 = R.A12, R.C12
PRE = json.loads((outdir / "prereg_frozen.json").read_text())
pre_sha = json.loads((outdir / "grant_used.json").read_text())["prereg_sha256"]
rep = {"outdir": str(outdir)}
ok, det = A12.verify_ledger_offline(outdir / "grant_used.json", outdir / "authority_pubkey.hex", outdir / "auth_ledger.jsonl", pre_sha)
rep["ledger_offline_ok"] = ok; rep["ledger_detail"] = det
ev = [json.loads(l) for l in open(outdir / "auth_ledger.jsonl")]
rep["ledger_events"] = dict(collections.Counter(e["event"] for e in ev))
rep["ledger_closed"] = any(e["event"] == "CLOSE" or e["event"].startswith("CLOSE") for e in ev)
led = {e["detail"]["slot"]: e["detail"] for e in ev if e["event"] == "COMMIT_GEN"}
rep["ledger_last_cum_oracle_runs"] = max((d["cum_oracle_runs"] for d in led.values()), default=0)
def chain(phase, arm, r, d, start_state, start_prog, domains, budgets):
    genesis = {"phase": phase, "arm": arm, "rep": r, "start_program": start_prog, "domains": list(domains), "budgets": list(budgets), "start": start_state}
    prev = "GENESIS:" + C12.h_json(genesis); out = []
    for g in range(PRE[phase]["G"]):
        ck = d / f"G{g}.json"
        if not ck.exists(): break
        c = json.loads(ck.read_text()); body = {k: v for k, v in c.items() if k != "hash"}
        good = c.get("prev_hash") == prev and C12.h_json(body) == c.get("hash")
        out.append({"g": g, "ok": good, "hash": c.get("hash"), "runs": c["record"]["compute_runs"]})
        if not good: break
        prev = c["hash"]
    return out
tmpfiles = [str(p) for p in outdir.rglob("*.tmp")]
rep["tmp_files"] = tmpfiles
# Phase A
pa = PRE["phase_a"]; A = {"lineages": 0, "complete": 0, "gens": 0, "chain_ok": True, "ledger_match": True, "final_present": 0}
for arm in pa["arms"]:
    for r in range(PRE["replicates"]):
        d = outdir / "lineages" / "phase_a" / arm / f"rep{r}"
        st = R.S12.initial_state12(pa["start_program"])
        c = chain("phase_a", arm, r, d, st, pa["start_program"], pa["domains"], pa["budgets"])
        A["lineages"] += 1; A["gens"] += len(c)
        A["complete"] += len(c) == pa["G"] and all(x["ok"] for x in c)
        A["final_present"] += (d / "FINAL.json").exists()
        A["chain_ok"] &= all(x["ok"] for x in c)
        for x in c:
            L = led.get(f"phase_a|{arm}|rep{r}|G{x['g']}")
            if not L or L["checkpoint_hash"] != x["hash"] or L["oracle_runs"] != x["runs"]: A["ledger_match"] = False
rep["phase_a"] = A
# Phase B (start state recomputed exactly as the runner does)
pb = PRE["phase_b"]; B = {"lineages_planned": 0, "started": 0, "complete": 0, "partial": 0, "not_started": 0, "gens_on_disk": 0,
     "chain_ok": True, "broken": [], "unledgered_oracle_runs": 0, "ledgered_gens": 0, "final_present": 0, "per_arm": {}}
for arm in pb["arms"]:
    pa_ = B["per_arm"].setdefault(arm, {"complete": 0, "partial": 0, "not_started": 0, "gens": 0})
    for r in range(PRE["replicates"]):
        B["lineages_planned"] += 1
        d = outdir / "lineages" / "phase_b" / arm / f"rep{r}"
        sp = pb["start_programs_by_rep"][r % len(pb["start_programs_by_rep"])]
        st = R.phase_b_start_state13(arm, r, sp, outdir)
        c = chain("phase_b", arm, r, d, st, sp, pb["domains"], pb["budgets"])
        B["gens_on_disk"] += len(c); pa_["gens"] += len(c)
        B["final_present"] += (d / "FINAL.json").exists()
        if not all(x["ok"] for x in c): B["chain_ok"] = False; B["broken"].append(f"{arm}/rep{r}")
        B["unledgered_oracle_runs"] += sum(x["runs"] for x in c if f"phase_b|{arm}|rep{r}|G{x['g']}" not in led)
        B["ledgered_gens"] += sum(1 for x in c if f"phase_b|{arm}|rep{r}|G{x['g']}" in led)
        k = "complete" if len(c) == pb["G"] else ("partial" if c else "not_started")
        B[k] += 1; pa_[k] += 1
        extra = sorted(p.name for p in d.glob("*") if p.name not in {f"G{g}.json" for g in range(len(c))} | {"FINAL.json"}) if d.exists() else []
        if extra: B.setdefault("unexpected_files", {})[f"{arm}/rep{r}"] = extra
B["started"] = B["complete"] + B["partial"]
rep["phase_b"] = B
rep["safe_to_resume"] = bool(ok and A["complete"] == A["lineages"] and A["chain_ok"] and A["ledger_match"] and B["chain_ok"] and not tmpfiles and B["ledgered_gens"] == 0)
report.write_text(json.dumps(rep, indent=1, sort_keys=True) + "\n")
print(json.dumps({k: v for k, v in rep.items() if k != "ledger_detail"}, indent=1, default=str)[:4000])
