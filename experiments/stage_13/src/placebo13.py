"""Stage 13 uncontaminated scrambled placebo (condition F).

Stage 12's B_PLACEBO inherited the real library and process memory of RAND12, which ran under the same validated
gate and therefore donated validated, functional primitives (Stage 12 H9 invalid as a negative control). This
module builds a placebo that carries the SAME AMOUNT of inherited state as the paired full-inheritance donor but
NONE of its validated content:

  library   same number of primitives with the same size profile as the paired donor library, each a fresh
            random expression tree (seeded, never evaluated, never gated). Names are generic (L_placebo_*).
  meta      the paired donor's shrunk process memory with every table's values randomly re-assigned to keys
            (same concentration, wrong assignments): no information about which operator, target, feature or
            binop worked. prim_credit is re-keyed onto the placebo primitives with shuffled values.

audit() is run BEFORE Phase B and fails closed if any placebo primitive is canonically equal to a donor library
primitive or to any subtree of any Phase A program (incumbents, elites, library), or if any table is not a pure
permutation of the donor's values.
"""
from __future__ import annotations

import copy
import json
import random

import core12 as C12
import search12 as S12
from core12 import C, S11


def _subtrees(e, out):
    out.add(json.dumps(C.canon(e)))
    if e[0] not in ("c", "f", "L"):
        for x in e[1:]:
            _subtrees(x, out)


def _expand(e, lib):
    if e[0] == "L" and e[1] in lib:
        return _expand(C.from_json(lib[e[1]]), lib)
    if e[0] in ("c", "f", "L"):
        return e
    return tuple([e[0]] + [_expand(x, lib) for x in e[1:]])


def _rand_expr(rng, size_target):
    for _ in range(200):
        e = S11.rand_tree(rng, max(1, min(4, size_target // 2 + 1)), {})
        if "('f'" in repr(e) and 3 <= C.size(e) <= 9:
            return e
    return ("add", ("f", rng.choice(list(C.FEATURES))), ("c", round(rng.uniform(-1, 1), 4)))


def _scramble_table(rng, tbl):
    keys = sorted(tbl)
    vals = [copy.deepcopy(tbl[k]) for k in keys]
    rng.shuffle(vals)
    return dict(zip(keys, vals))


def validated_index(phase_a_dir):
    validated = set()
    for gfile in sorted(phase_a_dir.glob("*/rep*/G*.json")):
        c = json.loads(gfile.read_text())
        lib = c["state"].get("library", {})
        for p in [c["state"]["incumbent"]] + c["state"].get("elites", []):
            for key in ("S", "F"):
                _subtrees(_expand(C.from_json(p[key]), lib), validated)
        for v in lib.values():
            _subtrees(_expand(C.from_json(v), lib), validated)
    return validated


def build_scrambled_start(start_program, donor_final, rep, forbidden, salt="S13-PLACEBO"):
    rng = random.Random(C12.seed_int(salt, rep))
    st = S12.initial_state12(start_program)
    dlib = donor_final.get("library", {})
    lib = {}
    for k, name in enumerate(sorted(dlib)):
        e = _rand_expr(rng, C.size(C.from_json(dlib[name])))
        tries = 0
        while json.dumps(C.canon(e)) in forbidden and tries < 500:   # never reproduce validated Phase A content
            e = _rand_expr(rng, C.size(C.from_json(dlib[name]))); tries += 1
        lib[f"L_placebo_{rep}_{k}"] = C.canon(e)
    st["library"] = lib
    st["lib_origin"] = {k: "placebo:scrambled" for k in lib}
    m = S12.shrink_meta_for_inheritance(donor_final["meta"])
    out = copy.deepcopy(m)
    out["op"] = _scramble_table(rng, m["op"])
    for tbl in ("mode_op", "mode_target", "mode_feat", "mode_binop"):
        modes = sorted(m[tbl])
        pooled = [_scramble_table(rng, m[tbl][md]) for md in modes]
        rng.shuffle(pooled)                       # also break the weakness-mode -> table association
        out[tbl] = {md: pooled[i] for i, md in enumerate(modes)}
    out["global_feat"] = _scramble_table(rng, m["global_feat"])
    out["global_binop"] = _scramble_table(rng, m["global_binop"])
    pc_vals = [copy.deepcopy(v) for _, v in sorted(m.get("prim_credit", {}).items())]
    rng.shuffle(pc_vals)
    out["prim_credit"] = {name: pc_vals[i] for i, name in enumerate(sorted(lib)) if i < len(pc_vals)}
    out["placebo"] = True
    st["meta"] = out
    return st


def audit(placebo_states, phase_a_dir, donor_finals):
    """Returns (ok, report). phase_a_dir: lineages/phase_a; donor_finals: {rep: FINAL dict}."""
    validated = validated_index(phase_a_dir)
    collisions, perm_fail = [], []
    for rep, st in placebo_states.items():
        for name, e in st["library"].items():
            if json.dumps(C.canon(C.from_json(e))) in validated:
                collisions.append({"rep": rep, "primitive": name, "expr": C.to_str(C.from_json(e))})
        dm = S12.shrink_meta_for_inheritance(donor_finals[rep]["meta"])
        pm = st["meta"]

        def ms(t):
            return sorted(json.dumps(v) for v in t.values())
        for tbl in ("op", "global_feat", "global_binop"):
            if ms(pm[tbl]) != ms(dm[tbl]):
                perm_fail.append({"rep": rep, "table": tbl})
        for tbl in ("mode_op", "mode_target", "mode_feat", "mode_binop"):
            a = sorted(json.dumps(sorted(json.dumps(v) for v in pm[tbl][m].values())) for m in pm[tbl])
            b = sorted(json.dumps(sorted(json.dumps(v) for v in dm[tbl][m].values())) for m in dm[tbl])
            if a != b:
                perm_fail.append({"rep": rep, "table": tbl})
        if any(lo.startswith("inherited:") for lo in st["lib_origin"].values()):
            collisions.append({"rep": rep, "primitive": "*", "expr": "donor provenance present"})
    rep = {"n_placebo_states": len(placebo_states), "validated_subtrees_indexed": len(validated),
           "collisions_with_validated_phase_a_content": collisions, "meta_tables_not_pure_permutations": perm_fail,
           "placebo_library_sizes": {r: len(s["library"]) for r, s in placebo_states.items()}}
    rep["ok"] = not collisions and not perm_fail
    return rep["ok"], rep
