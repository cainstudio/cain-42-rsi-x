#!/usr/bin/env python3
"""Stage 14 diagnostic D14-L (EXPLORATORY counterfactual; not preregistered; Stage 13 outcomes were already seen).

Question: does the VALIDATED inherited library cause additional later cycles under a frozen process, beyond
(a) having any library of matched size (scrambled placebo content) and (b) having no inherited library?
All variants run the frozen Stage 13 code with Stage 13 condition C's exact arm configuration AND its exact RNG tag
(phase_b|B13_LIB_FROZEN|rep) and paired suites, so they differ ONLY in the starting library content:
  C_REPRO : validated inherited library (must reproduce the published C checkpoints byte-for-byte; harness check)
  C_SCR   : matched-size scrambled placebo library (src/placebo13.py content, audited not to contain validated subtrees)
  C_EMPTY : no inherited library
Retains are confirmed on an independent diagnostic suite (salt S14-DIAG-CONFIRM...), never the Stage 13 untouched test.
Usage: python3 -I cf14_library.py STAGE13_DIR EVIDENCE_RUN_DIR OUTDIR --variants C_SCR,C_EMPTY --reps 0-31 [--workers 6]"""
import copy
import json
import sys
from multiprocessing import Pool
from pathlib import Path

S13 = Path(sys.argv[1]).resolve(); RUN = Path(sys.argv[2]).resolve(); OUT = Path(sys.argv[3]).resolve()
VARIANTS = sys.argv[sys.argv.index("--variants") + 1].split(",")
lo, hi = sys.argv[sys.argv.index("--reps") + 1].split("-")
REPS = list(range(int(lo), int(hi) + 1))
W = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 6
CONF_SALT = "S14-DIAG-CONFIRM-2026-12-21-independent"
sys.path.insert(0, str(S13)); sys.path.insert(0, str(S13 / "src"))
import run13 as R  # noqa: E402
S12, C12, C, P13 = R.S12, R.C12, R.C, R.P13
PRE = json.loads((RUN / "prereg_frozen.json").read_text()); PB = PRE["phase_b"]
assert CONF_SALT not in (PB["search_salt"], PRE["test"]["salt"])
ARM = "B13_LIB_FROZEN"
CFG = R.PHASE_B_ARMS13[ARM]
ARM_RUN_CFG = {"mode": "s12", "racing": True, "meta_use": CFG["meta_use"], "meta_learn": CFG["meta_learn"],
               "library": CFG["library"], "proposal": "mutate", "dedup": True}
_VIDX = {}


def start_state(variant, rep, start_prog):
    if variant == "C_REPRO":
        return R.phase_b_start_state13(ARM, rep, start_prog, RUN)
    st = S12.initial_state12(start_prog)
    if variant == "C_EMPTY":
        return st
    if variant == "C_SCR":
        donor = json.loads((RUN / "lineages" / "phase_a" / "S12" / f"rep{rep}" / "FINAL.json").read_text())
        if "v" not in _VIDX:
            _VIDX["v"] = P13.validated_index(RUN / "lineages" / "phase_a")
        scr = P13.build_scrambled_start(start_prog, donor, rep, _VIDX["v"])
        st["library"] = scr["library"]; st["lib_origin"] = scr["lib_origin"]   # library content only; meta stays fresh (C does not inherit meta)
        return st
    raise ValueError(variant)


def run_one(job):
    variant, rep = job
    sp = PB["start_programs_by_rep"][rep % len(PB["start_programs_by_rep"])]
    st0 = start_state(variant, rep, sp)
    vdir = OUT / variant
    S12.run_lineage12("phase_b", PB, ARM, rep, vdir, PB["domains"], PB["budgets"], PB["G"], sp, ARM_RUN_CFG,
                      start_state=copy.deepcopy(st0), suite_key=f"phase_b_paired|rep{rep}")
    d = vdir / "phase_b" / ARM / f"rep{rep}"
    gens = [json.loads((d / f"G{g}.json").read_text()) for g in range(PB["G"])]
    pub = RUN / "lineages" / "phase_b" / ARM / f"rep{rep}"
    repro = [g["hash"] == json.loads((pub / f"G{i}.json").read_text())["hash"] for i, g in enumerate(gens)] if variant == "C_REPRO" else None
    prev = S11_from(st0["incumbent"])
    rows = []
    for g, ck in enumerate(gens):
        rec = ck["record"]
        row = {"g": g, "retained": rec["retained"], "weakness": rec["weakness"]["key"], "library_size": rec["library_size"]}
        new = S11_from(ck["state"]["incumbent"])
        if rec["retained"]:
            tasks = C12.multi_suite(f"{CONF_SALT}|rep{rep}|g{g}", "val", PB["domains"], PB["budgets"], 25)
            a = C.evaluate(prev, tasks, [0, 1, 2, 3]); b = C.evaluate(new, tasks, [0, 1, 2, 3])
            diffs = [y - x for x, y in zip(a["scores"], b["scores"])]
            row["confirm_gain"] = round(sum(diffs) / len(diffs), 6)
            row["uses_inherited_prim"] = any(str(ck["state"]["lib_origin"].get(k, "")).startswith(("inherited:", "placebo:"))
                                             for k in C12.functional_primitives_used(ck["state"]["incumbent"]))
        rows.append(row)
        prev = new
    return {"variant": variant, "rep": rep, "repro_hash_match": repro, "gens": rows,
            "start_library_size": len(st0.get("library", {})), "compute_runs": sum(g["record"]["compute_runs"] for g in gens)}


def S11_from(q):
    return R.S11._from_jsonable(q)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(v, r) for r in REPS for v in VARIANTS]
    with Pool(W) as pool, (OUT / "cf14_rows.jsonl").open("a") as f:
        for res in pool.imap_unordered(run_one, jobs):
            f.write(json.dumps(res, sort_keys=True) + "\n"); f.flush()
            print(res["variant"], res["rep"], "retains", sum(g["retained"] for g in res["gens"]), "repro", res["repro_hash_match"], flush=True)
