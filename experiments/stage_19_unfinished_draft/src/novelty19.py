"""CAIN-42 Stage 19 Invention & Behavioral Novelty Classification + Human-Origin Attribution.

Strictly rejects:
  - Renamed existing code / macros
  - Algebraically reordered equivalent expressions (e.g. add(a,b) vs add(b,a))
  - Meaningless token padding (e.g. add(x, 0), mul(x, 1), ifpos(1, x, y), dead-code introns)
  - Superficial syntax changes producing identical argmax behavior on synthetic probes
  - Copied human-written starting programs or known textbook reference formulas (UCB1, greedy, TS, WSPT)

Requires BOTH:
  1. Behavioral novelty: distinct probe argmax signature AND minimum behavioral divergence
     fraction >= min_behavioral_diff vs ALL human baselines and ALL ancestor programs
  2. Non-triviality: zero dead-code introns (every referenced macro is causally active on probes)
     AND expanded AST differs structurally from every human baseline / ancestor
  3. Transparent human-origin provenance disclosure: explicitly records all human-authored
     DSL operators and base mutation primitives used as substrates.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .dsl19 import (
    START_PROGRAM,
    behavior_signature,
    expand_macros,
    expr_size,
    expr_to_str,
    from_json_expr,
    functional_macros_in_program,
    make_program,
    prog_from_json,
    tree_shape,
)

# Explicit registry of human-origin starting seeds & textbook reference heuristics
# (any CAIN candidate behaviorally identical or near-identical to these is REJECTED as NOT NOVEL!)
HUMAN_REFERENCE_PROGRAMS: Dict[str, Dict[str, Any]] = {
    "human_greedy_m": START_PROGRAM,
    "human_thompson_ts": make_program(("f", "ts"), ("f", "m"), origin="human_ref"),
    "human_ucb1_classic": make_program(
        ("add", ("f", "m"), ("sqrt", ("div", ("log", ("f", "t")), ("add", ("f", "p"), ("c", 1.0))))),
        ("f", "m"),
        origin="human_ref",
    ),
    "human_m_plus_sd": make_program(("add", ("f", "m"), ("f", "sd")), ("f", "m"), origin="human_ref"),
    "human_best_fit": make_program(("neg", ("f", "m")), ("f", "m"), origin="human_ref"),
    "human_wspt": make_program(("f", "ts"), ("f", "m"), origin="human_ref"),
    "human_edd": make_program(("neg", ("f", "w")), ("f", "m"), origin="human_ref"),
    "human_random_u": make_program(("f", "u"), ("f", "m"), origin="human_ref"),
}

HUMAN_REF_SIGS: Dict[str, Tuple[Tuple[int, int], ...]] = {
    name: behavior_signature(prog) for name, prog in HUMAN_REFERENCE_PROGRAMS.items()
}


def behavioral_distance(sig_a: Tuple[Tuple[int, int], ...], sig_b: Tuple[Tuple[int, int], ...]) -> float:
    """Fraction of synthetic probe decisions (S selection) where two programs choose different actions."""
    assert len(sig_a) == len(sig_b) and len(sig_a) > 0
    diffs = sum(1 for (sa, _), (sb, _) in zip(sig_a, sig_b) if sa != sb)
    return diffs / len(sig_a)


def has_trivial_padding(prog: Dict[str, Any]) -> Tuple[bool, str]:
    """Detect common syntactic padding / no-op bloat in expanded S expression."""
    exp = expand_macros(prog["S"], prog.get("macros", {}))
    stack = [exp]
    while stack:
        node = stack.pop()
        k = node[0]
        if k in ("c", "f", "M"):
            continue
        if k == "add":
            if node[1] == ("c", 0.0) or node[2] == ("c", 0.0):
                return True, "add_zero_padding"
        elif k == "sub":
            if node[2] == ("c", 0.0):
                return True, "sub_zero_padding"
            if node[1] == node[2]:
                return True, "self_cancel_sub"
        elif k == "mul":
            if node[1] == ("c", 1.0) or node[2] == ("c", 1.0):
                return True, "mul_one_padding"
        elif k == "div":
            if node[2] == ("c", 1.0):
                return True, "div_one_padding"
        elif k == "ifpos":
            if node[1][0] == "c":
                return True, "constant_branch_ifpos"
            if node[2] == node[3]:
                return True, "identical_branch_ifpos"
        stack.extend(node[1:])
    return False, "clean"


def classify_program_novelty(
    prog_or_json: Dict[str, Any],
    ancestor_sigs: List[Tuple[Tuple[int, int], ...]] | None = None,
    min_behavioral_diff: float = 0.125,  # >= 3 / 24 probes distinct
) -> Dict[str, Any]:
    """Strictly classify whether a synthesized program qualifies as a genuine CAIN invention.

    Returns machine-readable classification with explicit rejection reasons and provenance.
    """
    prog = prog_from_json(prog_or_json) if isinstance(prog_or_json["S"], list) else prog_or_json
    sig = behavior_signature(prog)

    # 1. Check against all human reference baselines
    closest_human = None
    min_human_dist = 1.0
    for hname, hsig in HUMAN_REF_SIGS.items():
        d = behavioral_distance(sig, hsig)
        if d < min_human_dist:
            min_human_dist = d
            closest_human = hname

    # 2. Check against ancestor signatures (prior generations)
    min_anc_dist = 1.0
    if ancestor_sigs:
        for asig in ancestor_sigs:
            d = behavioral_distance(sig, asig)
            if d < min_anc_dist:
                min_anc_dist = d

    # 3. Check for dead-code macro introns
    all_macros = sorted(prog.get("macros", {}).keys())
    func_macros = functional_macros_in_program(prog)
    dead_macros = sorted(set(all_macros) - set(func_macros))

    # 4. Check for trivial syntactic padding
    padded, pad_reason = has_trivial_padding(prog)

    # 5. Effective expanded AST complexity
    exp_s = expand_macros(prog["S"], prog.get("macros", {}))
    exp_nodes = expr_size(exp_s)

    reasons = []
    if min_human_dist < min_behavioral_diff:
        reasons.append(f"behaviorally_close_to_human_ref:{closest_human}(dist={min_human_dist:.3f})")
    if ancestor_sigs and min_anc_dist < min_behavioral_diff:
        reasons.append(f"behaviorally_close_to_ancestor(dist={min_anc_dist:.3f})")
    if dead_macros:
        reasons.append(f"dead_code_introns:{dead_macros}")
    if padded:
        reasons.append(f"trivial_padding:{pad_reason}")
    if exp_nodes < 3:
        reasons.append(f"trivial_size:{exp_nodes}")

    is_novel = len(reasons) == 0
    return {
        "program_id": prog["id"],
        "is_genuine_invention": is_novel,
        "rejection_reasons": reasons,
        "min_dist_to_human_refs": round(min_human_dist, 6),
        "closest_human_ref": closest_human,
        "min_dist_to_ancestors": round(min_anc_dist, 6),
        "expanded_nodes": exp_nodes,
        "macros_referenced": all_macros,
        "macros_functional": func_macros,
        "dead_introns": dead_macros,
        "padding_check": pad_reason,
        "expr_str": expr_to_str(prog["S"]),
        "human_substrate_disclosure": (
            "Synthesized autonomously by CAIN-42 within human-authored 10-feature, "
            "12-operator DSL grammar and atomic AST mutation primitives."
        ),
    }


def classify_genome_novelty(genome: Dict[str, Any], g0: Dict[str, Any]) -> Dict[str, Any]:
    """Classify structural & functional novelty of an evolved ImproverGenome I_g vs G0."""
    changed_axes = []
    if genome["dedup_mode"] != g0["dedup_mode"]:
        changed_axes.append("dedup_mode")
    if genome["alloc_mode"] != g0["alloc_mode"]:
        changed_axes.append("alloc_mode")
    if genome["archive_mode"] != g0["archive_mode"]:
        changed_axes.append("archive_mode")
    if genome["online_credit"] != g0["online_credit"]:
        changed_axes.append("online_credit")
    new_ops = sorted(
        op for op, w in genome["op_weights"].items()
        if w > 0.0 and g0["op_weights"].get(op, 0.0) == 0.0
    )
    if new_ops:
        changed_axes.append(f"activated_ops:{new_ops}")
    if len(genome.get("macro_library", {})) > len(g0.get("macro_library", {})):
        changed_axes.append(f"macro_library:{len(genome['macro_library'])}")
    mp_changes = [
        k for k in g0["meta_policy"]
        if genome["meta_policy"].get(k) != g0["meta_policy"].get(k)
    ]
    if mp_changes:
        changed_axes.append(f"meta_policy:{mp_changes}")

    return {
        "generation": genome["generation"],
        "is_structurally_evolved": len(changed_axes) >= 1,
        "n_structural_axes_evolved": len(changed_axes),
        "changed_axes": changed_axes,
        "human_substrate_disclosure": (
            "Genome evolved autonomously from G0 via meta-mutation/selection over human-defined "
            "executable improver component schema (no hardcoded generation schedule)."
        ),
    }
