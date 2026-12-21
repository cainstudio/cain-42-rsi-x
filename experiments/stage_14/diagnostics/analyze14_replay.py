#!/usr/bin/env python3
"""Stage 14 diagnostic D14-R analysis (EXPLORATORY). Reads replay JSONL files from replay14_diag.py.
Usage: python3 -I analyze14_replay.py OUT_JSON REPLAY.jsonl [REPLAY2.jsonl ...]
Competing explanations for the post-first-cycle retention collapse, and the statistic that discriminates them:
  E1 exhaustion        : after a retain, fewer candidates with a real (truth-suite) gain exist among the K proposed.
  E2 gate power        : real-gain candidates still exist and reach the gate, but the gate rejects them (low recall).
  E3 search ranking    : real-gain candidates exist but screen/refine ranking fails to promote them to the gate.
  E4 false early retains: early retains are partly false positives, inflating the 'before' rate (precision by phase).
  E5 distribution shift: the candidate generator itself changes (op mix, duplicates, pads) after a retain.
Truth gains are noisy (400 paired runs per program); comparisons are between phases under identical noise."""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

OUT = Path(sys.argv[1]); rows = []
for p in sys.argv[2:]:
    rows += [json.loads(l) for l in open(p)]
lin = defaultdict(dict)
for r in rows:
    lin[(r["arm"], r["rep"])][r["g"]] = r
reps = sorted({k[1] for k in lin}); arms = sorted({k[0] for k in lin})
complete = all(len(v) == 8 for v in lin.values())
res = {"exploratory": True, "replicates_included": reps, "lineages": len(lin), "generations": len(rows), "all_lineages_complete": complete,
       "replay_hash_mismatches": [f"{r['arm']}|rep{r['rep']}|G{r['g']}" for r in rows if not r["replay_hash_match"]],
       "replay_runs_equal_recorded": all(r["replay_oracle_runs"] == r["recorded_compute_runs"] for r in rows),
       "diagnostic_oracle_runs": {"replay": sum(r["replay_oracle_runs"] for r in rows), "truth": sum(r["truth_oracle_runs"] for r in rows)}}
DELTAS = [0.0, 0.01, 0.02, 0.03]


def phase_of(prior):
    return "before_first_retain" if prior == 0 else "after_first_retain"


S = defaultdict(lambda: defaultdict(list))
for (a, rep), gens in lin.items():
    prior = 0
    for g in range(8):
        r = gens.get(g)
        if r is None:
            break
        ph = phase_of(prior)
        cs = r["candidates"]; tg = [c["truth_gain"] for c in cs]
        fin = [c for c in cs if c["finalist"]]; ref = [c for c in cs if c["refined"]]
        for key in (ph, f"{a}|{ph}"):
            s = S[key]
            s["retained"].append(r["retained"])
            s["max_truth_gain"].append(max(tg))
            s["mean_truth_gain"].append(sum(tg) / len(tg))
            for d in DELTAS:
                s[f"n_cands_gain_gt_{d}"].append(sum(1 for x in tg if x > d))
                s[f"any_cand_gain_gt_{d}"].append(any(x > d for x in tg))
                good = [c for c in cs if c["truth_gain"] > d]
                if good:
                    s[f"given_any_gt_{d}:best_good_refined"].append(any(c["refined"] for c in good))
                    s[f"given_any_gt_{d}:best_good_finalist"].append(any(c["finalist"] for c in good))
                    s[f"given_any_gt_{d}:retained"].append(r["retained"])
                    rc = [c for c in cs if c["gate"] and c["gate"]["retained"]]
                    s[f"given_any_gt_{d}:retained_a_good_one"].append(bool(rc) and rc[0]["truth_gain"] > d)
            for c in fin:
                s["finalist_truth_gain"].append(c["truth_gain"])
                s["finalist_val_diff"].append(c["gate"]["val_mean_task_diff"] if c["gate"] else None)
                if c["truth_gain"] > 0.02:
                    s["recall_finalists_truth_gt_0.02"].append(bool(c["gate"] and c["gate"]["retained"]))
            for c in cs:
                if c["gate"] and c["gate"]["retained"]:
                    s["precision_retained_truth_gt_0"].append(c["truth_gain"] > 0)
                    s["retained_truth_gain"].append(c["truth_gain"])
            if not any(x > 0 for x in tg):
                s["null_like_gen_retained"].append(r["retained"])   # no candidate has positive truth gain
            s["dup_screen_vs_incumbent"].append(sum(c["screen_identical_to_incumbent"] for c in cs))
            s["dup_screen_vs_earlier"].append(sum(c["screen_identical_to_earlier_candidate"] for c in cs))
            s["truth_identical_to_incumbent"].append(sum(c["truth_identical_to_incumbent"] for c in cs))
            s["pads"].append(sum(c["pad"] for c in cs))
            s["libop_share"].append(sum(1 for c in cs if c["op"] in ("libleaf", "compose")) / len(cs))
            s["clone_rejection_rate"].append(r["clone_rejection_rate"])
            # Oracle runs spent on candidates behaviourally identical (on the screen tasks) to the incumbent or an earlier candidate
            waste = 0
            for c in cs:
                if c["screen_identical_to_incumbent"] or c["screen_identical_to_earlier_candidate"]:
                    waste += 24 + (64 if c["refined"] else 0) + (200 if c["finalist"] else 0)
            s["oracle_runs_on_screen_duplicates"].append(waste)
            s["gen_index"].append(g)
        if r["retained"]:
            prior += 1


def summ(v):
    v = [x for x in v if x is not None]
    if not v:
        return None
    if isinstance(v[0], bool):
        return {"rate": round(sum(v) / len(v), 4), "n": len(v)}
    v2 = sorted(v)
    return {"mean": round(sum(v) / len(v), 5), "median": v2[len(v2) // 2], "n": len(v)}


res["by_phase"] = {k: {m: summ(x) for m, x in s.items() if m != "gen_index"} for k, s in sorted(S.items()) if "|" not in k}
res["by_arm_phase"] = {k: {m: summ(S[k][m]) for m in ("retained", "max_truth_gain", "any_cand_gain_gt_0.02", "precision_retained_truth_gt_0", "libop_share", "clone_rejection_rate")} for k in sorted(S) if "|" in k}

# Within-generation-index association between clone rate and search quality (controls for the G0 confound)
assoc = []
for ph in ("before_first_retain", "after_first_retain"):
    s = S[ph]
    for g in range(8):
        idx = [i for i, gi in enumerate(s["gen_index"]) if gi == g]
        if len(idx) < 10:
            continue
        x = [s["clone_rejection_rate"][i] for i in idx]; y = [s["max_truth_gain"][i] for i in idx]
        mx, my = sum(x) / len(x), sum(y) / len(y)
        sxy = sum((a - mx) * (b - my) for a, b in zip(x, y)); sxx = sum((a - mx) ** 2 for a in x); syy = sum((b - my) ** 2 for b in y)
        assoc.append({"phase": ph, "g": g, "n": len(idx), "corr_clone_rate_vs_max_truth_gain": round(sxy / (sxx * syy) ** 0.5, 3) if sxx and syy else None})
res["clone_rate_vs_search_quality_within_generation"] = assoc

# Noise check: agreement between gate validation diff and truth gain for finalists
fv = [(c["gate"]["val_mean_task_diff"], c["truth_gain"]) for r in rows for c in r["candidates"] if c["finalist"] and c["gate"]]
mx = sum(a for a, _ in fv) / len(fv); my = sum(b for _, b in fv) / len(fv)
cor = sum((a - mx) * (b - my) for a, b in fv) / (sum((a - mx) ** 2 for a, _ in fv) * sum((b - my) ** 2 for _, b in fv)) ** 0.5
res["finalist_val_vs_truth_corr"] = {"n": len(fv), "corr": round(cor, 3)}
OUT.write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
print(json.dumps({k: res[k] for k in ("replicates_included", "generations", "replay_hash_mismatches", "replay_runs_equal_recorded", "diagnostic_oracle_runs", "finalist_val_vs_truth_corr")}, indent=1))
for ph, d in res["by_phase"].items():
    print("==", ph, json.dumps({m: d[m] for m in ("retained", "max_truth_gain", "mean_truth_gain", "any_cand_gain_gt_0.02", "n_cands_gain_gt_0.02", "given_any_gt_0.02:best_good_refined", "given_any_gt_0.02:best_good_finalist", "given_any_gt_0.02:retained_a_good_one", "recall_finalists_truth_gt_0.02", "precision_retained_truth_gt_0", "null_like_gen_retained", "dup_screen_vs_incumbent", "dup_screen_vs_earlier", "truth_identical_to_incumbent", "pads", "libop_share", "oracle_runs_on_screen_duplicates") if m in d}))
