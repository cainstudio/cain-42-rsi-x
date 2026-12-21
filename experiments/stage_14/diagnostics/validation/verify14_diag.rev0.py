#!/usr/bin/env python3
"""Offline verifier for the Stage 14 diagnostics (run from a fresh clone of the Stage 14 branch).
Usage: python3 -I verify14_diag.py REPO_ROOT [--reexec K]
Checks:
 1. SHA-256 manifest of experiments/stage_14 (EVIDENCE_SHA256SUMS.txt).
 2. Replay data: 8 replicates x 6 conditions x 8 generations, unique, every row reports a hash-exact replay, replay oracle
    runs == recorded, and retained/compute/clone-rate/weakness agree with the PUBLISHED Stage 13 checkpoints.
 3. Replay analysis recomputed from raw rows == published D14R_REPLAY_ANALYSIS.json.
 4. Counterfactual: 3 variants x 32 replicates; C_REPRO reproduces every published C checkpoint hash; every counterfactual
    checkpoint is self-hash-valid and chained; per-row retains agree with checkpoints.
 5. Counterfactual analysis (non-transfer parts) recomputed == published D14L_CF_ANALYSIS.json.
 6. Records analysis recomputed == published D14A_RECORDS.json.
 7. --reexec K: K generations (deterministic sample) re-executed with the frozen Stage 13 code; hash must equal the published
    checkpoint and the per-candidate truth gains must equal the published replay rows."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
K = int(sys.argv[sys.argv.index("--reexec") + 1]) if "--reexec" in sys.argv else 0
S14 = ROOT / "experiments/stage_14"; S13 = ROOT / "experiments/stage_13"; RUN = S13 / "evidence/main_1fe732d"
D = S14 / "diagnostics"; DATA = S14 / "data"
checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "ok": bool(ok), "detail": detail})


# 1. manifest
bad = []
for ln in (S14 / "EVIDENCE_SHA256SUMS.txt").read_text().splitlines():
    h, p = ln.split("  ", 1)
    f = ROOT / p
    if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != h:
        bad.append(p)
check("stage_14 SHA-256 manifest", not bad, f"{len(bad)} bad")

# 2. replay rows vs published Stage 13 checkpoints
rows = [json.loads(l) for f in sorted(DATA.glob("replay_*.jsonl")) for l in open(f)]
keys = {(r["arm"], r["rep"], r["g"]) for r in rows}
P = json.loads((RUN / "prereg_frozen.json").read_text())
want = {(a, r, g) for a in P["phase_b"]["arms"] for r in range(8) for g in range(8)}
check("replay covers 8 replicates x 6 conditions x 8 generations exactly once", keys == want and len(rows) == len(want), f"{len(rows)} rows")
check("every replayed generation reproduced its published checkpoint hash", all(r["replay_hash_match"] for r in rows),
      [f"{r['arm']}|{r['rep']}|{r['g']}" for r in rows if not r["replay_hash_match"]][:5])
check("replay oracle runs == recorded compute runs", all(r["replay_oracle_runs"] == r["recorded_compute_runs"] for r in rows))
mism = []
for r in rows:
    rec = json.loads((RUN / "lineages/phase_b" / r["arm"] / f"rep{r['rep']}" / f"G{r['g']}.json").read_text())["record"]
    if (rec["retained"], rec["compute_runs"], rec["process_diag"]["clone_rejection_rate"], rec["weakness"]["key"]) != \
       (r["retained"], r["recorded_compute_runs"], r["clone_rejection_rate"], r["weakness_key"]):
        mism.append(f"{r['arm']}|{r['rep']}|{r['g']}")
check("replay rows agree with published Stage 13 records (retained, compute, clone rate, weakness)", not mism, mism[:5])


def recompute(script, args, published):
    with tempfile.TemporaryDirectory() as t:
        out = Path(t) / "o.json"
        subprocess.run([sys.executable, "-I", "-B", str(D / script), *args(out)], check=True, capture_output=True, cwd=t)
        a = json.loads(out.read_text()); b = json.loads(published.read_text())
    return a, b


# 3. replay analysis
a, b = recompute("analyze14_replay.py", lambda o: [str(o), *map(str, sorted(DATA.glob("replay_*.jsonl")))], D / "D14R_REPLAY_ANALYSIS.json")
check("replay analysis recomputed from raw rows == published", a == b)

# 4. counterfactual
cf = [json.loads(l) for l in open(DATA / "cf14" / "cf14_rows.jsonl")]
ck = {(r["variant"], r["rep"]) for r in cf}
check("counterfactual covers 3 variants x 32 replicates exactly once", ck == {(v, r) for v in ("C_REPRO", "C_SCR", "C_EMPTY") for r in range(32)} and len(cf) == 96, f"{len(cf)} rows")
check("C_REPRO reproduces every published Stage 13 condition C checkpoint hash",
      all(all(r["repro_hash_match"]) for r in cf if r["variant"] == "C_REPRO"))
sys.path.insert(0, str(S13)); sys.path.insert(0, str(S13 / "src"))
import run13 as R  # noqa: E402
C12 = R.C12
chain_bad, agree_bad = [], []
for r in cf:
    d = DATA / "cf14" / r["variant"] / "phase_b/B13_LIB_FROZEN" / f"rep{r['rep']}"
    prev = None
    for g in range(8):
        c = json.loads((d / f"G{g}.json").read_text()); body = {k: v for k, v in c.items() if k != "hash"}
        if C12.h_json(body) != c["hash"] or (prev is not None and c["prev_hash"] != prev):
            chain_bad.append(f"{r['variant']}|{r['rep']}|G{g}")
        if c["record"]["retained"] != r["gens"][g]["retained"]:
            agree_bad.append(f"{r['variant']}|{r['rep']}|G{g}")
        prev = c["hash"]
check("every counterfactual checkpoint is self-hash-valid and chained", not chain_bad, chain_bad[:5])
check("counterfactual rows agree with their checkpoints", not agree_bad, agree_bad[:5])

# 5. counterfactual analysis (transfer evaluation excluded here; it is recomputed with --with-transfer)
a, b = recompute("analyze14_cf.py", lambda o: [str(S13), str(RUN), str(DATA / "cf14"), str(o), "--no-transfer"], D / "D14L_CF_ANALYSIS.json")
drop = ("exploratory_secondary_cross_domain_transfer",)
check("counterfactual analysis recomputed == published (non-transfer parts)", {k: v for k, v in a.items() if k not in drop} == {k: v for k, v in b.items() if k not in drop})
if "--with-transfer" in sys.argv:
    a, b = recompute("analyze14_cf.py", lambda o: [str(S13), str(RUN), str(DATA / "cf14"), str(o)], D / "D14L_CF_ANALYSIS.json")
    check("counterfactual transfer evaluation recomputed == published", a == b)

# 6. records analysis
a, b = recompute("plateau14_records.py", lambda o: [str(RUN), str(o)], D / "D14A_RECORDS.json")
a.pop("source", None); b.pop("source", None)
check("records analysis recomputed == published", a == b)

# 7. re-execution spot check
if K:
    S12, C = R.S12, R.C
    PB = P["phase_b"]
    sample = sorted(rows, key=lambda r: hashlib.sha256(f"{r['arm']}|{r['rep']}|{r['g']}".encode()).hexdigest())[:K]
    ok_all = True; det = []
    for r in sample:
        arm, rep, g = r["arm"], r["rep"], r["g"]
        cfg = R.PHASE_B_ARMS13[arm]
        acfg = {"mode": "s12", "racing": True, "meta_use": cfg["meta_use"], "meta_learn": cfg["meta_learn"], "library": cfg["library"], "proposal": "mutate", "dedup": True}
        sp = PB["start_programs_by_rep"][rep % 2]; d = RUN / "lineages/phase_b" / arm / f"rep{rep}"
        stored = json.loads((d / f"G{g}.json").read_text())
        st = R.phase_b_start_state13(arm, rep, sp, RUN) if g == 0 else json.loads((d / f"G{g-1}.json").read_text())["state"]
        log = []
        orig = C.evaluate

        def le(p, t, s, with_diag=False, **kw):
            e = orig(p, t, s, with_diag=with_diag, **kw); log.append(p); return e
        C.evaluate = le
        state, rec = S12.run_generation12(PB, acfg, f"phase_b|{arm}|{rep}", g, copy.deepcopy(st), PB["domains"], PB["budgets"], f"phase_b_paired|rep{rep}", PB)
        C.evaluate = orig
        hm = C12.h_json({"phase": "phase_b", "arm": arm, "rep": rep, "generation": g, "prev_hash": stored["prev_hash"], "state": state, "record": rec}) == stored["hash"]
        tasks = C12.multi_suite(f"S14-DIAG-TRUTH-2026-12-21-independent|rep{rep}|g{g}", "val", PB["domains"], PB["budgets"], 25)
        inc = orig(log[0], tasks, [0, 1, 2, 3])
        gains = []
        for p in log[1:1 + PB["K"]]:
            e = orig(p, tasks, [0, 1, 2, 3]); df = [y - x for x, y in zip(inc["scores"], e["scores"])]; gains.append(round(sum(df) / len(df), 6))
        gm = gains == [c["truth_gain"] for c in r["candidates"]]
        ok_all &= hm and gm; det.append(f"{arm}|rep{rep}|G{g}: hash={hm} truth={gm}")
    check(f"re-execution spot check of {K} generations (hash + per-candidate truth gains)", ok_all, det)

n_ok = sum(c["ok"] for c in checks)
print(json.dumps({"verdict": "PASS" if n_ok == len(checks) else "FAIL", "n_checks": len(checks), "n_pass": n_ok, "checks": checks}, indent=1, default=str))
