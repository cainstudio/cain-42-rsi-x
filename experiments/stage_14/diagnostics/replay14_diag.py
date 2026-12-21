#!/usr/bin/env python3
"""Stage 14 diagnostic D14-R (EXPLORATORY, not preregistered, not evidence for any Stage 14 hypothesis).

Deterministically replays published Stage 13 Phase B generations with the FROZEN Stage 13 code, instrumenting every
oracle evaluation. Each replayed generation must reproduce the published checkpoint hash exactly (proof that the
instrumented replay is the published computation). Then every program evaluated in that generation (incumbent +
all K candidates) is scored on an independent large "truth" suite whose salt is disjoint from the search salts
and from the untouched test salt, to estimate each candidate's real effect.

Usage: python3 -I replay14_diag.py STAGE13_DIR EVIDENCE_RUN_DIR OUT_JSONL --reps 0,1,2,3 [--workers 6]
Reads only; writes only OUT_JSONL.
"""
import copy
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

S13 = Path(sys.argv[1]).resolve()
RUN = Path(sys.argv[2]).resolve()
OUT = Path(sys.argv[3])
REPS = [int(x) for x in sys.argv[sys.argv.index("--reps") + 1].split(",")]
W = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 6
TRUTH_SALT = "S14-DIAG-TRUTH-2026-12-21-independent"
TRUTH_PER_STRATUM = 25
TRUTH_SEEDS = [0, 1, 2, 3]
sys.path.insert(0, str(S13)); sys.path.insert(0, str(S13 / "src"))

import run13 as R  # noqa: E402  (frozen Stage 13 code)
S12, C12, C = R.S12, R.C12, R.C

PRE = json.loads((RUN / "prereg_frozen.json").read_text())
PB = PRE["phase_b"]
assert TRUTH_SALT not in (PB["search_salt"], PRE["phase_a"]["search_salt"], PRE["test"]["salt"])

_LOG = []
_orig_eval = C.evaluate


def _logged_eval(p, tasks, seeds, with_diag=False, **kw):
    e = _orig_eval(p, tasks, seeds, with_diag=with_diag, **kw)
    _LOG.append({"prog": p, "n_runs": e["n_runs"], "mean": e["mean"], "scores": tuple(round(x, 12) for x in e["scores"])})
    return e


def replay_lineage(job):
    arm, rep = job
    C.evaluate = _logged_eval
    cfg = R.PHASE_B_ARMS13[arm]
    arm_run_cfg = {"mode": "s12", "racing": True, "meta_use": cfg["meta_use"], "meta_learn": cfg["meta_learn"],
                   "library": cfg["library"], "proposal": "mutate", "dedup": True}
    start_prog = PB["start_programs_by_rep"][rep % len(PB["start_programs_by_rep"])]
    d = RUN / "lineages" / "phase_b" / arm / f"rep{rep}"
    tag, suite_key = f"phase_b|{arm}|{rep}", f"phase_b_paired|rep{rep}"
    out = []
    for g in range(PB["G"]):
        stored = json.loads((d / f"G{g}.json").read_text())
        state_in = R.phase_b_start_state13(arm, rep, start_prog, RUN) if g == 0 else json.loads((d / f"G{g-1}.json").read_text())["state"]
        _LOG.clear()
        t0 = time.time()
        state, rec = S12.run_generation12(PB, arm_run_cfg, tag, g, copy.deepcopy(state_in), PB["domains"], PB["budgets"], suite_key, PB)
        body = {"phase": "phase_b", "arm": arm, "rep": rep, "generation": g, "prev_hash": stored["prev_hash"], "state": state, "record": rec}
        match = C12.h_json(body) == stored["hash"]
        calls = list(_LOG)
        replay_runs = sum(c["n_runs"] for c in calls)
        # Stage the calls: order is inc screen, K cands screen, inc full, top_r full, inc val, finalists val
        n_screen, n_full, n_val = calls[0]["n_runs"], None, None
        K = PB["K"]
        inc_screen = calls[0]
        cand_screen = calls[1:1 + K]
        rest = calls[1 + K:]
        inc_full = rest[0]
        top_r = rest[1:1 + PB["racing"]["refine_top"]]
        rest2 = rest[1 + PB["racing"]["refine_top"]:]
        inc_val = rest2[0]
        fin_val = rest2[1:]
        assert all(c["n_runs"] == n_screen for c in cand_screen) and inc_val["prog"]["id"] == inc_screen["prog"]["id"]
        # Truth evaluation (independent salt), paired across arms of the same replicate & generation
        truth_tasks = C12.multi_suite(f"{TRUTH_SALT}|rep{rep}|g{g}", "val", PB["domains"], PB["budgets"], TRUTH_PER_STRATUM)
        C.evaluate = _orig_eval
        inc_prog = inc_screen["prog"]
        t_inc = _orig_eval(inc_prog, truth_tasks, TRUTH_SEEDS)
        truth_runs = t_inc["n_runs"]
        top_ids = [c["prog"]["id"] for c in top_r]
        fin = {c["prog"]["id"]: c for c in fin_val}
        gates = {gt["candidate"]: gt for gt in rec["gates"]}
        screen_vecs = {}
        cands = []
        for c in cand_screen:
            p = c["prog"]
            tv = _orig_eval(p, truth_tasks, TRUTH_SEEDS)
            truth_runs += tv["n_runs"]
            diffs = [b - a for a, b in zip(t_inc["scores"], tv["scores"])]
            cands.append({
                "id": p["id"], "origin": p.get("origin"), "op": p.get("_op"), "target": p.get("_target"),
                "pad": str(p.get("origin", "")).endswith(":pad"),
                "screen_mean": round(c["mean"], 6),
                "screen_identical_to_incumbent": c["scores"] == inc_screen["scores"],
                "screen_identical_to_earlier_candidate": c["scores"] in screen_vecs,
                "truth_identical_to_incumbent": [round(x, 12) for x in tv["scores"]] == [round(x, 12) for x in t_inc["scores"]],
                "refined": p["id"] in top_ids, "finalist": p["id"] in fin,
                "gate": gates.get(p["id"]),
                "truth_gain": round(sum(diffs) / len(diffs), 6),
                "functional_prims": sorted(C12.functional_primitives_used(p)) if hasattr(C12, "functional_primitives_used") else None,
            })
            screen_vecs.setdefault(c["scores"], p["id"])
        C.evaluate = _logged_eval
        out.append({
            "arm": arm, "rep": rep, "g": g, "replay_hash_match": match, "replay_oracle_runs": replay_runs,
            "recorded_compute_runs": rec["compute_runs"], "truth_oracle_runs": truth_runs,
            "retained": rec["retained"], "cycle": rec["cycle"], "clone_rejection_rate": rec["process_diag"]["clone_rejection_rate"],
            "weakness_key": rec["weakness"]["key"], "library_size": rec["library_size"],
            "inc_id": inc_prog["id"], "inc_truth_mean": round(t_inc["mean"], 6), "candidates": cands,
            "seconds": round(time.time() - t0, 1),
        })
    return out


if __name__ == "__main__":
    jobs = [(a, r) for r in REPS for a in PB["arms"]]
    with Pool(W) as pool, OUT.open("w") as f:
        for res in pool.imap_unordered(replay_lineage, jobs):
            for row in res:
                f.write(json.dumps(row, sort_keys=True) + "\n")
            f.flush()
            print(f"done {res[0]['arm']} rep{res[0]['rep']} hash_match={all(r['replay_hash_match'] for r in res)}", flush=True)
