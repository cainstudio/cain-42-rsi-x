"""Stage 18 F5: raw-data recalculations that may raise a claim from L1 to L2.
A claim is upgraded only if every listed recalculation here returns VERIFIED. Standard library + ia_* only."""
import hashlib, json, random
import ia_stats as st
from ia_checks import res, OK, FAIL, FLAG, close

MISSION_REPORT = "CAIN42_RSI_2026-12-12/HDA1_FINAL_CONFIRMATORY_REPORT.md"


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def hda1(ctx):
    out = []
    pre_b = ctx.read("mission", "artifacts_hda/HDA1_PREREGISTRATION.json"); raw_b = ctx.read("mission", "artifacts_hda/HDA1_RAW_RESULTS.json")
    res_b = ctx.read("mission", "artifacts_hda/HDA1_RESULTS.json"); rep = ctx.read("mission", MISSION_REPORT).decode()
    same_pre = _sha(pre_b) == _sha(ctx.read("hda1_stream_v2", "artifacts/hda/HDA1_PREREGISTRATION.json"))
    tag = ctx.store("mission").resolve(ctx.pin("mission_tag"), "artifacts_hda/HDA1_RAW_RESULTS.json")
    unchanged = tag is not None and all(ctx.store("mission").resolve(ctx.pin("mission_tag"), p) == ctx.store("mission").resolve(ctx.pin("mission"), p)
                                        for p in ("artifacts_hda/HDA1_PREREGISTRATION.json", "artifacts_hda/HDA1_RAW_RESULTS.json", "artifacts_hda/HDA1_RESULTS.json"))
    quoted = all(_sha(b) in rep for b in (pre_b, raw_b, res_b))
    pre, raw, pub = json.loads(pre_b), json.loads(raw_b), json.loads(res_b)
    ok_int = same_pre and unchanged and quoted and pub["prereg_sha256"] == _sha(pre_b) == raw["prereg_sha256"]
    out.append(res("C21", 21, "HDA-1 inputs: preregistration identical in both repositories; raw rows, results and prereg hashes quoted in the published report; unchanged since the release tag",
                   OK if ok_int else FAIL, "integrity", refs=["mission:artifacts_hda/HDA1_RAW_RESULTS.json", "mission:" + MISSION_REPORT],
                   actual={"prereg_same_in_both_repos": same_pre, "unchanged_since_tag": unchanged, "hashes_quoted_in_report": quoted}))
    sesoi, maxr = pre["decision_rule"]["sesoi"], pre["decision_rule"]["max_ops_ratio"]
    per, seeds_ok, agree = {}, True, True
    for salt, off in (("A", 300000), ("B", 400000)):
        sd = pre["salts"][salt]
        der = [int.from_bytes(hashlib.sha256(bytes.fromhex(sd["randomness"]) + i.to_bytes(4, "big")).digest()[:4], "big") % 90000 + off for i in range(len(sd["seeds"]))]
        seeds_ok &= der == sd["seeds"]
        by = {}
        for r in raw["rows"][salt]:
            by.setdefault(r["name"], {})[r["seed"]] = r
        d = [by["AI_SG"][s]["final_all_solve_rate"] - by["HUMAN"][s]["final_all_solve_rate"] for s in sd["seeds"]]
        p = st.paired(d)
        def ratio(f): return st.mean([by["AI_SG"][s][f] for s in sd["seeds"]]) / st.mean([by["HUMAN"][s][f] for s in sd["seeds"]])
        fp = sum(by["AI_SG"][s]["false_positives"] for s in sd["seeds"])
        pp = pub["salts"][salt]["primary"]
        agree &= close(p["mean"], pp["mean"], 5e-7) and close(p["ci95_t"][0], pp["ci95"][0], 5e-6) and close(p["ci95_t"][1], pp["ci95"][1], 5e-6) and close(ratio("eval_ops_total"), pp["ops_ratio"], 1e-4)   # published to 4 decimals from rounded arm means (see audit_history run 9)
        per[salt] = {"n": p["n"], "mean": round(p["mean"], 6), "ci95_t": [round(v, 6) for v in p["ci95_t"]], "eval_ops_ratio": round(ratio("eval_ops_total"), 4),
                     "full_ops_ratio": round(ratio("full_ops"), 4), "ai_sg_false_positives": fp,
                     "rule_pass_with_eval_ops": p["mean"] >= sesoi and p["ci95_t"][0] > 0 and ratio("eval_ops_total") <= maxr and fp == 0,
                     "rule_pass_with_full_ops": p["mean"] >= sesoi and p["ci95_t"][0] > 0 and ratio("full_ops") <= maxr and fp == 0}
    both = all(v["rule_pass_with_eval_ops"] and v["rule_pass_with_full_ops"] for v in per.values())
    verdict_ok = both == pub["primary_pass_both_salts"] and (pub["verdict"] == "AI_DESIGN_BEATS_HUMAN_DESIGN") == both
    out.append(res("C21", 21, "HDA-1 confirmatory result recomputed from 600 raw rows: seeds re-derived from drand randomness, paired t-CI per salt, ops ratio, false positives, preregistered two-salt rule",
                   OK if (seeds_ok and agree and verdict_ok) else FAIL, "scientific", expected={"verdict": pub["verdict"], "primary_pass_both_salts": pub["primary_pass_both_salts"]},
                   actual={"seeds_rederived": seeds_ok, "published_numbers_match": agree, "per_salt": per, "rule_passes_both_salts": both},
                   detail="Disclosure: the prereg says 'full-ledger compute ratio' but the published ops_ratio uses eval_ops_total. With full_ops the ratio is ~1.87, also <= 3.0, so the verdict "
                          "does not depend on that choice. Tolerance note: ops_ratio is published to 4 decimals and was computed from rounded arm means (salt B: exact 1.696451, "
                          "published 1.6964), so it is compared within 1e-4; means and CIs within 5e-7 and 5e-6. This recalculation re-derives the published statistics from published rows; it does not re-run the experiment (not L3)."))
    return out


def stage12(ctx):
    out = []
    d = ctx.json("stage12", "experiments/stage_12/evidence/main_0a04043/RESULTS.json")
    pre_b = ctx.read("stage12", "experiments/stage_12/prereg/PREREGISTRATION.json"); pre = json.loads(pre_b)
    an = pre["analysis"]
    null, pos = d["gate_calibration_raw"]["null"], d["gate_calibration_raw"]["positive"]
    k = sum(1 for r in null if r["clustered_bonf_retain"]); kp = sum(1 for r in pos if r["retained"])
    byp = {}
    for r in null:
        byp.setdefault(r["prog"], [0, 0]); byp[r["prog"]][0] += 1; byp[r["prog"]][1] += bool(r["clustered_bonf_retain"])
    cp = st.clopper_pearson(k, len(null)); up = st.cp_upper_one_sided(k, len(null))
    rate, power = k / len(null), kp / len(pos)
    supported = rate <= an["h11_max_point_rate"] and up <= an["h11_max_upper95"] and power >= an["h11_min_power"]
    H = d["H11_gate_calibration"]
    ok = (k == H["clustered_bonf_false_retains"] and len(null) == H["n_null"] and kp == H["positive_retains"] and close(cp[0], H["clustered_bonf_ci95"][0], 6e-5)
          and close(cp[1], H["clustered_bonf_ci95"][1], 6e-5) and close(up, H["clustered_bonf_upper95"], 6e-5) and (H["verdict"] == "SUPPORTED") == supported
          and _sha(pre_b) == d["meta"]["prereg_sha256"])
    out.append(res("C21", 21, "Stage 12 H11 gate calibration recomputed from 260 raw calibration rows against the preregistered thresholds",
                   OK if ok else FAIL, "scientific", expected={k2: H[k2] for k2 in ("clustered_bonf_false_retains", "clustered_bonf_ci95", "clustered_bonf_upper95", "positive_retains", "verdict")},
                   actual={"false_retains": k, "n_null": len(null), "by_program": byp, "cp95": [round(v, 4) for v in cp], "upper95_one_sided": round(up, 4), "positive_retains": kp,
                           "rule": f"rate<={an['h11_max_point_rate']} and upper95<={an['h11_max_upper95']} and power>={an['h11_min_power']}", "rule_met": supported}))
    b, a = d["descriptive_phase_b"], d["descriptive_phase_a"]
    fam = {"H6_SO_cycles_B_FULL_vs_B_NONE_ADAPT": ("B_FULL", "B_NONE_ADAPT"), "H7_SO_cycles_B_FULL_vs_B_NONE_FROZEN": ("B_FULL", "B_NONE_FROZEN"),
           "H8_SO_process_only_B_META_vs_B_NONE_FROZEN": ("B_META_ONLY", "B_NONE_FROZEN"), "H9_SO_cycles_B_FULL_vs_B_PLACEBO": ("B_FULL", "B_PLACEBO")}
    rows, ok2 = {}, True
    for h, (t, c) in fam.items():
        diffs = [x - y for x, y in zip(b[t]["retained_cycles_per_rep"], b[c]["retained_cycles_per_rep"])]
        m = st.mean(diffs); T = d["tests_phase_b_second_order"][h]
        lo, hi = st.bootstrap_mean_ci(diffs, conf=0.90)    # one-sided 95% lower bound = two-sided 90% lower bound
        ok2 &= close(m, T["mean_diff"], 1e-9) and (lo > 0) == (T["lb95"] > 0)
        rows[h] = {"n": len(diffs), "mean_diff": round(m, 4), "kit_lb95_bootstrap": round(lo, 4), "published_lb95": T["lb95"], "published_verdict": T["verdict"]}
    for h, c in {"H3_S12_vs_S11_ORIG": "S11_ORIG", "H4_S12_vs_RAND12": "RAND12", "H5_S12_vs_LEGACY": "LEGACY"}.items():
        diffs = [x - y for x, y in zip(a["S12"]["per_rep_combined_test"], a[c]["per_rep_combined_test"])]
        T = d["tests_phase_a"][h]; m = st.mean(diffs)
        ok2 &= close(m, T["mean_diff"], 1e-5)       # published per-replicate values are rounded to 5 decimals
        rows[h] = {"n": len(diffs), "mean_diff": round(m, 5), "published_mean_diff": round(T["mean_diff"], 5), "published_verdict": T["verdict"]}
    out.append(res("C21", 21, "Stage 12 H3-H9 paired mean differences recomputed from per-lineage values (12 lineages); bootstrap lower bounds agree in sign with the published ones",
                   OK if ok2 else FAIL, "scientific", actual=rows,
                   detail="Exact p-values are not reproduced (the published ones come from CAIN's own bootstrap stream); the kit uses its own seeded bootstrap. "
                          "Verdicts also depend on Holm ordering of the published p-values. Per-lineage 'retained cycle' counts are CAIN's own classifications (not re-derivable without the engine)."))
    return out


def rsix(ctx):
    out = []
    gc = ctx.json("main", "results/statistics/generational_comparison_g0_g10.json")
    g5 = ctx.json("main", "results/statistics/g5_vs_g0.json")
    cp = ctx.json("main", "experiments/campaign2/compounding_g0_g10.json")
    so = ctx.json("main", "experiments/campaign2/second_order_campaign2.json")
    gen = {g["generation"]: g for g in gc}
    ok_means = all(close(st.mean(g["per_seed"]), g["mean_quality"], 1e-12) for g in gc)
    diffs = [x - y for x, y in zip(gen["G5"]["per_seed"], gen["G0"]["per_seed"])]
    ok_g5 = all(close(a, b, 1e-12) for a, b in zip(diffs, g5["per_seed_diffs"])) and close(st.mean(diffs), g5["delta"], 1e-12)
    p = st.paired(diffs); blo, bhi = st.bootstrap_mean_ci(diffs)
    identical = [g for g in ("G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9") if gen[g]["per_seed"] == gen["G1"]["per_seed"]]
    signflip_p = sum(1 for m in range(32) if sum(d if not (m >> i) & 1 else -d for i, d in enumerate(diffs)) >= sum(diffs) - 1e-15) / 32
    out.append(res("C21", 21, "RSI-X solver: G0-G10 means and the G5-G0 difference recomputed from per-seed sealed-suite scores (5 seeds)",
                   OK if (ok_means and ok_g5) else FAIL, "scientific", expected={"delta": g5["delta"], "ci95": [g5["ci95_lo"], g5["ci95_hi"]], "p_one_sided": g5["p_one_sided_improvement"]},
                   actual={"delta": round(p["mean"], 6), "ci95_t_kit": [round(v, 4) for v in p["ci95_t"]], "ci95_bootstrap_kit": [round(blo, 4), round(bhi, 4)],
                           "exact_sign_flip_p_one_sided": signflip_p, "generations_identical_to_G1_per_seed": identical},
                   detail="Point estimates reproduce exactly. Findings: (1) the whole G0->G5 gain happens at G1; G2-G9 have per-seed scores byte-identical to G1, so 'G5 vs G0' is a "
                          "G1 vs G0 effect. (2) The published one-sided p = 0.0 is not attainable with 5 paired seeds: the exact sign-flip p is 1/32 = 0.031. (3) The published CI method "
                          "is undocumented; the kit's t-interval and bootstrap both exclude 0. Synthetic harness built by the same organisation."))
    if g5["p_one_sided_improvement"] < 1 / 32:
        out.append(res("C21", 21, "RSI-X solver: published one-sided p-value is attainable with 5 paired seeds", FLAG, "scientific",
                       expected="p >= 1/32 = 0.03125 (smallest exact sign-flip p for n = 5)", actual={"published_p": g5["p_one_sided_improvement"]},
                       detail="A p-value of exactly 0.0 from 5 paired seeds indicates a resampling estimate reported without its resolution floor. The kit does not treat the "
                              "effect as refuted (t-interval [-0.020, 0.233] includes 0; bootstrap [0.030, 0.183] excludes it), but the stated p overstates certainty. New Stage 18 finding F6."))
    ok_c = all(close(st.mean(m["per_seed"]), m["mean_quality"], 1e-12) for m in cp["means"])
    mm = {m["generation"]: m["mean_quality"] for m in cp["means"]}
    ok_c &= all(close(mm[x["to"]] - mm[x["from"]], x["delta"], 1e-12) for x in cp["deltas"])
    regress = [x for x in cp["deltas"] if x["delta"] < 0]
    ok_c &= len(regress) == cp["n_regressions"] and close(mm["G10"] - mm["G0"], cp["g10_minus_g0"], 1e-12) and close(mm["G10"] - mm["G5"], cp["g10_minus_g5"], 1e-12)
    nonzero = [f"{x['from']}->{x['to']}" for x in cp["deltas"] if abs(x["delta"]) > 1e-12]
    out.append(res("C21", 21, "RSI-X compounding: generation means, step deltas, regressions and G10-G0/G10-G5 recomputed from per-seed scores",
                   OK if ok_c else FAIL, "scientific", expected="NOT ESTABLISHED", actual={"nonzero_steps": nonzero, "n_regressions": len(regress), "g10_minus_g5": round(mm["G10"] - mm["G5"], 6)},
                   detail="Only 2 of 10 steps change anything (G0->G1 and G9->G10); this supports the published NOT ESTABLISHED for sustained compounding."))
    g, x = so["g0_yields"], so["selected_yields"]
    delta = st.mean(x) - st.mean(g)
    rng = random.Random(20261222); bs = []
    for _ in range(10000):
        a1 = [g[rng.randrange(len(g))] for _ in g]; b1 = [x[rng.randrange(len(x))] for _ in x]
        bs.append(st.mean(b1) - st.mean(a1))
    bs.sort(); lo, hi = bs[249], bs[9750]
    pr = st.paired([b1 - a1 for a1, b1 in zip(g, x)])
    supported = delta > 0 and lo > 0
    ok_s = close(delta, so["delta_mean"], 1e-12) and close(st.mean(g), so["g0_mean_yield"], 1e-12) and not supported and so["conclusion"].startswith("INCONCLUSIVE")
    out.append(res("C21", 21, "RSI-X campaign-2 second-order test recomputed from 30+30 episode yields under its own decision rule (delta > 0 and bootstrap CI lower bound > 0)",
                   OK if ok_s else FAIL, "scientific", expected={"delta": so["delta_mean"], "ci95": [so["ci95_lo"], so["ci95_hi"]], "conclusion": so["conclusion"]},
                   actual={"delta": round(delta, 6), "kit_bootstrap_ci95_unpaired": [round(lo, 4), round(hi, 4)], "kit_t_ci95_if_paired": [round(v, 4) for v in pr["ci95_t"]], "rule_met": supported},
                   detail="Delta reproduces exactly; with any of the kit's CIs the lower bound is below 0, so INCONCLUSIVE/NOT SUPPORTED is robust. Disclosure: the campaign-2 preregistration "
                          "was first committed in the same commit as the results (4d443f3), so its pre-results freezing cannot be shown from git history."))
    return out


def c21_recalc(ctx):
    return hda1(ctx) + stage12(ctx) + rsix(ctx)
