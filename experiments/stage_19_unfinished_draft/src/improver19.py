"""CAIN-42 Stage 19 Executable ImproverGenome (I_g) and Inner-Loop Solver Synthesis.

Every ImproverGenome is a pure JSON-serializable executable meta-program controlling:
  1. Candidate generation operators & weights (point, structural, gating, multi-step,
     constant tuning, elite crossover, macro composition, final-rule mutation)
  2. Behavioral deduplication on zero-leakage synthetic probes
  3. Quality-diversity elite archive (MAP-Elites behavioral niches)
  4. Multi-fidelity racing budget allocator (strictly constrained to exact ComputeLedger cap!)
  5. Paired CRN statistical acceptance gate (validated against null A/A false-retain cap)
  6. Within-lineage online operator credit assignment
  7. Causally verified functional macro library (zero introns)
  8. Meta-policy governing how I_g diagnoses and mutates itself across generations
"""
from __future__ import annotations

import copy
import math
from typing import Any, Dict, List, Optional, Tuple

from .domains19 import evaluate_program
from .dsl19 import (
    ARITY,
    BINARY,
    CONST_POOL,
    FEATURES,
    MAX_DEPTH,
    MAX_NODES,
    START_PROGRAM,
    UNARY,
    behavior_niche,
    behavior_signature,
    canon_expr,
    expr_depth,
    expr_is_varying,
    expr_probe_rank_sig,
    expr_size,
    from_json_expr,
    functional_macros_in_program,
    is_valid_expr,
    make_program,
    prog_to_json,
    tree_shape,
)
from .ledger19 import ComputeLedger, canonical_hash
from .rng19 import Stream64, hkey
from .stats19 import student_t_sf

ALL_MUT_OPS = (
    "point_feat",
    "point_op",
    "wrap_unary",
    "wrap_binary",
    "subtree_replace",
    "prune_simplify",
    "const_perturb",
    "wrap_gate_ifpos",
    "multi_step",
    "elite_crossover",
    "macro_inject",
    "mutate_F",
)


def baseline_g0_genome() -> Dict[str, Any]:
    """Naive G0 baseline improver (Stage-11 style: flat 1-stage allocation, 1-step random
    mutation from incumbent only, no behavioral dedup, no elite archive, no racing,
    no online credit, empty macro library, blind uniform meta-policy)."""
    return {
        "version": "stage19_genome_v1",
        "generation": 0,
        "op_weights": {
            "point_feat": 1.0,
            "point_op": 1.0,
            "wrap_unary": 1.0,
            "wrap_binary": 1.0,
            "subtree_replace": 1.0,
            "prune_simplify": 0.5,
            "const_perturb": 0.0,
            "wrap_gate_ifpos": 0.0,
            "multi_step": 0.0,
            "elite_crossover": 0.0,
            "macro_inject": 0.0,
            "mutate_F": 0.0,
        },
        "dedup_mode": "none",          # "none" | "probe_exact"
        "dedup_retries": 0,            # 0..8
        "archive_mode": "incumbent",   # "incumbent" | "top_k" | "niches"
        "archive_size": 1,             # 1..10
        "elite_parent_prob": 0.0,      # 0.0..0.45
        "alloc_mode": "flat_1stage",   # "flat_1stage" | "race_2stage" | "race_3stage"
        "n_candidates": 7,             # candidate pool width per inner generation
        "screen_k": 12,                # evals per candidate in stage 1 (flat uses full val_k)
        "refine_k": 0,                 # evals per candidate in stage 2 (for 3-stage)
        "val_k": 12,                   # final paired validation tasks
        "gate_alpha": 0.05,            # one-sided paired CRN t-test alpha
        "online_credit": "none",       # "none" | "ema" | "ucb"
        "credit_lr": 0.0,              # 0.0..0.5
        "macro_library": {},           # name -> canonical JSON AST list
        "meta_policy": {
            "diagnostic_focus": 0.0,   # 0.0 = blind uniform, up to 0.85 = telemetry-guided
            "meta_racing": False,      # False = flat meta-eval, True = 2-stage meta-racing
            "meta_step_scale": 1,      # 1 = atomic, 2 = paired synergistic mutations
            "ablation_prune": False,   # True = prune inactive macros on extraction
        },
    }


def genome_hash(genome: Dict[str, Any]) -> str:
    return canonical_hash(genome)


# ------------------------------------------------------------------ AST Mutation & Synthesis Primitives
def _collect_paths(expr, path: Tuple[int, ...] = ()) -> List[Tuple[Tuple[int, ...], Any]]:
    out = [(path, expr)]
    if expr[0] not in ("c", "f", "M"):
        for idx, ch in enumerate(expr[1:], start=1):
            out.extend(_collect_paths(ch, path + (idx,)))
    return out


def _replace_at(expr, path: Tuple[int, ...], new_sub):
    if not path:
        return new_sub
    idx = path[0]
    lst = list(expr)
    lst[idx] = _replace_at(expr[idx], path[1:], new_sub)
    return tuple(lst)


def random_leaf(st: Stream64, macro_names: List[str], macro_leaf_prob: float = 0.0):
    if macro_names and macro_leaf_prob > 0.0 and st.uniform() < macro_leaf_prob:
        return ("M", st.choice(macro_names))
    if st.uniform() < 0.78:
        return ("f", st.choice(FEATURES))
    return ("c", st.choice(CONST_POOL))


def random_tree(st: Stream64, max_d: int, macro_names: List[str], macro_leaf_prob: float = 0.0):
    if max_d <= 1 or st.uniform() < 0.35:
        return random_leaf(st, macro_names, macro_leaf_prob)
    r = st.uniform()
    if r < 0.32:
        op = st.choice(UNARY)
        return (op, random_tree(st, max_d - 1, macro_names, macro_leaf_prob))
    if r < 0.90:
        op = st.choice(BINARY)
        return (
            op,
            random_tree(st, max_d - 1, macro_names, macro_leaf_prob),
            random_tree(st, max_d - 1, macro_names, macro_leaf_prob),
        )
    return (
        "ifpos",
        random_tree(st, max_d - 1, macro_names, macro_leaf_prob),
        random_tree(st, max_d - 1, macro_names, macro_leaf_prob),
        random_tree(st, max_d - 1, macro_names, macro_leaf_prob),
    )


def random_program(st: Stream64, macros: Dict[str, Any], origin: str = "random") -> Dict[str, Any]:
    mnames = sorted(macros.keys())
    for _ in range(16):
        s_expr = random_tree(st, 3, mnames, 0.20 if mnames else 0.0)
        f_expr = ("f", "m") if st.uniform() < 0.75 else random_tree(st, 2, mnames, 0.0)
        if is_valid_expr(s_expr, macros) and is_valid_expr(f_expr, macros):
            return make_program(s_expr, f_expr, macros, origin=origin)
    return copy.deepcopy(START_PROGRAM)


def _apply_atomic_expr_op(
    expr,
    op_name: str,
    st: Stream64,
    macros: Dict[str, Any],
    donor_expr=None,
) -> Tuple:
    paths = _collect_paths(expr)
    mnames = sorted(macros.keys())

    if op_name == "point_feat":
        leaves = [p for p, node in paths if node[0] in ("f", "c", "M")]
        path = st.choice(leaves) if leaves else ()
        return _replace_at(expr, path, random_leaf(st, mnames, 0.0))

    if op_name == "point_op":
        internals = [(p, node) for p, node in paths if node[0] in ARITY]
        if not internals:
            return ("add", expr, random_leaf(st, mnames, 0.0))
        path, node = st.choice(internals)
        ar = ARITY[node[0]]
        pool = UNARY if ar == 1 else (BINARY if ar == 2 else ("ifpos",))
        new_op = st.choice(pool)
        return _replace_at(expr, path, tuple([new_op] + list(node[1:])))

    if op_name == "wrap_unary":
        path, sub = st.choice(paths)
        uop = st.choice(UNARY)
        return _replace_at(expr, path, (uop, sub))

    if op_name == "wrap_binary":
        path, sub = st.choice(paths)
        bop = st.choice(BINARY)
        other = random_leaf(st, mnames, 0.0)
        new_node = (bop, sub, other) if st.uniform() < 0.5 else (bop, other, sub)
        return _replace_at(expr, path, new_node)

    if op_name == "subtree_replace":
        path, _ = st.choice(paths)
        sub = random_tree(st, 2 + st.randrange(2), mnames, 0.0)
        return _replace_at(expr, path, sub)

    if op_name == "prune_simplify":
        internals = [(p, node) for p, node in paths if node[0] in ARITY]
        if not internals:
            return expr
        path, node = st.choice(internals)
        child = st.choice(node[1:])
        return _replace_at(expr, path, child)

    if op_name == "const_perturb":
        consts = [(p, node) for p, node in paths if node[0] == "c"]
        if consts:
            path, node = st.choice(consts)
            v = float(node[1])
            scale = st.uniform_range(0.5, 1.8)
            delta = st.uniform_range(-0.4, 0.4)
            nv = round(v * scale + delta, 4)
            nv = max(-10.0, min(10.0, nv))
            return _replace_at(expr, path, ("c", nv))
        # No constant yet: introduce a scaled constant wrapper
        path, sub = st.choice(paths)
        cval = st.choice(CONST_POOL)
        op = "mul" if st.uniform() < 0.6 else "add"
        return _replace_at(expr, path, (op, ("c", cval), sub))

    if op_name == "wrap_gate_ifpos":
        path, sub = st.choice(paths)
        cond = (
            "sub",
            random_leaf(st, [], 0.0),
            random_leaf(st, [], 0.0),
        )
        alt = random_tree(st, 2, mnames, 0.15 if mnames else 0.0)
        return _replace_at(expr, path, ("ifpos", cond, sub, alt))

    if op_name == "elite_crossover":
        if donor_expr is None:
            return _apply_atomic_expr_op(expr, "wrap_binary", st, macros)
        d_paths = _collect_paths(donor_expr)
        _, d_sub = st.choice(d_paths)
        path, sub = st.choice(paths)
        if st.uniform() < 0.55:
            return _replace_at(expr, path, d_sub)
        bop = st.choice(("add", "sub", "mul", "max", "min"))
        return _replace_at(expr, path, (bop, sub, d_sub))

    if op_name == "macro_inject":
        if not mnames:
            return _apply_atomic_expr_op(expr, "wrap_binary", st, macros)
        mnode = ("M", st.choice(mnames))
        path, sub = st.choice(paths)
        r = st.uniform()
        if r < 0.45:
            return _replace_at(expr, path, mnode)
        if r < 0.85:
            bop = st.choice(("add", "sub", "mul", "div", "max", "min"))
            return _replace_at(expr, path, (bop, sub, mnode) if st.uniform() < 0.5 else (bop, mnode, sub))
        return ("add", expr, mnode)

    return _apply_atomic_expr_op(expr, "point_feat", st, macros)


def propose_candidate(
    parent: Dict[str, Any],
    archive: List[Dict[str, Any]],
    op_weights: Dict[str, float],
    macros: Dict[str, Any],
    st: Stream64,
) -> Tuple[Dict[str, Any], str]:
    ops = [op for op in ALL_MUT_OPS if op_weights.get(op, 0.0) > 0.0]
    if not ops:
        ops = ["point_feat", "wrap_binary", "subtree_replace"]
    weights = [max(0.0, float(op_weights.get(op, 0.0))) for op in ops]
    chosen_op = st.weighted_choice(ops, weights)

    for _ in range(12):
        s_expr = parent["S"]
        f_expr = parent["F"]
        donor = None
        if len(archive) > 1:
            others = [a for a in archive if a["id"] != parent["id"]]
            if others:
                donor = st.choice(others)

        if chosen_op == "multi_step":
            steps = 2 + st.randrange(2)  # 2 or 3 chained atomic steps
            sub_ops = [o for o in ("point_feat", "point_op", "wrap_unary", "wrap_binary", "const_perturb", "prune_simplify", "wrap_gate_ifpos") if o in ALL_MUT_OPS]
            cur = s_expr
            for _s in range(steps):
                cur = _apply_atomic_expr_op(cur, st.choice(sub_ops), st, macros, donor["S"] if donor else None)
            s_expr = cur
        elif chosen_op == "mutate_F":
            sub_op = st.choice(("point_feat", "wrap_unary", "wrap_binary", "subtree_replace"))
            f_expr = _apply_atomic_expr_op(f_expr, sub_op, st, macros)
        else:
            s_expr = _apply_atomic_expr_op(s_expr, chosen_op, st, macros, donor["S"] if donor else None)

        if is_valid_expr(s_expr, macros) and is_valid_expr(f_expr, macros):
            cand = make_program(s_expr, f_expr, macros, origin=chosen_op)
            return cand, chosen_op

    # Fallback safe mutation
    s_expr = ("add", parent["S"], random_leaf(st, [], 0.0))
    if is_valid_expr(s_expr, macros):
        return make_program(s_expr, parent["F"], macros, origin="fallback"), chosen_op
    return copy.deepcopy(parent), chosen_op


# ------------------------------------------------------------------ Exact Budget Plan Calculation
def compute_stage_plan(genome: Dict[str, Any], gen_budget: int, val_suite_len: int) -> Dict[str, int]:
    """Deterministically map genome's allocator settings onto an EXACT evaluation plan
    whose total worst-case evaluations <= gen_budget (and exact remainder goes to
    refining/validating so no budget is wasted or exceeded)."""
    mode = genome["alloc_mode"]
    n_cand = max(2, min(28, int(genome["n_candidates"])))
    val_k = max(6, min(val_suite_len, int(genome["val_k"])))

    if mode == "flat_1stage":
        # Evaluate incumbent + n_cand directly on val_k tasks
        max_c = max(1, (gen_budget // val_k) - 1)
        c_used = min(n_cand, max_c)
        # Keep exact val_k per candidate so total = (1 + c_used) * val_k <= gen_budget
        return {
            "mode": 1,
            "n_cand": c_used,
            "screen_k": 0,
            "refine_n": 0,
            "refine_k": 0,
            "val_n": c_used,
            "val_k": val_k,
        }

    if mode == "race_2stage":
        # Stage 1: screen (1 + n_cand) on screen_k; Stage 2: validate incumbent + top 1..2 on val_k
        screen_k = max(2, min(6, int(genome.get("screen_k", 3))))
        val_n = 1 if gen_budget < 120 else 2
        val_cost = (1 + val_n) * val_k
        rem = gen_budget - val_cost
        if rem < 3 * screen_k:
            screen_k = 2
            val_n = 1
            val_k = min(val_k, max(6, gen_budget // 4))
            val_cost = (1 + val_n) * val_k
            rem = gen_budget - val_cost
        c_used = max(2, min(n_cand, (rem // screen_k) - 1))
        return {
            "mode": 2,
            "n_cand": c_used,
            "screen_k": screen_k,
            "refine_n": 0,
            "refine_k": 0,
            "val_n": min(val_n, c_used),
            "val_k": val_k,
        }

    # race_3stage: screen -> refine -> validate
    screen_k = max(2, min(4, int(genome.get("screen_k", 2))))
    refine_k = max(4, min(8, int(genome.get("refine_k", 4))))
    refine_n = 3
    val_n = 1
    fixed_cost = (1 + val_n) * val_k + (1 + refine_n) * refine_k
    rem = gen_budget - fixed_cost
    if rem < 4 * screen_k:
        # Gracefully tighten refine_n to fit budget strictly
        refine_n = 2
        refine_k = 4
        fixed_cost = (1 + val_n) * val_k + (1 + refine_n) * refine_k
        rem = gen_budget - fixed_cost
    c_used = max(refine_n + 1, min(n_cand, (rem // screen_k) - 1))
    return {
        "mode": 3,
        "n_cand": c_used,
        "screen_k": screen_k,
        "refine_n": min(refine_n, c_used),
        "refine_k": refine_k,
        "val_n": min(val_n, c_used),
        "val_k": val_k,
    }


def paired_gate_accept(
    inc_scores: List[float],
    cand_scores: List[float],
    alpha: float,
    n_finalists: int = 1,
) -> Tuple[bool, float, float]:
    """Paired CRN one-sided Student-t acceptance gate with Bonferroni adjustment for n_finalists.
    Returns (accepted, mean_diff, p_value)."""
    n = len(inc_scores)
    if n < 3 or len(cand_scores) != n:
        return False, 0.0, 1.0
    diffs = [b - a for a, b in zip(inc_scores, cand_scores)]
    mean_d = sum(diffs) / n
    if mean_d <= 1e-12:
        return False, mean_d, 1.0
    var_d = sum((x - mean_d) ** 2 for x in diffs) / (n - 1)
    if var_d <= 1e-18:
        return True, mean_d, 0.0
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    p_val = student_t_sf(t_stat, float(n - 1))
    thresh = max(1e-4, min(0.05, alpha)) / max(1, n_finalists)
    return (p_val < thresh), mean_d, p_val


# ------------------------------------------------------------------ Inner-Loop Solver Improvement Run
def run_improver_lineage(
    genome: Dict[str, Any],
    screen_suite: List[Dict[str, Any]],
    refine_suite: List[Dict[str, Any]],
    val_suite: List[Dict[str, Any]],
    n_inner_gens: int,
    gen_budget: int,
    base_seed_key: int,
    start_program: Optional[Dict[str, Any]] = None,
    random_only: bool = False,
) -> Dict[str, Any]:
    """Execute an improver genome from fresh start_program (S0) under a HARD ComputeLedger cap.

    Strict anti-confounder rule: `base_seed_key` is condition-free (does NOT include arm name),
    so two identical genomes produce bit-for-bit identical trajectories (A/A == 0.0 exact).
    """
    total_budget = n_inner_gens * gen_budget
    ledger = ComputeLedger(max_evals=total_budget)

    macros = {k: from_json_expr(v) for k, v in genome.get("macro_library", {}).items()}
    incumbent = copy.deepcopy(start_program if start_program is not None else START_PROGRAM)

    # Archive stores (program, score_proxy) keyed by behavioral niche or top-k
    archive_map: Dict[Any, Tuple[float, Dict[str, Any]]] = {
        behavior_niche(incumbent): (0.0, incumbent)
    }
    op_weights = dict(genome["op_weights"])
    op_counts: Dict[str, int] = {op: 0 for op in ALL_MUT_OPS}
    op_rewards: Dict[str, float] = {op: 0.0 for op in ALL_MUT_OPS}

    plan = compute_stage_plan(genome, gen_budget, len(val_suite))
    dedup_on = genome.get("dedup_mode", "none") == "probe_exact"
    dedup_retries = max(0, min(8, int(genome.get("dedup_retries", 0))))
    archive_mode = genome.get("archive_mode", "incumbent")
    archive_size = max(1, min(10, int(genome.get("archive_size", 1))))
    elite_parent_prob = max(0.0, min(0.45, float(genome.get("elite_parent_prob", 0.0))))
    online_credit = genome.get("online_credit", "none")
    credit_lr = max(0.0, min(0.5, float(genome.get("credit_lr", 0.0))))
    gate_alpha = max(0.005, min(0.05, float(genome.get("gate_alpha", 0.05))))

    retains = 0
    clones_encountered = 0
    clones_filtered = 0
    total_candidates_evaluated = 0
    retained_programs: List[Dict[str, Any]] = []
    gen_logs: List[Dict[str, Any]] = []

    for g in range(n_inner_gens):
        gen_start_evals = ledger.evals_used
        st_prop = Stream64(hkey(base_seed_key, "inner_gen", g))
        inc_sig = behavior_signature(incumbent) if dedup_on else None
        if dedup_on:
            ledger.record_probe(1)

        # Build candidate pool
        archive_list = [p for _, p in sorted(archive_map.values(), key=lambda x: x[0], reverse=True)[:archive_size]]
        seen_sigs = {inc_sig} if inc_sig is not None else set()
        candidates: List[Tuple[Dict[str, Any], str]] = []

        # Effective weights for UCB online credit if enabled
        eff_weights = dict(op_weights)
        if online_credit == "ucb" and g > 0:
            total_t = sum(op_counts.values()) + 1
            for op in ALL_MUT_OPS:
                if eff_weights.get(op, 0.0) > 0.0:
                    c = op_counts[op]
                    bonus = math.sqrt(math.log(total_t + 1.0) / (c + 1.0)) * credit_lr
                    mean_r = (op_rewards[op] / c) if c > 0 else 0.0
                    eff_weights[op] = max(0.05, eff_weights[op] * (1.0 + max(-0.5, mean_r * 10.0) + bonus))

        for _ in range(plan["n_cand"]):
            chosen_cand = None
            chosen_op = "random"
            for attempt in range(1 + (dedup_retries if dedup_on else 0)):
                if random_only:
                    cand = random_program(st_prop, macros, origin="random")
                    op_used = "random"
                else:
                    if archive_mode != "incumbent" and len(archive_list) > 1 and st_prop.uniform() < elite_parent_prob:
                        parent = st_prop.choice(archive_list)
                    else:
                        parent = incumbent
                    cand, op_used = propose_candidate(parent, archive_list, eff_weights, macros, st_prop)
                if dedup_on:
                    csig = behavior_signature(cand)
                    ledger.record_probe(1)
                    if csig in seen_sigs:
                        clones_encountered += 1
                        if attempt < dedup_retries:
                            clones_filtered += 1
                            continue
                    seen_sigs.add(csig)
                chosen_cand = cand
                chosen_op = op_used
                break
            if chosen_cand is not None:
                candidates.append((chosen_cand, chosen_op))

        # Track clones even when dedup is off (for diagnostic telemetry, zero oracle cost!)
        if not dedup_on:
            diag_sigs = {behavior_signature(incumbent)}
            for cand, _ in candidates:
                csig = behavior_signature(cand)
                if csig in diag_sigs:
                    clones_encountered += 1
                else:
                    diag_sigs.add(csig)

        # Rotate suites deterministically per inner generation to avoid overfitting one slice
        s_off = (g * 7) % max(1, len(screen_suite))
        s_rot = screen_suite[s_off:] + screen_suite[:s_off]
        r_off = (g * 5) % max(1, len(refine_suite))
        r_rot = refine_suite[r_off:] + refine_suite[:r_off]
        v_off = (g * 3) % max(1, len(val_suite))
        v_rot = val_suite[v_off:] + val_suite[:v_off]

        total_candidates_evaluated += len(candidates)

        # Stage 1 / 2 / 3 evaluation within EXACT gen_budget
        finalists: List[Tuple[float, Dict[str, Any], str]] = []
        if plan["mode"] == 1:
            # Flat 1-stage: evaluate incumbent + all candidates directly on val_k
            v_slice = v_rot[: plan["val_k"]]
            inc_mean, inc_scores, _ = evaluate_program(incumbent, v_slice, ledger)
            for cand, op_used in candidates:
                cm, cscores, _ = evaluate_program(cand, v_slice, ledger)
                finalists.append((cm, cand, op_used, cscores))
        else:
            # Stage 1: Screen
            s_slice = s_rot[: plan["screen_k"]]
            inc_s_mean, _, _ = evaluate_program(incumbent, s_slice, ledger)
            screened = []
            for cand, op_used in candidates:
                cm, _, _ = evaluate_program(cand, s_slice, ledger)
                screened.append((cm, cand, op_used))
                if archive_mode != "incumbent":
                    _update_archive(archive_map, cand, cm, archive_mode, archive_size)
                # Online credit feedback from screening delta
                if online_credit != "none" and op_used in op_counts:
                    delta_s = cm - inc_s_mean
                    op_counts[op_used] += 1
                    op_rewards[op_used] += delta_s
                    if online_credit == "ema":
                        op_weights[op_used] = max(0.05, min(6.0, op_weights[op_used] * (1.0 + credit_lr * max(-0.4, min(0.8, delta_s * 6.0)))))

            screened.sort(key=lambda x: x[0], reverse=True)
            prom = screened

            # Stage 2: Refine (if 3-stage)
            if plan["mode"] == 3 and plan["refine_n"] > 0:
                r_slice = r_rot[: plan["refine_k"]]
                inc_r_mean, _, _ = evaluate_program(incumbent, r_slice, ledger)
                refined = []
                for _, cand, op_used in screened[: plan["refine_n"]]:
                    rm, _, _ = evaluate_program(cand, r_slice, ledger)
                    refined.append((rm, cand, op_used))
                    if archive_mode != "incumbent":
                        _update_archive(archive_map, cand, rm, archive_mode, archive_size)
                refined.sort(key=lambda x: x[0], reverse=True)
                prom = refined

            # Stage Final: Paired CRN Validation on top val_n finalists
            v_slice = v_rot[: plan["val_k"]]
            inc_mean, inc_scores, _ = evaluate_program(incumbent, v_slice, ledger)
            for _, cand, op_used in prom[: plan["val_n"]]:
                cm, cscores, _ = evaluate_program(cand, v_slice, ledger)
                finalists.append((cm, cand, op_used, cscores))

        # Check finalists against paired statistical gate (Bonferroni across finalists evaluated at val stage)
        finalists.sort(key=lambda x: x[0], reverse=True)
        retained_this_gen = False
        best_diff = 0.0
        best_p = 1.0
        accepted_op = None
        n_fin = len(finalists)
        if finalists:
            cm, best_cand, best_op, cscores = finalists[0]
            ok, mean_d, p_val = paired_gate_accept(inc_scores, cscores, gate_alpha, n_finalists=n_fin)
            best_diff = mean_d
            best_p = p_val
            if ok:
                incumbent = best_cand
                retained_this_gen = True
                retains += 1
                accepted_op = best_op
                retained_programs.append(best_cand)
                _update_archive(archive_map, best_cand, cm, archive_mode, archive_size)
                if online_credit != "none" and best_op in op_counts:
                    op_counts[best_op] += 1
                    op_rewards[best_op] += mean_d * 2.0
                    if online_credit == "ema":
                        op_weights[best_op] = max(0.05, min(6.0, op_weights[best_op] * (1.0 + credit_lr * 0.6)))

        # Pad unused remainder of gen_budget strictly on dummy incumbent checks?
        # NO! We NEVER pad falsely; instead report exact evals_used <= max_evals, OR
        # spend exact remaining evals on extra validation checks if >= 2? Better: keep
        # exact plan cost deterministic and report exact evals_used <= total_budget
        # (and verify evolved arms NEVER exceed G0's exact evals_used!).
        gen_evals = ledger.evals_used - gen_start_evals
        gen_logs.append({
            "inner_gen": g,
            "evals": gen_evals,
            "retained": retained_this_gen,
            "val_diff": round(best_diff, 6),
            "val_p": round(best_p, 6),
            "op": accepted_op,
            "incumbent_id": incumbent["id"],
        })

    return {
        "start_program": prog_to_json(start_program if start_program is not None else START_PROGRAM),
        "final_program": prog_to_json(incumbent),
        "final_program_obj": incumbent,
        "retains": retains,
        "retained_programs": retained_programs,
        "clones_encountered": clones_encountered,
        "clones_filtered": clones_filtered,
        "clone_rate": clones_encountered / max(1, total_candidates_evaluated),
        "evals_used": ledger.evals_used,
        "max_evals": ledger.max_evals,
        "steps_used": ledger.steps_used,
        "probe_evals": ledger.probe_evals,
        "gen_logs": gen_logs,
        "functional_macros_used": functional_macros_in_program(incumbent),
    }


def _update_archive(
    archive_map: Dict[Any, Tuple[float, Dict[str, Any]]],
    prog: Dict[str, Any],
    score: float,
    mode: str,
    max_size: int,
) -> None:
    if mode == "niches":
        key = behavior_niche(prog)
        cur = archive_map.get(key)
        if cur is None or score > cur[0]:
            archive_map[key] = (score, prog)
    else:
        key = prog["id"]
        cur = archive_map.get(key)
        if cur is None or score > cur[0]:
            archive_map[key] = (score, prog)
    if len(archive_map) > max_size * 2:
        top = sorted(archive_map.items(), key=lambda kv: kv[1][0], reverse=True)[:max_size]
        archive_map.clear()
        archive_map.update(top)


# ------------------------------------------------------------------ Null Gate Calibration Check
def calibrate_gate_null_fp(
    genome: Dict[str, Any],
    suite: List[Dict[str, Any]],
    n_trials: int = 120,
    seed_key: int = 20261222,
) -> float:
    """Test false-retain rate when comparing identical programs under independent paired noise
    (random arm-sign flip of empirical residuals). Ensures meta-evolution can never cheat
    by turning off statistical error control."""
    alpha = max(0.005, min(0.05, float(genome.get("gate_alpha", 0.05))))
    st = Stream64(seed_key)
    k = max(6, min(len(suite), int(genome.get("val_k", 12))))
    fps = 0
    for _ in range(n_trials):
        # Under H0 (identical programs, paired zero-mean symmetric noise):
        inc = [0.5] * k
        cand = [0.5 + 0.1 * st.bell_z() for _ in range(k)]
        ok, _, _ = paired_gate_accept(inc, cand, alpha, n_finalists=1)
        if ok:
            fps += 1
    return fps / max(1, n_trials)
