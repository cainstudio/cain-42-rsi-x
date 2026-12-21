#!/usr/bin/env python3
"""Stage 14 diagnostic D14-L analysis (EXPLORATORY): library counterfactual + proposal-randomness confounder.
Revision 2 (corrections C1-C8 documented in ANALYZE14_CF_CHANGES.md; original preserved as analyze14_cf.v0_original.py).

Usage: python3 -I analyze14_cf.py STAGE13_DIR EVIDENCE_RUN_DIR CF_DIR OUT_JSON [--no-transfer] [--allow-incomplete]

Fail-closed completeness (C3): every variant must contain replicates 0..31 exactly once, every row must have 8 generations,
and every retained generation must carry a confirm_gain. Otherwise the script exits with status 4, unless
--allow-incomplete (test use only) is given, in which case "complete": false is recorded and every summary states its n.
Missing replicates are never dropped silently: pairwise statistics use only replicates present in BOTH variants, and
the excluded replicate ids are listed next to each statistic.

Outcome hierarchy (C5):
  primary diagnostic outcome  : retains confirmed on the independent confirm suite (gain > 0), per lineage
  secondary diagnostic        : confirmed 2nd+ cycles, P(>=2 confirmed), cumulative confirmed gain, unconfirmed retains
  exploratory_secondary       : cross-domain transfer of final incumbents (original Phase A domains)
All of it is exploratory relative to Stage 13 (whose outcomes were seen before this analysis was written)."""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

VARIANTS = ("C_REPRO", "C_SCR", "C_EMPTY")
EXPECTED_REPS = list(range(32))
G = 8
XFER_SALT = "S14-DIAG-XFER-2026-12-21-independent"


class Incomplete(Exception):
    pass


def load(cf_dir):
    rows = [json.loads(l) for l in open(Path(cf_dir) / "cf14_rows.jsonl")]
    V = defaultdict(dict); problems = []
    for r in rows:
        if r["rep"] in V[r["variant"]]:
            problems.append(f"duplicate {r['variant']} rep{r['rep']}")
        V[r["variant"]][r["rep"]] = r
        if len(r["gens"]) != G:
            problems.append(f"{r['variant']} rep{r['rep']}: {len(r['gens'])} generations")
        for g in r["gens"]:
            if g["retained"] and "confirm_gain" not in g:
                problems.append(f"{r['variant']} rep{r['rep']} G{g['g']}: retained without confirm_gain")
    # C8 (revision 2): a row with a structural defect is QUARANTINED: removed from analysis, listed, and its replicate
    # counted as missing for that variant (never analysed partially, never silently dropped).
    quarantined = []
    for v in list(V):
        for rep, r in list(V[v].items()):
            if len(r["gens"]) != G or any(g["retained"] and "confirm_gain" not in g for g in r["gens"]):
                quarantined.append(f"{v} rep{rep}"); del V[v][rep]
    problems += [f"quarantined {q}" for q in quarantined]
    missing = {v: [x for x in EXPECTED_REPS if x not in V.get(v, {})] for v in VARIANTS}
    unexpected = sorted({v for v in V if v not in VARIANTS})
    for v in unexpected:
        del V[v]
    return rows, V, missing, problems, unexpected


def outcome(r):
    ret = [g for g in r["gens"] if g["retained"]]
    conf = [g for g in ret if g["confirm_gain"] > 0]
    return {"retains": len(ret), "confirmed": len(conf), "confirmed_2plus": max(0, len(conf) - 1), "ge2_confirmed": int(len(conf) >= 2),
            "unconfirmed_retains": len(ret) - len(conf), "cumulative_confirmed_gain": round(sum(g["confirm_gain"] for g in conf), 6)}


def boot_mean(d, seed, n=10000):
    """Percentile bootstrap of the mean. CI = [b(0.025), b(0.975)] using order statistics at int(0.025n), int(0.975n)-1.
    p_two_sided = min(1, 2*min(P*(b<=0), P*(b>=0))) (bootstrap sign test). Deterministic for a given seed."""
    if not d:
        return {"mean_diff": None, "ci95": None, "p_two_sided": None, "n": 0}
    rng = random.Random(seed); m = sum(d) / len(d); bs = []
    for _ in range(n):
        s = [d[rng.randrange(len(d))] for _ in d]; bs.append(sum(s) / len(s))
    bs.sort()
    return {"mean_diff": round(m, 6), "ci95": [round(bs[int(0.025 * n)], 6), round(bs[int(0.975 * n) - 1], 6)],
            "p_two_sided": round(min(1.0, 2 * min(sum(1 for b in bs if b <= 0) / n, sum(1 for b in bs if b >= 0) / n)), 4), "n": len(d)}


def boot_two_sample(a, b, seed, n=10000):
    """Unpaired percentile bootstrap of mean(a) - mean(b)."""
    if not a or not b:
        return {"mean_diff": None, "ci95": None, "n_a": len(a), "n_b": len(b)}
    rng = random.Random(seed); bs = []
    for _ in range(n):
        sa = [a[rng.randrange(len(a))] for _ in a]; sb = [b[rng.randrange(len(b))] for _ in b]
        bs.append(sum(sa) / len(sa) - sum(sb) / len(sb))
    bs.sort()
    return {"mean_diff": round(sum(a) / len(a) - sum(b) / len(b), 6), "ci95": [round(bs[int(0.025 * n)], 6), round(bs[int(0.975 * n) - 1], 6)], "n_a": len(a), "n_b": len(b)}


def sd(xs):
    return round((sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5, 6) if len(xs) > 1 else None


def dist(xs):
    return {"0": sum(1 for x in xs if x == 0), "1": sum(1 for x in xs if x == 1), "2": sum(1 for x in xs if x == 2), "3+": sum(1 for x in xs if x >= 3), "n": len(xs)}


def stage13_retains(run, arm, reps):
    out = {}
    for rep in reps:
        d = Path(run) / "lineages" / "phase_b" / arm / f"rep{rep}"
        out[rep] = sum(json.loads((d / f"G{g}.json").read_text())["record"]["retained"] for g in range(G))
    return out


def analyze(s13, run, cf_dir, transfer=True, allow_incomplete=False):
    rows, V, missing, problems, unexpected = load(cf_dir)
    complete = not problems and not unexpected and all(not m for m in missing.values())
    if not complete and not allow_incomplete:
        raise Incomplete(json.dumps({"missing": missing, "problems": problems, "unexpected_variants": unexpected}))
    res = {"exploratory": True, "analysis_revision": 2, "complete": complete, "expected_replicates_per_variant": len(EXPECTED_REPS),
           "missing_replicates": missing, "data_problems": problems, "rows": len(rows),
           "c_repro_hash_reproduction": {"lineages": len(V.get("C_REPRO", {})), "all_8_gens_match": sum(all(r["repro_hash_match"]) for r in V.get("C_REPRO", {}).values())},
           "equal_compute_runs_per_lineage": sorted({r["compute_runs"] for r in rows})}
    O = {v: {rep: outcome(r) for rep, r in V.get(v, {}).items()} for v in VARIANTS}
    KEYS = ("retains", "confirmed", "confirmed_2plus", "ge2_confirmed", "unconfirmed_retains", "cumulative_confirmed_gain")
    summ = {}
    for v in VARIANTS:
        o = O[v]; n = len(o)
        if not n:
            summ[v] = {"n": 0}; continue
        all_ret = [g for r in V[v].values() for g in r["gens"] if g["retained"]]
        summ[v] = {k: round(sum(x[k] for x in o.values()) / n, 6) for k in KEYS}
        summ[v]["n"] = n
        summ[v]["distribution_confirmed_cycles"] = dist([x["confirmed"] for x in o.values()])
        summ[v]["unconfirmed_retain_rate"] = {"rate": round(sum(x["unconfirmed_retains"] for x in o.values()) / max(1, len(all_ret)), 6), "n_retains": len(all_ret),
                                              "note": "retained but confirm-suite gain <= 0; a noisy proxy for false retains, not a ground-truth false-positive rate"}
        summ[v]["retain_rate_by_generation"] = {"rates": [round(sum(r["gens"][g]["retained"] for r in V[v].values()) / n, 6) for g in range(G)], "n": n}
    res["primary_and_secondary_by_variant"] = summ
    res["paired_differences"] = {}
    for i, (a, b) in enumerate((("C_REPRO", "C_SCR"), ("C_REPRO", "C_EMPTY"), ("C_SCR", "C_EMPTY"))):
        common = sorted(set(O[a]) & set(O[b]))
        excl = sorted((set(O[a]) | set(O[b]) | set(EXPECTED_REPS)) - set(common))
        res["paired_differences"][f"{a}-{b}"] = {"replicates_used": len(common), "replicates_excluded": excl,
                                                 **{k: boot_mean([O[a][r][k] - O[b][r][k] for r in common], 1400 + 10 * i + j) for j, k in enumerate(KEYS)}}

    def gains(v, pred):
        return [g["confirm_gain"] for r in V.get(v, {}).values() for g in r["gens"] if g["retained"] and pred(g)]
    inh_valid = gains("C_REPRO", lambda g: g.get("uses_inherited_prim"))
    inh_scr = gains("C_SCR", lambda g: g.get("uses_inherited_prim"))
    empty_all = gains("C_EMPTY", lambda g: True)
    mean = lambda xs: round(sum(xs) / len(xs), 6) if xs else None  # noqa: E731
    res["primitive_utility_vs_controls"] = {
        "definition": "confirm-suite gain of retains whose incumbent functionally uses an inherited primitive (validated in C_REPRO, scrambled in C_SCR), compared with all retains of C_EMPTY (no inherited primitive) and with each other",
        "C_REPRO_retains_using_validated_prim": {"n": len(inh_valid), "mean_confirm_gain": mean(inh_valid)},
        "C_SCR_retains_using_scrambled_prim": {"n": len(inh_scr), "mean_confirm_gain": mean(inh_scr)},
        "C_EMPTY_all_retains": {"n": len(empty_all), "mean_confirm_gain": mean(empty_all)},
        "validated_minus_scrambled": boot_two_sample(inh_valid, inh_scr, 1460),
        "validated_minus_empty": boot_two_sample(inh_valid, empty_all, 1461),
        "scrambled_minus_empty": boot_two_sample(inh_scr, empty_all, 1462),
        "lineage_level_note": "Lineage-level paired differences (paired_differences.*) are the primary test; this retain-level comparison is descriptive (conditioned on being retained)."}
    if O["C_EMPTY"]:
        reps = sorted(O["C_EMPTY"])
        E = stage13_retains(run, "B13_NONE_FROZEN", reps); C13 = stage13_retains(run, "B13_LIB_FROZEN", reps)
        aa = [O["C_EMPTY"][r]["retains"] - E[r] for r in reps]
        sh = [O["C_REPRO"][r]["retains"] - O["C_EMPTY"][r]["retains"] for r in reps if r in O["C_REPRO"]]
        res["proposal_randomness_confounder"] = {
            "A_A_C_EMPTY_minus_E_retains": {"nonzero_replicates": sum(1 for x in aa if x != 0), "sd": sd(aa), **boot_mean(aa, 1490)},
            "stage13_design_C_minus_E_retains_sd": sd([C13[r] - E[r] for r in reps]),
            "shared_tag_design_C_REPRO_minus_C_EMPTY_retains_sd": sd(sh),
            "C_REPRO_equals_stage13_C_retains_all_reps": all(O["C_REPRO"][r]["retains"] == C13[r] for r in reps if r in O["C_REPRO"]),
            "n": len(reps),
            "note": "E and C_EMPTY share start state, arm configuration and suites (tested in test_analyze14_cf.py); only the RNG tag differs. Their differences are tag-induced proposal noise."}
    if transfer:
        sys.path.insert(0, str(s13)); sys.path.insert(0, str(Path(s13) / "src"))
        import run13 as R
        C, C12, S11 = R.C, R.C12, R.S11
        PRE = json.loads((Path(run) / "prereg_frozen.json").read_text()); PA = PRE["phase_a"]
        assert XFER_SALT not in (PA["search_salt"], PRE["phase_b"]["search_salt"], PRE["test"]["salt"])
        xf, runs = {}, 0
        for v in VARIANTS:
            xf[v] = {}
            for rep in sorted(V.get(v, {})):
                fin = json.loads((Path(cf_dir) / v / "phase_b" / "B13_LIB_FROZEN" / f"rep{rep}" / f"G{G-1}.json").read_text())["state"]["incumbent"]
                sp = PRE["phase_b"]["start_programs_by_rep"][rep % 2]
                tasks = C12.multi_suite(f"{XFER_SALT}|rep{rep}", "val", PA["domains"], PA["budgets"], 10)
                a = C.evaluate(C.SEED_PROGRAMS[sp], tasks, [0, 1]); b = C.evaluate(S11._from_jsonable(fin), tasks, [0, 1])
                runs += a["n_runs"] + b["n_runs"]; xf[v][rep] = b["mean"] - a["mean"]
        pairs = {}
        for i, (a, b) in enumerate((("C_REPRO", "C_SCR"), ("C_REPRO", "C_EMPTY"), ("C_SCR", "C_EMPTY"))):
            common = sorted(set(xf[a]) & set(xf[b]))
            pairs[f"{a}-{b}"] = boot_mean([xf[a][r] - xf[b][r] for r in common], 1500 + i)
        res["exploratory_secondary_cross_domain_transfer"] = {
            "label": "EXPLORATORY SECONDARY: final incumbent minus start program on an independent suite of the original Phase A domains; not a primary outcome",
            "by_variant": {v: {"mean_gain": mean(list(g.values())), "positive_reps": sum(1 for x in g.values() if x > 0), "n": len(g)} for v, g in xf.items()},
            "paired": pairs, "oracle_runs": runs}
    return res


if __name__ == "__main__":
    s13, run, cf, out = sys.argv[1:5]
    try:
        res = analyze(s13, run, cf, transfer="--no-transfer" not in sys.argv, allow_incomplete="--allow-incomplete" in sys.argv)
    except Incomplete as e:
        sys.stderr.write(f"INCOMPLETE_DATA (fail closed): {e}\n"); sys.exit(4)
    Path(out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: res[k] for k in ("complete", "rows", "missing_replicates", "c_repro_hash_reproduction")}, indent=1))
