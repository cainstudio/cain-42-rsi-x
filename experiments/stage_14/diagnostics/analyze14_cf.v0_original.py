#!/usr/bin/env python3
"""Stage 14 diagnostic D14-L analysis (EXPLORATORY): library counterfactual + proposal-randomness confounder.
Usage: python3 -I analyze14_cf.py STAGE13_DIR EVIDENCE_RUN_DIR CF_DIR OUT_JSON [--no-transfer]
- Outcomes per lineage: retains; confirmed retains (independent confirm-suite gain > 0); confirmed 2nd+ cycles.
- Paired bootstrap (10,000, seed fixed) of per-replicate differences between variants (identical RNG tag & suites).
- Cross-domain transfer: final incumbent vs start program on an independent suite of the ORIGINAL Phase A domains
  (salt S14-DIAG-XFER..., never used by search or by the Stage 13 untouched test).
- Proposal-randomness confounder (A/A): Stage 13 condition E (B13_NONE_FROZEN, own RNG tag) and C_EMPTY run the same
  configuration except the RNG tag, so their per-replicate differences measure tag-induced noise alone."""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

S13 = Path(sys.argv[1]).resolve(); RUN = Path(sys.argv[2]).resolve(); CF = Path(sys.argv[3]).resolve(); OUT = Path(sys.argv[4])
XFER = "--no-transfer" not in sys.argv
XFER_SALT = "S14-DIAG-XFER-2026-12-21-independent"
sys.path.insert(0, str(S13)); sys.path.insert(0, str(S13 / "src"))
rows = [json.loads(l) for l in open(CF / "cf14_rows.jsonl")]
V = defaultdict(dict)
for r in rows:
    V[r["variant"]][r["rep"]] = r
variants = sorted(V); reps = sorted(set.intersection(*[set(V[v]) for v in variants]))
res = {"exploratory": True, "variants": variants, "replicates_complete_in_all_variants": len(reps),
       "rows": len(rows), "missing": {v: sorted(set(range(32)) - set(V[v])) for v in variants},
       "c_repro_hash_reproduction": {"lineages": len(V.get("C_REPRO", {})),
                                     "all_8_gens_match": sum(all(r["repro_hash_match"]) for r in V.get("C_REPRO", {}).values())},
       "equal_compute_runs_per_lineage": sorted({r["compute_runs"] for r in rows})}


def outcome(r):
    gs = r["gens"]; ret = [g for g in gs if g["retained"]]
    conf = [g for g in ret if g.get("confirm_gain", 0) > 0]
    return {"retains": len(ret), "confirmed": len(conf), "confirmed_2plus": max(0, len(conf) - 1),
            "ge2_confirmed": int(len(conf) >= 2), "false_retains": len(ret) - len(conf),
            "retains_after_first": max(0, len(ret) - 1)}


O = {v: {rep: outcome(V[v][rep]) for rep in reps} for v in variants}


def dist(xs):
    return {"0": sum(1 for x in xs if x == 0), "1": sum(1 for x in xs if x == 1), "2": sum(1 for x in xs if x == 2), "3+": sum(1 for x in xs if x >= 3)}


def boot(d, seed, n=10000):
    rng = random.Random(seed); m = sum(d) / len(d); bs = []
    for _ in range(n):
        s = [d[rng.randrange(len(d))] for _ in d]; bs.append(sum(s) / len(s))
    bs.sort()
    return {"mean_diff": round(m, 4), "ci95": [round(bs[int(0.025 * n)], 4), round(bs[int(0.975 * n) - 1], 4)],
            "p_two_sided": round(min(1.0, 2 * min(sum(1 for b in bs if b <= 0) / n, sum(1 for b in bs if b >= 0) / n)), 4), "n": len(d)}


summ = {}
for v in variants:
    o = O[v]; all_ret = [g for rep in reps for g in V[v][rep]["gens"] if g["retained"]]
    inh = [g for g in all_ret if g.get("uses_inherited_prim")]; non = [g for g in all_ret if not g.get("uses_inherited_prim")]
    summ[v] = {k: round(sum(x[k] for x in o.values()) / len(o), 4) for k in ("retains", "confirmed", "confirmed_2plus", "ge2_confirmed", "false_retains", "retains_after_first")}
    summ[v]["distribution_confirmed_cycles"] = dist([x["confirmed"] for x in o.values()])
    summ[v]["false_positive_rate_of_retains"] = round(sum(x["false_retains"] for x in o.values()) / max(1, sum(x["retains"] for x in o.values())), 4)
    summ[v]["retains_using_inherited_primitive"] = len(inh)
    summ[v]["mean_confirm_gain_with_inherited_prim"] = round(sum(g["confirm_gain"] for g in inh) / len(inh), 5) if inh else None
    summ[v]["mean_confirm_gain_without_inherited_prim"] = round(sum(g["confirm_gain"] for g in non) / len(non), 5) if non else None
    summ[v]["retain_rate_by_generation"] = [round(sum(V[v][rep]["gens"][g]["retained"] for rep in reps) / len(reps), 4) for g in range(8)]
res["by_variant"] = summ
pairs = [("C_REPRO", "C_SCR"), ("C_REPRO", "C_EMPTY"), ("C_SCR", "C_EMPTY")]
res["paired_differences"] = {}
for i, (a, b) in enumerate(pairs):
    if a in O and b in O:
        res["paired_differences"][f"{a}-{b}"] = {k: boot([O[a][r][k] - O[b][r][k] for r in reps], 1400 + 10 * i + j)
                                                 for j, k in enumerate(("confirmed", "confirmed_2plus", "ge2_confirmed", "retains"))}

# Proposal-randomness confounder: E (Stage 13, own tag) vs C_EMPTY (C's tag), same configuration otherwise
E = {}
for rep in reps:
    d = RUN / "lineages" / "phase_b" / "B13_NONE_FROZEN" / f"rep{rep}"
    E[rep] = sum(json.loads((d / f"G{g}.json").read_text())["record"]["retained"] for g in range(8))
Cs13 = {}
for rep in reps:
    d = RUN / "lineages" / "phase_b" / "B13_LIB_FROZEN" / f"rep{rep}"
    Cs13[rep] = sum(json.loads((d / f"G{g}.json").read_text())["record"]["retained"] for g in range(8))
if "C_EMPTY" in O:
    aa = [O["C_EMPTY"][r]["retains"] - E[r] for r in reps]
    sd = lambda xs: (sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5  # noqa: E731
    stage13_pairs = [Cs13[r] - E[r] for r in reps]                              # Stage 13 design: different tags
    shared_pairs = [O["C_REPRO"][r]["retains"] - O["C_EMPTY"][r]["retains"] for r in reps] if "C_REPRO" in O else None
    res["proposal_randomness_confounder"] = {
        "A_A_test_C_EMPTY_minus_E_same_config_different_tag": {"nonzero_replicates": sum(1 for x in aa if x != 0), "n": len(aa),
                                                               "sd": round(sd(aa), 4), **boot(aa, 1490)},
        "stage13_design_C_minus_E_retains_sd": round(sd(stage13_pairs), 4),
        "shared_tag_design_C_REPRO_minus_C_EMPTY_retains_sd": round(sd(shared_pairs), 4) if shared_pairs else None,
        "C_REPRO_equals_stage13_C_retains_all_reps": all(O["C_REPRO"][r]["retains"] == Cs13[r] for r in reps) if "C_REPRO" in O else None,
        "note": "With identical configuration, the shared-tag A/A difference is exactly 0 by construction (determinism, shown by C_REPRO reproducing the published C). The C_EMPTY-vs-E differences are pure tag-induced proposal noise that the Stage 13 design added to every between-arm comparison."}

# Cross-domain transfer of final incumbents (original Phase A domains, independent salt)
if XFER:
    import run13 as R
    C, C12, S11 = R.C, R.C12, R.S11
    PRE = json.loads((RUN / "prereg_frozen.json").read_text()); PA = PRE["phase_a"]
    assert XFER_SALT not in (PA["search_salt"], PRE["phase_b"]["search_salt"], PRE["test"]["salt"])
    xf = {}
    runs = 0
    for v in variants:
        gains = []
        for rep in reps:
            d = CF / v / "phase_b" / "B13_LIB_FROZEN" / f"rep{rep}"
            fin = json.loads((d / "G7.json").read_text())["state"]["incumbent"]
            sp = PRE["phase_b"]["start_programs_by_rep"][rep % 2]
            tasks = C12.multi_suite(f"{XFER_SALT}|rep{rep}", "val", PA["domains"], PA["budgets"], 10)
            a = C.evaluate(S11._jsonable(C.SEED_PROGRAMS[sp]), tasks, [0, 1]); b = C.evaluate(S11._from_jsonable(fin), tasks, [0, 1])
            runs += a["n_runs"] + b["n_runs"]
            gains.append(b["mean"] - a["mean"])
        xf[v] = gains
    res["cross_domain_transfer_final_vs_start"] = {v: {"mean_gain": round(sum(g) / len(g), 5), "positive_reps": sum(1 for x in g if x > 0), "n": len(g)} for v, g in xf.items()}
    res["cross_domain_transfer_paired"] = {f"{a}-{b}": boot([x - y for x, y in zip(xf[a], xf[b])], 1500 + i) for i, (a, b) in enumerate(pairs) if a in xf and b in xf}
    res["cross_domain_transfer_oracle_runs"] = runs
OUT.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
print(json.dumps(res, indent=1)[:5000])
