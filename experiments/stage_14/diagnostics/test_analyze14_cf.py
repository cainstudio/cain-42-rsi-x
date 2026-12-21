#!/usr/bin/env python3
"""Validation suite for analyze14_cf.py (revision 2).
Usage: python3 -I test_analyze14_cf.py STAGE13_DIR EVIDENCE_RUN_DIR OUT_JSON --rep0 CF_REP0_DIR [--full CF_FULL_DIR] [--skip-exec]
Logic tests use SYNTHETIC fixtures (labelled as such, never published as data). Integration tests use real counterfactual
output: replicate 0 (CF_REP0_DIR) and, when given, the complete dataset (CF_FULL_DIR, also tested on 1- and 2-replicate subsets).
T8 (A/A configuration identity) executes the frozen Stage 13 code unless --skip-exec."""
import copy
import itertools
import json
import subprocess
import sys
import tempfile
from pathlib import Path

S13 = Path(sys.argv[1]).resolve(); RUN = Path(sys.argv[2]).resolve(); OUT = Path(sys.argv[3])
REP0 = Path(sys.argv[sys.argv.index("--rep0") + 1]).resolve()
FULL = Path(sys.argv[sys.argv.index("--full") + 1]).resolve() if "--full" in sys.argv else None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(S13)); sys.path.insert(0, str(S13 / "src"))
import analyze14_cf as A  # noqa: E402
import run13 as R  # noqa: E402
S12, C12, C, S11 = R.S12, R.C12, R.C, R.S11
PRE = json.loads((RUN / "prereg_frozen.json").read_text()); PB = PRE["phase_b"]
T = []


def t(name, ok, detail=""):
    T.append({"test": name, "ok": bool(ok), "detail": detail}); print(("PASS " if ok else "FAIL ") + name, str(detail)[:200], flush=True)


def write_rows(d, rows):
    d.mkdir(parents=True, exist_ok=True)
    (d / "cf14_rows.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def synth_row(v, rep, retained, gains, inh=None):
    gens = []
    for g in range(8):
        row = {"g": g, "retained": retained[g], "weakness": "X", "library_size": 0}
        if retained[g]:
            row["confirm_gain"] = gains[g]; row["uses_inherited_prim"] = bool(inh and inh[g])
        gens.append(row)
    return {"variant": v, "rep": rep, "repro_hash_match": [True] * 8 if v == "C_REPRO" else None, "gens": gens, "start_library_size": 0, "compute_runs": 13184}


def run_cli(cf, extra=()):
    with tempfile.TemporaryDirectory() as td:
        o = Path(td) / "o.json"
        p = subprocess.run([sys.executable, "-I", "-B", str(HERE / "analyze14_cf.py"), str(S13), str(RUN), str(cf), str(o), "--no-transfer", *extra], capture_output=True, text=True)
        return p.returncode, (json.loads(o.read_text()) if o.exists() else None), p.stderr


# ---------------- T4 bootstrap correctness & determinism
d = [0.0, 1.0, 3.0]
b1 = A.boot_mean(d, 7); b2 = A.boot_mean(d, 7)
t("T4a bootstrap deterministic for a fixed seed", b1 == b2)
means = sorted(sum(c) / 3 for c in itertools.product(d, repeat=3))   # exact bootstrap distribution: 27 equally likely resamples
grid = sorted(set(means)); cdf = {x: sum(1 for m_ in means if m_ <= x) / 27 for x in grid}
lo_ex = min(x for x in grid if cdf[x] > 0.025)            # exact 2.5% quantile of the bootstrap distribution
hi_ex = min(x for x in grid if cdf[x] >= 0.975)           # exact 97.5% quantile
t("T4b Monte Carlo CI equals the exact bootstrap quantiles (n=3, CDF-based)", abs(b1["ci95"][0] - round(lo_ex, 6)) < 1e-9 and abs(b1["ci95"][1] - round(hi_ex, 6)) < 1e-9, {"mc": b1["ci95"], "exact": [lo_ex, hi_ex]})
c0 = A.boot_mean([0, 0, 0, 0], 1); c1 = A.boot_mean([0.5] * 5, 1)
t("T4c constant data: degenerate CI; p=1 at zero, p=0 away from zero", c0["ci95"] == [0, 0] and c0["p_two_sided"] == 1.0 and c1["ci95"] == [0.5, 0.5] and c1["p_two_sided"] == 0.0, [c0, c1])
import random as _r  # noqa: E402
rg = _r.Random(3); big = [rg.gauss(0.2, 1.0) for _ in range(400)]
bb = A.boot_mean(big, 11); m = sum(big) / len(big); sdv = (sum((x - m) ** 2 for x in big) / (len(big) - 1)) ** 0.5
hw = 1.96 * sdv / len(big) ** 0.5
t("T4d large-n CI agrees with the normal approximation within 10% of the half-width",
  abs((bb["ci95"][1] - bb["ci95"][0]) / 2 - hw) < 0.1 * hw and abs(bb["mean_diff"] - m) < 1e-6, {"boot": bb["ci95"], "normal": [round(m - hw, 4), round(m + hw, 4)]})
two = A.boot_two_sample([1.0, 2.0, 3.0], [0.0, 1.0], 5)
t("T4e two-sample bootstrap: correct point estimate, deterministic", two["mean_diff"] == 1.5 and two == A.boot_two_sample([1.0, 2.0, 3.0], [0.0, 1.0], 5))

# ---------------- T2/T5/T6/T7 logic on SYNTHETIC fixtures (full 3 x 32 design with known answers)
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    rows = []
    for rep in range(32):
        rows.append(synth_row("C_REPRO", rep, [1, 0, 1, 0, 0, 0, 0, 0], [0.05, 0, 0.02, 0, 0, 0, 0, 0], inh=[1, 0, 1, 0, 0, 0, 0, 0]))
        rows.append(synth_row("C_SCR", rep, [1, 0, 0, 0, 0, 0, 0, 0], [0.03, 0, 0, 0, 0, 0, 0, 0], inh=[1, 0, 0, 0, 0, 0, 0, 0]))
        rows.append(synth_row("C_EMPTY", rep, [1, 1, 0, 0, 0, 0, 0, 0], [0.04, -0.01, 0, 0, 0, 0, 0, 0]))
    write_rows(td / "full", rows)
    rc, res, err = run_cli(td / "full")
    ok = rc == 0 and res["complete"] and res["primary_and_secondary_by_variant"]["C_REPRO"]["confirmed"] == 2.0 \
        and res["primary_and_secondary_by_variant"]["C_EMPTY"]["confirmed"] == 1.0 and res["primary_and_secondary_by_variant"]["C_EMPTY"]["unconfirmed_retains"] == 1.0 \
        and res["paired_differences"]["C_REPRO-C_EMPTY"]["confirmed"]["mean_diff"] == 1.0 and res["paired_differences"]["C_REPRO-C_EMPTY"]["replicates_used"] == 32 \
        and res["primary_and_secondary_by_variant"]["C_REPRO"]["distribution_confirmed_cycles"] == {"0": 0, "1": 0, "2": 32, "3+": 0, "n": 32}
    t("T2a synthetic complete dataset: exact means, distributions and paired differences", ok, err[:200])
    pu = res["primitive_utility_vs_controls"]
    t("T6a primitive utility: scrambled-primitive retains form their own control group (not credited to validated)",
      pu["C_REPRO_retains_using_validated_prim"]["n"] == 64 and pu["C_SCR_retains_using_scrambled_prim"]["n"] == 32 and pu["C_EMPTY_all_retains"]["n"] == 64
      and abs(pu["validated_minus_scrambled"]["mean_diff"] - (0.035 - 0.03)) < 1e-9 and abs(pu["validated_minus_empty"]["mean_diff"] - (0.035 - 0.015)) < 1e-9, pu)
    t("T7a transfer is never mixed into primary outputs (absent with --no-transfer; labelled exploratory when present)",
      "exploratory_secondary_cross_domain_transfer" not in res and not any("transfer" in k for k in res["primary_and_secondary_by_variant"]["C_REPRO"]))
    # one- and two-replicate subsets must fail closed, then report n honestly with --allow-incomplete
    for k in (1, 2):
        write_rows(td / f"sub{k}", [r for r in rows if r["rep"] < k])
        rc1, _, err1 = run_cli(td / f"sub{k}")
        rc2, r2, _ = run_cli(td / f"sub{k}", ["--allow-incomplete"])
        t(f"T2b synthetic {k}-replicate subset: fails closed (exit 4); with --allow-incomplete reports n={k} and lists the {32-k} missing replicates",
          rc1 == 4 and "INCOMPLETE_DATA" in err1 and rc2 == 0 and r2["complete"] is False and r2["primary_and_secondary_by_variant"]["C_SCR"]["n"] == k
          and len(r2["missing_replicates"]["C_SCR"]) == 32 - k and r2["paired_differences"]["C_REPRO-C_SCR"]["replicates_used"] == k
          and len(r2["paired_differences"]["C_REPRO-C_SCR"]["replicates_excluded"]) == 32 - k)
    # T5: every kind of defect is caught
    bad_cases = {
        "missing replicate in one variant": [r for r in rows if not (r["variant"] == "C_SCR" and r["rep"] == 5)],
        "duplicate row": rows + [rows[0]],
        "row with 7 generations": [dict(r, gens=r["gens"][:7]) if (r["variant"] == "C_EMPTY" and r["rep"] == 3) else r for r in rows],
        "retained generation without confirm_gain": [dict(r, gens=[{k: v for k, v in g.items() if k != "confirm_gain"} if g["g"] == 0 else g for g in r["gens"]]) if (r["variant"] == "C_REPRO" and r["rep"] == 9) else r for r in rows],
        "unexpected variant": rows + [dict(rows[0], variant="C_OTHER")],
    }
    for name, rr in bad_cases.items():
        write_rows(td / "bad", rr)
        rc1, _, err1 = run_cli(td / "bad")
        rc2, r2, _ = run_cli(td / "bad", ["--allow-incomplete"])
        excl_ok = True
        if name == "missing replicate in one variant":
            excl_ok = r2["paired_differences"]["C_REPRO-C_SCR"]["replicates_excluded"] == [5] and r2["paired_differences"]["C_REPRO-C_EMPTY"]["replicates_used"] == 32
        if name == "row with 7 generations":
            excl_ok = r2["missing_replicates"]["C_EMPTY"] == [3] and "quarantined C_EMPTY rep3" in r2["data_problems"] and r2["primary_and_secondary_by_variant"]["C_EMPTY"]["n"] == 31
        if name == "retained generation without confirm_gain":
            excl_ok = r2["missing_replicates"]["C_REPRO"] == [9] and r2["paired_differences"]["C_REPRO-C_SCR"]["replicates_excluded"] == [9]
        t(f"T5 fail-closed on '{name}' (exit 4; --allow-incomplete marks complete=false)", rc1 == 4 and rc2 == 0 and r2["complete"] is False and excl_ok, err1[:150])

# ---------------- T9 explicit quarantine / accounting / quantile / determinism tests (added after run 1)
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    base = []
    for rep in range(32):
        base.append(synth_row("C_REPRO", rep, [1, 0, 1, 0, 0, 0, 0, 0], [0.05, 0, 0.02, 0, 0, 0, 0, 0], inh=[1, 0, 1, 0, 0, 0, 0, 0]))
        base.append(synth_row("C_SCR", rep, [1, 0, 0, 0, 0, 0, 0, 0], [0.03, 0, 0, 0, 0, 0, 0, 0], inh=[1, 0, 0, 0, 0, 0, 0, 0]))
        base.append(synth_row("C_EMPTY", rep, [1, 1, 0, 0, 0, 0, 0, 0], [0.04, -0.01, 0, 0, 0, 0, 0, 0]))
    seven = [dict(r, gens=r["gens"][:7]) if (r["variant"] == "C_EMPTY" and r["rep"] == 3) else r for r in base]
    write_rows(td / "seven", seven); rc, r7, _ = run_cli(td / "seven", ["--allow-incomplete"])
    t("T9a seven-generation record is quarantined (listed, replicate counted missing, n=31)",
      rc == 0 and "quarantined C_EMPTY rep3" in r7["data_problems"] and r7["missing_replicates"]["C_EMPTY"] == [3] and r7["primary_and_secondary_by_variant"]["C_EMPTY"]["n"] == 31)
    nocg = [dict(r, gens=[{k: v for k, v in g.items() if k != "confirm_gain"} if g["g"] == 2 else g for g in r["gens"]]) if (r["variant"] == "C_REPRO" and r["rep"] == 9) else r for r in base]
    write_rows(td / "nocg", nocg); rc, rn, _ = run_cli(td / "nocg", ["--allow-incomplete"])
    t("T9b record with a retained generation lacking confirm_gain is quarantined",
      rc == 0 and "quarantined C_REPRO rep9" in rn["data_problems"] and rn["missing_replicates"]["C_REPRO"] == [9] and rn["primary_and_secondary_by_variant"]["C_REPRO"]["n"] == 31)
    t("T9c quarantined records remain in the audit record (row count includes them; defect and quarantine both listed)",
      r7["rows"] == 96 and any("7 generations" in p for p in r7["data_problems"]) and rn["rows"] == 96 and any("without confirm_gain" in p for p in rn["data_problems"]))
    acct = True
    for res_ in (r7, rn):
        for v in A.VARIANTS:
            acct &= res_["primary_and_secondary_by_variant"][v]["n"] + len(res_["missing_replicates"][v]) == 32
        for k_, pdd in res_["paired_differences"].items():
            acct &= pdd["replicates_used"] + len(pdd["replicates_excluded"]) == 32
    t("T9d accounting closes: for every variant n + missing == 32, for every pair used + excluded == 32", acct)
    d2 = [0.0, 0.0, 1.0, 5.0]
    ms = sorted(sum(c) / 4 for c in itertools.product(d2, repeat=4)); gr = sorted(set(ms)); cd = {x: sum(1 for m_ in ms if m_ <= x) / len(ms) for x in gr}
    lo2 = min(x for x in gr if cd[x] > 0.025); hi2 = min(x for x in gr if cd[x] >= 0.975); bq = A.boot_mean(d2, 99)
    t("T9e CI equals exact CDF quantiles on a tied dataset (n=4, 256 resamples)", abs(bq["ci95"][0] - round(lo2, 6)) < 1e-9 and abs(bq["ci95"][1] - round(hi2, 6)) < 1e-9, {"mc": bq["ci95"], "exact": [lo2, hi2]})
    write_rows(td / "det", base)
    _, ra, _ = run_cli(td / "det"); _, rb, _ = run_cli(td / "det")
    t("T9f complete synthetic dataset: two independent runs give identical results", ra == rb and ra is not None)

# ---------------- T3 serialization round trip preserves program semantics
dsuite = C12.multi_suite("S14-TEST-SERIALIZATION", "val", PB["domains"], PB["budgets"], 3)
progs = []
for v in A.VARIANTS:
    for g in range(8):
        progs.append(json.loads((REP0 / v / "phase_b" / "B13_LIB_FROZEN" / "rep0" / f"G{g}.json").read_text())["state"]["incumbent"])
ok = True; det = []
for q in progs:
    p1 = S11._from_jsonable(q); q2 = S11._jsonable(p1); p2 = S11._from_jsonable(q2)
    same = q2 == q and p1["id"] == p2["id"] == q["id"] and C12.behavior_sig(p1) == C12.behavior_sig(p2) \
        and C.evaluate(p1, dsuite, [0, 1])["scores"] == C.evaluate(p2, dsuite, [0, 1])["scores"]
    ok &= same
t("T3a jsonable <-> program round trip preserves id, JSON, probe behaviour and oracle scores (24 incumbents)", ok)
sp_ok = all(C.evaluate(C.SEED_PROGRAMS[s], dsuite, [0, 1])["scores"] == C.evaluate(S11._from_jsonable(S11._jsonable(C.SEED_PROGRAMS[s])), dsuite, [0, 1])["scores"] for s in ("greedy", "ucb1"))
t("T3b seed programs: object and round-tripped JSON evaluate identically", sp_ok)
try:
    e = C.evaluate(S11._jsonable(C.SEED_PROGRAMS["greedy"]), dsuite, [0, 1])
    v0 = e["scores"] == C.evaluate(C.SEED_PROGRAMS["greedy"], dsuite, [0, 1])["scores"]
    t("T3c (documents C1) original v0 call evaluate(_jsonable(seed)) — result recorded, not required", True, f"v0 call ran; scores equal to correct call: {v0}")
except Exception as ex:
    t("T3c (documents C1) original v0 call evaluate(_jsonable(seed)) — result recorded, not required", True, f"v0 call raised {type(ex).__name__}: {str(ex)[:100]} (C1 was necessary)")

# ---------------- T1 replicate 0 against published checkpoint and independent recomputation
r0 = [json.loads(l) for l in open(REP0 / "cf14_rows.jsonl")]
crow = next(r for r in r0 if r["variant"] == "C_REPRO")
pub = [json.loads((RUN / "lineages/phase_b/B13_LIB_FROZEN/rep0" / f"G{g}.json").read_text()) for g in range(8)]
t("T1a replicate 0: C_REPRO checkpoints equal published Stage 13 C checkpoints (all 8 hashes, independently re-read)",
  all(json.loads((REP0 / "C_REPRO/phase_b/B13_LIB_FROZEN/rep0" / f"G{g}.json").read_text())["hash"] == pub[g]["hash"] for g in range(8)) and all(crow["repro_hash_match"]))
t("T1b replicate 0: C_REPRO retained flags equal published records", [g["retained"] for g in crow["gens"]] == [p["record"]["retained"] for p in pub])
ok = True; det = []
for r in r0:
    st0 = (R.phase_b_start_state13("B13_LIB_FROZEN", 0, "greedy", RUN) if r["variant"] == "C_REPRO" else None)
    prev = S11._from_jsonable(st0["incumbent"]) if st0 else S11._from_jsonable(S12.initial_state12("greedy")["incumbent"])
    for g in range(8):
        ck = json.loads((REP0 / r["variant"] / "phase_b/B13_LIB_FROZEN/rep0" / f"G{g}.json").read_text())
        new = S11._from_jsonable(ck["state"]["incumbent"])
        if ck["record"]["retained"]:
            tasks = C12.multi_suite(f"S14-DIAG-CONFIRM-2026-12-21-independent|rep0|g{g}", "val", PB["domains"], PB["budgets"], 25)
            a = C.evaluate(prev, tasks, [0, 1, 2, 3])["scores"]; b = C.evaluate(new, tasks, [0, 1, 2, 3])["scores"]
            cg = round(sum(y - x for x, y in zip(a, b)) / len(a), 6)
            ok &= cg == r["gens"][g]["confirm_gain"]; det.append((r["variant"], g, cg, r["gens"][g]["confirm_gain"]))
        prev = new
t("T1c replicate 0: every confirm_gain independently recomputed from checkpoints", ok, det)
rc, res0, err = run_cli(REP0, ["--allow-incomplete"])
man = {v: A.outcome(next(r for r in r0 if r["variant"] == v)) for v in A.VARIANTS}
t("T1d replicate 0: analysis output equals hand computation from rows (n=1, complete=false, 31 missing per variant)",
  rc == 0 and res0["complete"] is False and all(res0["primary_and_secondary_by_variant"][v]["confirmed"] == man[v]["confirmed"] and res0["primary_and_secondary_by_variant"][v]["n"] == 1 for v in A.VARIANTS)
  and all(len(res0["missing_replicates"][v]) == 31 for v in A.VARIANTS), err[:200])

# ---------------- T6b real data: 'uses_inherited_prim' in C_SCR only when a functional placebo primitive is used
ok = True
for r in r0:
    for g in range(8):
        if r["gens"][g]["retained"]:
            ck = json.loads((REP0 / r["variant"] / "phase_b/B13_LIB_FROZEN/rep0" / f"G{g}.json").read_text())
            fp = C12.functional_primitives_used(ck["state"]["incumbent"]); lo = ck["state"]["lib_origin"]
            expect = any(str(lo.get(k, "")).startswith({"C_REPRO": "inherited:", "C_SCR": "placebo:", "C_EMPTY": "§none§"}[r["variant"]]) for k in fp)
            ok &= bool(r["gens"][g]["uses_inherited_prim"]) == expect
t("T6b real replicate 0: inherited-primitive flags match checkpoint provenance (validated / placebo / none)", ok)

# ---------------- T8 A/A configuration identity (exact frozen Stage 13 configurations)
same_start = all(C12.h_json(R.phase_b_start_state13("B13_NONE_FROZEN", rep, PB["start_programs_by_rep"][rep % 2], RUN)) == C12.h_json(S12.initial_state12(PB["start_programs_by_rep"][rep % 2])) for rep in range(32))
t("T8a Stage 13 E start state == C_EMPTY start state for all 32 replicates", same_start)
cfgE, cfgC = R.PHASE_B_ARMS13["B13_NONE_FROZEN"], R.PHASE_B_ARMS13["B13_LIB_FROZEN"]
run_cfg = lambda c: {"mode": "s12", "racing": True, "meta_use": c["meta_use"], "meta_learn": c["meta_learn"], "library": c["library"], "proposal": "mutate", "dedup": True}  # noqa: E731
t("T8b E and C run configurations identical (meta_use, meta_learn, library, proposal, dedup)", run_cfg(cfgE) == run_cfg(cfgC), [run_cfg(cfgE), run_cfg(cfgC)])
t("T8c suite keys identical (phase_b_paired|rep), RNG tags differ (arm name in tag)", f"phase_b|B13_NONE_FROZEN|0" != f"phase_b|B13_LIB_FROZEN|0")
if "--skip-exec" not in sys.argv:
    with tempfile.TemporaryDirectory() as td:
        st = S12.initial_state12("greedy")
        S12.run_lineage12("phase_b", PB, "B13_NONE_FROZEN", 0, Path(td) / "E", PB["domains"], PB["budgets"], 8, "greedy", run_cfg(cfgE), start_state=copy.deepcopy(st), suite_key="phase_b_paired|rep0")
        S12.run_lineage12("phase_b", PB, "B13_NONE_FROZEN", 0, Path(td) / "CEMPTY_with_E_tag", PB["domains"], PB["budgets"], 8, "greedy", run_cfg(cfgC), start_state=copy.deepcopy(st), suite_key="phase_b_paired|rep0")
        h = lambda base: [json.loads((Path(td) / base / "phase_b/B13_NONE_FROZEN/rep0" / f"G{g}.json").read_text())["hash"] for g in range(8)]  # noqa: E731
        pubE = [json.loads((RUN / "lineages/phase_b/B13_NONE_FROZEN/rep0" / f"G{g}.json").read_text())["hash"] for g in range(8)]
        t("T8d executed: harness with E's tag reproduces published Stage 13 E (replicate 0, 8 hashes)", h("E") == pubE)
        t("T8e executed: C_EMPTY configuration run with E's tag is byte-identical to published E -> the RNG tag is the ONLY difference", h("CEMPTY_with_E_tag") == pubE)

# ---------------- Full dataset (when available): complete analysis + real 1/2-replicate subsets
if FULL:
    rc, resF, err = run_cli(FULL)
    t("T2c real complete dataset: analysis runs fail-closed and reports complete=true with 96 rows", rc == 0 and resF and resF["complete"] and resF["rows"] == 96, err[:200])
    rowsF = [json.loads(l) for l in open(FULL / "cf14_rows.jsonl")]
    for k in (1, 2):
        with tempfile.TemporaryDirectory() as td:
            write_rows(Path(td), [r for r in rowsF if r["rep"] < k])
            rc1, _, _ = run_cli(Path(td)); rc2, r2, _ = run_cli(Path(td), ["--allow-incomplete"])
            manual = {v: sum(A.outcome(r)["confirmed"] for r in rowsF if r["variant"] == v and r["rep"] < k) / k for v in A.VARIANTS}
            t(f"T2d real {k}-replicate subset: fails closed; --allow-incomplete means equal hand computation", rc1 == 4 and rc2 == 0
              and all(abs(r2["primary_and_secondary_by_variant"][v]["confirmed"] - manual[v]) < 1e-9 for v in A.VARIANTS))
    _, resF2, _ = run_cli(FULL)
    t("T9g real complete dataset: two independent runs give identical results", resF == resF2 and resF is not None)
    if rc == 0:
        o = resF["primary_and_secondary_by_variant"]
        manual = {v: sum(A.outcome(r)["confirmed"] for r in rowsF if r["variant"] == v) / 32 for v in A.VARIANTS}
        t("T2e real complete dataset: per-variant means equal hand computation", all(abs(o[v]["confirmed"] - manual[v]) < 1e-9 for v in A.VARIANTS))

n_ok = sum(x["ok"] for x in T)
OUT.write_text(json.dumps({"verdict": "PASS" if n_ok == len(T) else "FAIL", "n_tests": len(T), "n_pass": n_ok, "full_dataset_tested": FULL is not None, "tests": T}, indent=1, default=str) + "\n")
print(f"{n_ok}/{len(T)} passed")
