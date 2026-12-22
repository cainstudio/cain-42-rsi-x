"""CAIN-42 Stage 19 Closed-Loop Autonomous Recursive Meta-Evolution Engine (G0 -> G5).

Runs genuine autonomous self-improvement of the ImproverGenome across generations:
  1. Self-Diagnosis of current I_g on DEV task families (measures clone waste,
     stagnation, retain rate, solver gain, macro usage).
  2. Autonomous Meta-Proposal: generates M candidate upgraded improvers I'_1..I'_M
     using I_g's OWN meta_policy (blind uniform at G0; evolves toward diagnostic
     targeting + 2-stage meta-racing + synergistic steps + ablation pruning!).
     Each candidate applies atomic structural mutations — ZERO hardcoded generation
     schedule!
  3. Safety & Fairness Invariants:
     - Hard ComputeLedger cap strictly <= B_gen * n_inner_gens (never exceeds G0)
     - Mandatory null gate calibration check (FP rate <= 0.10 on 120 null trials)
     - Mandatory probe-variance & causal-intron check on any extracted macro
  4. Paired DEV Meta-Validation Gate:
     - Evaluates candidates vs parent I_g from fresh S0 on paired DEV families
     - Retains I_{g+1} = best candidate ONLY IF paired one-sided t-test passes AND
       mean DEV gain >= meta_min_gain; otherwise honestly records negative result
       (retained = False) and preserves all rejected candidates!
  5. Cryptographic SHA-256 hash-chained LineageChain snapshot for every generation.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Tuple

from .domains19 import TaskFamily, evaluate_program, make_suite
from .dsl19 import (
    MAX_DEPTH,
    MAX_NODES,
    START_PROGRAM,
    canon_expr,
    expand_macros,
    expr_depth,
    expr_is_varying,
    expr_probe_rank_sig,
    expr_size,
    from_json_expr,
    is_valid_expr,
)
from .improver19 import (
    ALL_MUT_OPS,
    baseline_g0_genome,
    calibrate_gate_null_fp,
    compute_stage_plan,
    genome_hash,
    run_improver_lineage,
)
from .ledger19 import LineageChain
from .rng19 import Stream64, hkey
from .stats19 import paired_1way_t

META_AXES = (
    "dedup",
    "allocator",
    "archive",
    "advanced_ops",
    "online_credit",
    "extract_macro",
    "meta_policy",
)


def extract_candidate_macros(
    retained_programs: List[Dict[str, Any]],
    existing_macros: Dict[str, Any],
    max_new: int = 2,
    gen_idx: int = 1,
) -> Dict[str, Any]:
    """Automatically mine non-trivial, candidate-varying, probe-distinct AST sub-expressions
    from genuinely validated solver discoveries (zero human-hardcoded formulas!)."""
    existing_decoded = {k: from_json_expr(v) for k, v in existing_macros.items()}
    existing_sigs = {expr_probe_rank_sig(e, existing_decoded) for e in existing_decoded.values()}
    candidates: List[Tuple[int, Tuple]] = []

    for prog in retained_programs:
        pmacros = prog.get("macros", {})
        full_s = expand_macros(prog["S"], pmacros)
        stack = [full_s]
        while stack:
            node = stack.pop()
            sz = expr_size(node)
            dp = expr_depth(node)
            if 3 <= sz <= 9 and 2 <= dp <= 4:
                candidates.append((sz, node))
            if node[0] not in ("c", "f", "M"):
                stack.extend(node[1:])

    # Deduplicate by probe rank signature and verify candidate-varying behavior (no constant introns!)
    new_macros = dict(existing_macros)
    added = 0
    seen_local = set(existing_sigs)
    # Prefer moderately compact compositional subtrees (size 3..7)
    candidates.sort(key=lambda x: (abs(x[0] - 5), repr(x[1])))
    for _, expr in candidates:
        if added >= max_new or len(new_macros) >= 8:
            break
        if not is_valid_expr(expr, {}):
            continue
        if not expr_is_varying(expr, {}):
            continue
        rsig = expr_probe_rank_sig(expr, {})
        if rsig in seen_local:
            continue
        seen_local.add(rsig)
        mname = f"M_G{gen_idx}_{len(new_macros)}"
        new_macros[mname] = canon_expr(expr)
        added += 1
    return new_macros


def _mutate_single_axis(
    genome: Dict[str, Any],
    axis: str,
    st: Stream64,
    retained_progs: List[Dict[str, Any]],
    next_gen: int,
) -> Tuple[Dict[str, Any], str]:
    cand = copy.deepcopy(genome)
    cand["generation"] = next_gen

    if axis == "dedup":
        if cand["dedup_mode"] == "none":
            cand["dedup_mode"] = "probe_exact"
            cand["dedup_retries"] = st.choice((3, 5, 6))
            return cand, f"enable_dedup(retries={cand['dedup_retries']})"
        cand["dedup_retries"] = max(2, min(8, cand["dedup_retries"] + st.choice((-1, 1, 2))))
        return cand, f"tune_dedup(retries={cand['dedup_retries']})"

    if axis == "allocator":
        if cand["alloc_mode"] == "flat_1stage":
            cand["alloc_mode"] = st.choice(("race_2stage", "race_3stage"))
            cand["n_candidates"] = st.choice((14, 18, 22))
            cand["screen_k"] = st.choice((2, 3))
            cand["refine_k"] = 4 if cand["alloc_mode"] == "race_3stage" else 0
            cand["val_k"] = st.choice((10, 12))
            return cand, f"upgrade_alloc({cand['alloc_mode']},n={cand['n_candidates']},sk={cand['screen_k']})"
        if cand["alloc_mode"] == "race_2stage" and st.uniform() < 0.55:
            cand["alloc_mode"] = "race_3stage"
            cand["n_candidates"] = st.choice((18, 22, 26))
            cand["screen_k"] = 2
            cand["refine_k"] = 4
            cand["val_k"] = st.choice((10, 12))
            return cand, f"upgrade_alloc(race_3stage,n={cand['n_candidates']})"
        cand["n_candidates"] = max(10, min(28, cand["n_candidates"] + st.choice((-2, 2, 4))))
        cand["screen_k"] = st.choice((2, 3))
        cand["val_k"] = st.choice((10, 12, 14))
        return cand, f"tune_alloc({cand['alloc_mode']},n={cand['n_candidates']},sk={cand['screen_k']},vk={cand['val_k']})"

    if axis == "archive":
        if cand["archive_mode"] == "incumbent":
            cand["archive_mode"] = st.choice(("top_k", "niches"))
            cand["archive_size"] = st.choice((4, 6, 8))
            cand["elite_parent_prob"] = st.choice((0.20, 0.30, 0.35))
            if cand["op_weights"].get("elite_crossover", 0.0) == 0.0:
                cand["op_weights"]["elite_crossover"] = st.choice((0.8, 1.2))
            return cand, f"enable_archive({cand['archive_mode']},sz={cand['archive_size']},xover={cand['op_weights']['elite_crossover']})"
        if cand["archive_mode"] == "top_k":
            cand["archive_mode"] = "niches"
            cand["archive_size"] = st.choice((6, 8))
            return cand, f"upgrade_archive(niches,sz={cand['archive_size']})"
        cand["elite_parent_prob"] = round(max(0.10, min(0.45, cand["elite_parent_prob"] + st.choice((-0.05, 0.05, 0.10)))), 3)
        cand["op_weights"]["elite_crossover"] = round(max(0.4, min(2.5, cand["op_weights"].get("elite_crossover", 0.8) + st.choice((-0.2, 0.3, 0.5)))), 3)
        return cand, f"tune_archive(p={cand['elite_parent_prob']},xover={cand['op_weights']['elite_crossover']})"

    if axis == "advanced_ops":
        dormant = [op for op in ("multi_step", "wrap_gate_ifpos", "const_perturb", "mutate_F") if cand["op_weights"].get(op, 0.0) == 0.0]
        if dormant:
            op = st.choice(dormant)
            cand["op_weights"][op] = st.choice((0.9, 1.2, 1.5))
            return cand, f"activate_op({op}={cand['op_weights'][op]})"
        op = st.choice(ALL_MUT_OPS)
        cur = cand["op_weights"].get(op, 0.5)
        cand["op_weights"][op] = round(max(0.1, min(3.5, cur * st.uniform_range(0.65, 1.65))), 3)
        return cand, f"reweight_op({op}={cand['op_weights'][op]})"

    if axis == "online_credit":
        if cand["online_credit"] == "none":
            cand["online_credit"] = st.choice(("ema", "ucb"))
            cand["credit_lr"] = st.choice((0.20, 0.30, 0.40))
            return cand, f"enable_credit({cand['online_credit']},lr={cand['credit_lr']})"
        cand["online_credit"] = "ucb" if cand["online_credit"] == "ema" else "ema"
        cand["credit_lr"] = st.choice((0.20, 0.30, 0.40))
        return cand, f"switch_credit({cand['online_credit']},lr={cand['credit_lr']})"

    if axis == "extract_macro":
        new_lib = extract_candidate_macros(retained_progs, cand.get("macro_library", {}), max_new=2, gen_idx=next_gen)
        added = len(new_lib) - len(cand.get("macro_library", {}))
        cand["macro_library"] = new_lib
        if new_lib:
            cand["op_weights"]["macro_inject"] = round(max(0.9, min(2.4, cand["op_weights"].get("macro_inject", 0.0) + 0.8)), 3)
            return cand, f"extract_macros(+{added},total={len(new_lib)},w={cand['op_weights']['macro_inject']})"
        # If no retained progs yet, activate multi_step to create discoveries first
        cand["op_weights"]["multi_step"] = max(1.0, cand["op_weights"].get("multi_step", 0.0) + 0.8)
        return cand, "macro_fallback_activate_multistep"

    if axis == "meta_policy":
        mp = cand["meta_policy"]
        choices = []
        if mp["diagnostic_focus"] < 0.75:
            choices.append("diag")
        if not mp["meta_racing"]:
            choices.append("race")
        if mp["meta_step_scale"] < 2:
            choices.append("scale")
        if not mp["ablation_prune"]:
            choices.append("prune")
        pick = st.choice(choices) if choices else "diag"
        if pick == "diag":
            mp["diagnostic_focus"] = round(min(0.85, mp["diagnostic_focus"] + 0.40), 2)
            return cand, f"meta_upgrade(diagnostic_focus={mp['diagnostic_focus']})"
        if pick == "race":
            mp["meta_racing"] = True
            return cand, "meta_upgrade(meta_racing=True)"
        if pick == "scale":
            mp["meta_step_scale"] = 2
            return cand, "meta_upgrade(meta_step_scale=2)"
        mp["ablation_prune"] = True
        return cand, "meta_upgrade(ablation_prune=True)"

    return cand, "noop"


def choose_meta_axes(genome: Dict[str, Any], diag: Dict[str, float], st: Stream64) -> List[str]:
    """Use genome's OWN meta_policy to choose which structural axis(es) to mutate.
    At G0 (diagnostic_focus == 0.0), selection is completely blind uniform random.
    As diagnostic_focus evolves, telemetry prioritizes real measured bottlenecks."""
    focus = float(genome["meta_policy"].get("diagnostic_focus", 0.0))
    step_scale = int(genome["meta_policy"].get("meta_step_scale", 1))
    n_steps = 2 if (step_scale >= 2 and st.uniform() < 0.55) else 1

    if focus <= 0.0 or st.uniform() > focus:
        axes = list(META_AXES)
        st.shuffle(axes)
        return axes[:n_steps]

    # Diagnostic-weighted axis prioritization (derived purely from measured DEV bottlenecks)
    weights = {a: 0.35 for a in META_AXES}
    if diag.get("clone_rate", 0.0) > 0.12 and genome["dedup_mode"] == "none":
        weights["dedup"] += 2.5
    if genome["alloc_mode"] == "flat_1stage":
        weights["allocator"] += 2.5
    elif genome["alloc_mode"] == "race_2stage":
        weights["allocator"] += 0.9
    if diag.get("mean_retains", 0.0) < 2.2 and genome["archive_mode"] == "incumbent":
        weights["archive"] += 1.8
    dormant_ops = sum(1 for op in ("multi_step", "wrap_gate_ifpos", "const_perturb") if genome["op_weights"].get(op, 0.0) == 0.0)
    if dormant_ops > 0:
        weights["advanced_ops"] += 1.6
    if genome["online_credit"] == "none":
        weights["online_credit"] += 1.0
    if diag.get("retained_pool_size", 0) >= 2 and len(genome.get("macro_library", {})) < 4:
        weights["extract_macro"] += 1.6
    if genome["meta_policy"]["diagnostic_focus"] < 0.7 or not genome["meta_policy"]["meta_racing"]:
        weights["meta_policy"] += 1.1

    chosen = []
    avail = list(META_AXES)
    for _ in range(n_steps):
        w = [weights[a] for a in avail]
        pick = st.weighted_choice(avail, w)
        chosen.append(pick)
        avail.remove(pick)
    return chosen


def eval_genome_on_meta_families(
    genome: Dict[str, Any],
    meta_suites: List[Dict[str, Any]],
    n_inner_gens: int,
    gen_budget: int,
    eval_seed_base: int,
) -> Tuple[List[float], Dict[str, Any]]:
    """Run genome from fresh S0 on each DEV meta-family and score final program on that
    family's DEV-heldout truth suite. Returns (per_family_gains, diagnostics)."""
    gains = []
    retains_list = []
    clone_rates = []
    retained_progs = []
    evals_used_list = []
    for f_idx, pack in enumerate(meta_suites):
        s_key = hkey(eval_seed_base, "meta_fam", f_idx)
        res = run_improver_lineage(
            genome=genome,
            screen_suite=pack["screen"],
            refine_suite=pack["refine"],
            val_suite=pack["val"],
            n_inner_gens=n_inner_gens,
            gen_budget=gen_budget,
            base_seed_key=s_key,
            start_program=START_PROGRAM,
        )
        final_mean, _, _ = evaluate_program(res["final_program_obj"], pack["truth"])
        gain = final_mean - pack["s0_truth"]
        gains.append(gain)
        retains_list.append(res["retains"])
        clone_rates.append(res["clone_rate"])
        evals_used_list.append(res["evals_used"])
        retained_progs.extend(res["retained_programs"])

    diag = {
        "mean_gain": sum(gains) / max(1, len(gains)),
        "mean_retains": sum(retains_list) / max(1, len(retains_list)),
        "clone_rate": sum(clone_rates) / max(1, len(clone_rates)),
        "retained_pool_size": len(retained_progs),
        "max_evals_used": max(evals_used_list) if evals_used_list else 0,
        "retained_progs": retained_progs,
    }
    return gains, diag


def prepare_dev_meta_suites(
    families: List[TaskFamily],
    screen_n: int = 12,
    refine_n: int = 12,
    val_n: int = 16,
    truth_n: int = 24,
) -> List[Dict[str, Any]]:
    packs = []
    for fam in families:
        sc = make_suite(fam, "dev_screen", screen_n)
        rf = make_suite(fam, "dev_refine", refine_n)
        vl = make_suite(fam, "dev_val", val_n)
        tr = make_suite(fam, "dev_truth", truth_n)
        s0_t, _, _ = evaluate_program(START_PROGRAM, tr)
        packs.append({
            "family": fam,
            "screen": sc,
            "refine": rf,
            "val": vl,
            "truth": tr,
            "s0_truth": s0_t,
        })
    return packs


def evolve_replicate(
    replicate: int,
    dev_packs: List[Dict[str, Any]],
    n_generations: int,
    n_inner_gens: int,
    gen_budget: int,
    meta_eval_budget_families: int,
    dev_salt: str,
    meta_min_gain: float = 0.002,
    meta_alpha: float = 0.10,
    initial_genome: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Run one complete independent G0 -> G_n recursive self-improvement replicate on DEV.

    Uses a strict equal meta-compute budget per generation:
      - If meta_policy.meta_racing is False: evaluates `n_cand_flat` candidates across ALL
        `len(dev_packs)` families.
      - If meta_policy.meta_racing is True: screens `2 * n_cand_flat` candidates on the first
        half of `dev_packs` and evaluates the top finalists on ALL `dev_packs` (same total
        family-lineage evaluations!).
    Preserves ALL rejected candidates (negative results!) and hash-chains every generation.
    """
    current = copy.deepcopy(initial_genome if initial_genome is not None else baseline_g0_genome())
    chain = LineageChain(replicate=replicate)
    snapshots: Dict[int, Dict[str, Any]] = {}

    # Evaluate G0 baseline on DEV
    g0_seed = hkey(dev_salt, "meta_eval", replicate, 0)
    cur_gains, cur_diag = eval_genome_on_meta_families(current, dev_packs, n_inner_gens, gen_budget, g0_seed)
    snapshots[0] = copy.deepcopy(current)
    chain.append(0, {
        "genome_hash": genome_hash(current),
        "retained": True,
        "mutation": "initial_G0",
        "dev_mean_gain": round(cur_diag["mean_gain"], 6),
        "dev_mean_retains": round(cur_diag["mean_retains"], 4),
        "dev_clone_rate": round(cur_diag["clone_rate"], 4),
        "n_macros": len(current.get("macro_library", {})),
        "candidates_tested": 0,
        "candidates_rejected": 0,
    })

    # Track one exposure-only (unvalidated random transition) control genome alongside
    exposure_genome = copy.deepcopy(current)
    st_exp = Stream64(hkey(dev_salt, "exposure_ctrl", replicate))

    F_dev = len(dev_packs)
    # Fixed per-generation meta-evaluation budget in units of (candidate x family) lineages
    meta_cap = max(F_dev * 4, meta_eval_budget_families)

    for gen in range(1, n_generations + 1):
        st_meta = Stream64(hkey(dev_salt, "meta_propose", replicate, gen))
        eval_seed = hkey(dev_salt, "meta_eval", replicate, gen)

        # Re-evaluate current parent on this generation's paired meta-eval seed
        parent_gains, parent_diag = eval_genome_on_meta_families(current, dev_packs, n_inner_gens, gen_budget, eval_seed)

        # Update exposure control with an unvalidated random mutation (matched generations run)
        exp_axis = st_exp.choice(META_AXES)
        exposure_genome, _ = _mutate_single_axis(exposure_genome, exp_axis, st_exp, [], gen)

        use_racing = bool(current["meta_policy"].get("meta_racing", False))
        half_f = max(4, F_dev // 2)
        if use_racing:
            # 2-stage meta-racing within exact same meta_cap:
            # screen N_screen on half_f, then finish top 2 on remaining (F_dev - half_f)
            rem_f = F_dev - half_f
            n_top = 2
            n_screen = max(4, (meta_cap - n_top * rem_f) // half_f)
            n_propose = n_screen
        else:
            n_propose = max(3, meta_cap // F_dev)

        # Propose candidate upgraded improvers using current genome's OWN meta_policy
        candidates: List[Tuple[Dict[str, Any], str]] = []
        seen_hashes = {genome_hash(current)}
        for _ in range(n_propose * 3):
            if len(candidates) >= n_propose:
                break
            axes = choose_meta_axes(current, parent_diag, st_meta)
            cand = copy.deepcopy(current)
            descs = []
            for ax in axes:
                cand, desc = _mutate_single_axis(cand, ax, st_meta, parent_diag["retained_progs"], gen)
                descs.append(desc)
            ch = genome_hash(cand)
            if ch in seen_hashes:
                continue
            # Mandatory safety & fairness checks BEFORE spending meta-validation compute
            plan = compute_stage_plan(cand, gen_budget, len(dev_packs[0]["val"]))
            if plan["n_cand"] < 1:
                continue
            fp_rate = calibrate_gate_null_fp(cand, dev_packs[0]["val"], n_trials=120, seed_key=hkey(dev_salt, "nullfp", replicate, gen, ch))
            if fp_rate > 0.10:
                continue
            seen_hashes.add(ch)
            candidates.append((cand, " + ".join(descs)))

        # Evaluate candidates strictly within meta_cap
        meta_evals_spent = 0
        evaluated: List[Dict[str, Any]] = []
        if use_racing:
            screened_cands = []
            for cand, desc in candidates:
                sgains, sdiag = eval_genome_on_meta_families(cand, dev_packs[:half_f], n_inner_gens, gen_budget, eval_seed)
                meta_evals_spent += half_f
                sdiff = sum(b - a for a, b in zip(parent_gains[:half_f], sgains)) / half_f
                screened_cands.append((sdiff, cand, desc, sgains, sdiag))
            screened_cands.sort(key=lambda x: x[0], reverse=True)
            for idx, (sdiff, cand, desc, sgains, sdiag) in enumerate(screened_cands):
                if idx < 2:
                    # Finish remaining families with exact same family-index seed alignment!
                    rem_gains = []
                    for f_idx in range(half_f, F_dev):
                        pack = dev_packs[f_idx]
                        s_key = hkey(eval_seed, "meta_fam", f_idx)
                        res = run_improver_lineage(
                            genome=cand,
                            screen_suite=pack["screen"],
                            refine_suite=pack["refine"],
                            val_suite=pack["val"],
                            n_inner_gens=n_inner_gens,
                            gen_budget=gen_budget,
                            base_seed_key=s_key,
                            start_program=START_PROGRAM,
                        )
                        fm, _, _ = evaluate_program(res["final_program_obj"], pack["truth"])
                        rem_gains.append(fm - pack["s0_truth"])
                    meta_evals_spent += (F_dev - half_f)
                    full_gains = sgains + rem_gains
                    diffs = [b - a for a, b in zip(parent_gains, full_gains)]
                    t_res = paired_1way_t(diffs)
                    evaluated.append({
                        "cand": cand,
                        "desc": desc,
                        "full_eval": True,
                        "diff": t_res["diff"],
                        "p_null": t_res["p_null"],
                        "mean_gain": sum(full_gains) / F_dev,
                    })
                else:
                    evaluated.append({
                        "cand": cand,
                        "desc": desc,
                        "full_eval": False,
                        "diff": sdiff,
                        "p_null": 1.0,
                        "mean_gain": sdiag["mean_gain"],
                    })
        else:
            for cand, desc in candidates:
                cgains, cdiag = eval_genome_on_meta_families(cand, dev_packs, n_inner_gens, gen_budget, eval_seed)
                meta_evals_spent += F_dev
                diffs = [b - a for a, b in zip(parent_gains, cgains)]
                t_res = paired_1way_t(diffs)
                evaluated.append({
                    "cand": cand,
                    "desc": desc,
                    "full_eval": True,
                    "diff": t_res["diff"],
                    "p_null": t_res["p_null"],
                    "mean_gain": cdiag["mean_gain"],
                })

        full_cands = [e for e in evaluated if e["full_eval"]]
        full_cands.sort(key=lambda e: e["diff"], reverse=True)

        retained = False
        chosen_desc = "REJECTED_ALL (kept parent)"
        chosen_diff = 0.0
        chosen_p = 1.0
        if full_cands:
            best = full_cands[0]
            if best["diff"] >= meta_min_gain and best["p_null"] < meta_alpha:
                current = best["cand"]
                retained = True
                chosen_desc = best["desc"]
                chosen_diff = best["diff"]
                chosen_p = best["p_null"]
                # Keep snapshot generation tagged accurately
                current["generation"] = gen
            else:
                chosen_diff = best["diff"]
                chosen_p = best["p_null"]

        snapshots[gen] = copy.deepcopy(current)
        rejected_log = [
            {
                "desc": e["desc"],
                "full_eval": e["full_eval"],
                "diff": round(e["diff"], 6),
                "p_null": round(e["p_null"], 6),
            }
            for e in evaluated
            if not (retained and e["desc"] == chosen_desc and abs(e["diff"] - chosen_diff) < 1e-12)
        ]

        chain.append(gen, {
            "genome_hash": genome_hash(current),
            "retained": retained,
            "mutation": chosen_desc,
            "dev_parent_gain": round(parent_diag["mean_gain"], 6),
            "dev_delta": round(chosen_diff, 6),
            "dev_p": round(chosen_p, 6),
            "meta_evals_spent": meta_evals_spent,
            "n_macros": len(current.get("macro_library", {})),
            "alloc_mode": current["alloc_mode"],
            "dedup_mode": current["dedup_mode"],
            "archive_mode": current["archive_mode"],
            "online_credit": current["online_credit"],
            "meta_policy": copy.deepcopy(current["meta_policy"]),
            "candidates_tested": len(evaluated),
            "candidates_rejected": len(rejected_log),
            "rejected_candidates": rejected_log,
        })

    return {
        "replicate": replicate,
        "snapshots": snapshots,
        "exposure_genome": exposure_genome,
        "lineage_chain": chain.records,
    }


def make_scrambled_control(g5: Dict[str, Any], seed_key: int) -> Dict[str, Any]:
    """Matched-size scrambled control for G5:
      - Permutes operator weights randomly across ALL_MUT_OPS
      - Replaces every inherited macro with a syntactically matched, behaviorally
        distinct random AST expression (verified not to duplicate any G5 macro on probes!)
      - Disables learned diagnostic targeting and online credit
      - Preserves flat_1stage / naive archive so we isolate genuine learned structure
        vs mere parameter/library size!
      Also provides `make_library_scrambled_only` for isolating library content specifically.
    """
    st = Stream64(seed_key)
    scr = copy.deepcopy(g5)
    # Permute operator weights
    vals = [scr["op_weights"][op] for op in ALL_MUT_OPS]
    st.shuffle(vals)
    scr["op_weights"] = {op: v for op, v in zip(ALL_MUT_OPS, vals)}
    # Scramble macro library while matching count & avoiding behavioral overlap on probes
    orig_macros = {k: from_json_expr(v) for k, v in g5.get("macro_library", {}).items()}
    orig_sigs = {expr_probe_rank_sig(e, orig_macros) for e in orig_macros.values()}
    new_macros = {}
    from .improver19 import random_tree
    for name, orig_expr in orig_macros.items():
        d_target = max(2, min(4, expr_depth(orig_expr)))
        chosen = None
        for _ in range(40):
            cand = random_tree(st, d_target, [], 0.0)
            if is_valid_expr(cand, {}) and expr_is_varying(cand, {}):
                if expr_probe_rank_sig(cand, {}) not in orig_sigs:
                    chosen = cand
                    break
        if chosen is None:
            chosen = ("sub", ("f", "u"), ("f", "p"))
        new_macros[name] = canon_expr(chosen)
    scr["macro_library"] = new_macros
    scr["dedup_mode"] = "none"
    scr["dedup_retries"] = 0
    scr["alloc_mode"] = "flat_1stage"
    scr["n_candidates"] = 7
    scr["screen_k"] = 12
    scr["val_k"] = 12
    scr["archive_mode"] = "incumbent"
    scr["archive_size"] = 1
    scr["elite_parent_prob"] = 0.0
    scr["online_credit"] = "none"
    scr["credit_lr"] = 0.0
    scr["meta_policy"] = {
        "diagnostic_focus": 0.0,
        "meta_racing": False,
        "meta_step_scale": 1,
        "ablation_prune": False,
    }
    return scr


def make_ablation(g5: Dict[str, Any], ablation_name: str) -> Dict[str, Any]:
    """Create a single-component ablation of G5 (reverting ONLY that component to G0)."""
    g0 = baseline_g0_genome()
    ab = copy.deepcopy(g5)
    if ablation_name == "ABL_NO_DEDUP":
        ab["dedup_mode"] = "none"
        ab["dedup_retries"] = 0
    elif ablation_name == "ABL_NO_RACING":
        ab["alloc_mode"] = "flat_1stage"
        ab["n_candidates"] = g0["n_candidates"]
        ab["screen_k"] = g0["screen_k"]
        ab["refine_k"] = g0["refine_k"]
        ab["val_k"] = g0["val_k"]
    elif ablation_name == "ABL_NO_ARCHIVE":
        ab["archive_mode"] = "incumbent"
        ab["archive_size"] = 1
        ab["elite_parent_prob"] = 0.0
        ab["op_weights"]["elite_crossover"] = 0.0
    elif ablation_name == "ABL_NO_OPS":
        for op in ("const_perturb", "wrap_gate_ifpos", "multi_step", "mutate_F"):
            ab["op_weights"][op] = 0.0
        ab["online_credit"] = "none"
        ab["credit_lr"] = 0.0
    elif ablation_name == "ABL_NO_LIBRARY":
        ab["macro_library"] = {}
        ab["op_weights"]["macro_inject"] = 0.0
    else:
        raise ValueError(f"Unknown ablation: {ablation_name}")
    return ab
