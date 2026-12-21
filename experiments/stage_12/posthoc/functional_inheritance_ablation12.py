#!/usr/bin/env python3
"""Post-hoc causal ablation of inherited primitives in Stage 12 confirmatory run.

For every Phase A (S12) and Phase B (B_FULL, B_LIB_ONLY, B_PLACEBO) final program that references
any library primitive, replaces each referenced primitive with constant 0.0 (and 1.0) and measures
exact score differences on untouched test tasks, distinguishing genuinely functional inheritance
from dead-code introns (like Stage 11 rep2 G4's L2_0/L2_1 which showed 0.000000000000 diff).
"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))
import core12 as C12  # noqa: E402
from core12 import C, S11  # noqa: E402


def ablate_prog(prog, prim_name, const_val):
    p2 = copy.deepcopy(prog)
    p2["lib_used"][prim_name] = ("c", float(const_val))
    return p2


def main():
    run = Path(sys.argv[1])
    out = Path(sys.argv[2])
    P = json.loads((run / "prereg_frozen.json").read_text())
    t = P["test"]
    t_a = C.suite(t["salt"], "test_orig", C.ORIG_DOMAINS, 20, t["orig_budget"]) + C.suite(t["salt"], "test_budget", C.ORIG_DOMAINS, 15, t["budget_budget"])
    t_b = C.suite(t["salt"], "test_transfer", C.TRANSFER_DOMAINS, 20, t["transfer_budget"]) + C.suite(t["salt"], "test_transfer_b36", C.TRANSFER_DOMAINS, 15, t["transfer_b36_budget"])
    seeds = [0, 1]

    rows = []
    for phase, arms, tasks in [("phase_a", ["S12"], t_a), ("phase_b", ["B_FULL", "B_LIB_ONLY", "B_PLACEBO"], t_b)]:
        for arm in arms:
            for rep in range(P["replicates"]):
                fin = json.loads((run / "lineages" / phase / arm / f"rep{rep}" / "FINAL.json").read_text())
                prog = S11._from_jsonable(fin["incumbent"])
                lib_used = prog.get("lib_used", {})
                if not lib_used:
                    continue
                ev_full = C.evaluate(prog, tasks, seeds)
                for pn in sorted(lib_used.keys()):
                    ev0 = C.evaluate(ablate_prog(prog, pn, 0.0), tasks, seeds)
                    ev1 = C.evaluate(ablate_prog(prog, pn, 1.0), tasks, seeds)
                    d0 = [abs(a - b) for a, b in zip(ev_full["scores"], ev0["scores"])]
                    d1 = [abs(a - b) for a, b in zip(ev_full["scores"], ev1["scores"])]
                    max_d = max(max(d0), max(d1))
                    delta_vs_0 = ev_full["mean"] - ev0["mean"]
                    delta_vs_1 = ev_full["mean"] - ev1["mean"]
                    rows.append({
                        "phase": phase, "arm": arm, "rep": rep, "primitive": pn,
                        "expr": C.to_str(lib_used[pn]),
                        "origin": fin.get("lib_origin", {}).get(pn, "unknown"),
                        "probe_flagged_functional": C12.primitive_is_functional(prog, pn),
                        "full_mean": round(ev_full["mean"], 5),
                        "ablate_0_mean": round(ev0["mean"], 5),
                        "ablate_1_mean": round(ev1["mean"], 5),
                        "causal_gain_over_0": round(delta_vs_0, 5),
                        "causal_gain_over_1": round(delta_vs_1, 5),
                        "max_abs_diff": round(max_d, 6),
                        "nonzero_runs_ablate_0": sum(x > 0 for x in d0),
                        "n_runs": len(d0),
                        "is_functional_on_test": max_d > 1e-12,
                        "is_beneficial_on_test": (delta_vs_0 > 0) or (delta_vs_1 > 0),
                    })
    n_tot = len(rows)
    n_func = sum(r["is_functional_on_test"] for r in rows)
    n_benef = sum(r["is_beneficial_on_test"] for r in rows)
    n_intron = n_tot - n_func
    n_probe_agree = sum(r["probe_flagged_functional"] == r["is_functional_on_test"] for r in rows)
    summary = {
        "posthoc_ablation": True,
        "total_primitive_references_in_finals": n_tot,
        "functional_on_untouched_test": n_func,
        "beneficial_on_untouched_test": n_benef,
        "dead_code_introns_on_test": n_intron,
        "probe_vs_test_ablation_agreement": f"{n_probe_agree}/{n_tot}",
        "by_arm": {
            arm: {
                "n_refs": sum(r["arm"] == arm for r in rows),
                "n_functional": sum(r["arm"] == arm and r["is_functional_on_test"] for r in rows),
                "n_beneficial": sum(r["arm"] == arm and r["is_beneficial_on_test"] for r in rows),
                "mean_causal_gain_over_0": round(
                    sum(r["causal_gain_over_0"] for r in rows if r["arm"] == arm) / max(1, sum(r["arm"] == arm for r in rows)), 5
                ),
            }
            for arm in ("S12", "B_FULL", "B_LIB_ONLY", "B_PLACEBO")
        },
        "rows": rows,
    }
    out.write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
