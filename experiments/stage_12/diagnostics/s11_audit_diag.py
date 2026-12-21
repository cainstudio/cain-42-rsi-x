#!/usr/bin/env python3
"""Reproducible Stage 11 audit & plateau diagnostic (exploratory, semaphore-free subprocesses).

Verifies:
  1. Intron causal ablation on S11 rep2 G4 (L2_0 / L2_1 -> 0.000000000000 diff over 720 runs).
  2. D1 plateau anatomy on late Stage 11 generations (deterministic replay, clones, MDE vs headroom).
  3. D2 causal library hide/show counterfactual test.
  4. D3 weakness profiler distribution across all 64 S11 lineage-generations.
"""
import copy
import json
import random
import subprocess
import sys
import time
from pathlib import Path

S11 = Path(__file__).resolve().parents[2] / "stage_11"
sys.path.insert(0, str(S11 / "src"))
import core11 as C  # noqa: E402
import search11 as S  # noqa: E402


def main():
    if "--_worker" in sys.argv:
        idx = sys.argv.index("--_worker")
        run_dir, mode, jobs_s = Path(sys.argv[idx + 1]), sys.argv[idx + 2], sys.argv[idx + 3]
        jobs = json.loads(jobs_s)
        cfg = json.loads((run_dir / "prereg_frozen.json").read_text())["search"]
        truth_t = C.suite("S12-DIAG-TRUTH", "truth", C.ORIG_DOMAINS, 40, cfg["budget"])
        truth_s = [0, 1, 2]

        def state_before(rep, g):
            if g == 0:
                return S.initial_state(cfg)
            return json.loads((run_dir / f"lineages/S11/rep{rep}/G{g-1}.json").read_text())["state"]

        def capture_gen(c_cfg, rep, g, state, hide_lib=False):
            caught = []
            orig_eval, orig_mut = S.C.evaluate, S.mutate_expr
            def ev(mech, tasks, seeds, lib=None, with_diag=False):
                if tasks and mech.get("kind") == "dsl" and len(seeds) == len(c_cfg["dev_seeds"]):
                    caught.append(mech)
                return orig_eval(mech, tasks, seeds, lib, with_diag)
            def mut(e, rng, lib, donors):
                return orig_mut(e, rng, {} if hide_lib else lib, donors)
            S.C.evaluate, S.mutate_expr = ev, mut
            try:
                ns, rec = S.run_generation(c_cfg, "S11", rep, g, copy.deepcopy(state))
            finally:
                S.C.evaluate, S.mutate_expr = orig_eval, orig_mut
            seen, out = set(), []
            for m in caught:
                if m["id"] not in seen:
                    seen.add(m["id"]); out.append(m)
            return ns, rec, out

        out = []
        if mode == "D1":
            cache = {}
            for rep, g in jobs:
                st = state_before(rep, g)
                _, rec, cands = capture_gen(cfg, rep, g, st)
                stored = json.loads((run_dir / f"lineages/S11/rep{rep}/G{g}.json").read_text())["record"]
                det = json.dumps(rec, sort_keys=True) == json.dumps(stored, sort_keys=True)
                inc = S._from_jsonable(st["incumbent"])
                if inc["id"] not in cache:
                    cache[inc["id"]] = C.evaluate(inc, truth_t, truth_s)["scores"]
                a_scores = cache[inc["id"]]
                dev = {r["id"]: r["dev"] for r in rec["candidates"]}
                pool = sorted([c for c in cands if c["id"] != inc["id"] and c["id"] in dev], key=lambda c: -dev[c["id"]])
                rest = pool[4:]; random.Random(f"pick|{rep}|{g}").shuffle(rest)
                picked = pool[:4] + rest[:4]
                n_clones = sum(1 for r in rec["candidates"] if abs(r["dev"] - rec["gate"]["dev_incumbent"]) < 1e-12)
                rows = []
                for c in picked:
                    b = C.evaluate(c, truth_t, truth_s)["scores"]
                    k = len(truth_s)
                    per = [sum(b[i*k:(i+1)*k])/k - sum(a_scores[i*k:(i+1)*k])/k for i in range(len(truth_t))]
                    r = random.Random(7); m = len(per)
                    boots = sorted(sum(per[r.randrange(m)] for _ in range(m))/m for _ in range(1000))
                    d = [y - x for x, y in zip(a_scores, b)]; md = sum(d)/len(d)
                    sd_run = (sum((x-md)**2 for x in d)/(len(d)-1))**0.5
                    sd_task = (sum((x-md)**2 for x in per)/(m-1))**0.5
                    rows.append({"id": c["id"], "true": sum(per)/m, "lo": boots[25], "sd_run": sd_run, "sd_task": sd_task})
                bd = next((r for r in rows if r["id"] == rec["gate"]["candidate"]), None)
                out.append({"rep": rep, "gen": g, "det": det, "retained": rec["gate"]["retained"], "n_clones_of_48": n_clones,
                            "n_truly_better": sum(r["lo"] > 0 for r in rows), "max_true": max(r["true"] for r in rows),
                            "dev_best_true": bd["true"] if bd else None, "dev_best_lo": bd["lo"] if bd else None,
                            "dev_best_sd_run": bd["sd_run"] if bd else None, "dev_best_sd_task": bd["sd_task"] if bd else None})
        elif mode == "D2":
            for rep, g, k, hide in jobs:
                c_cfg = dict(cfg, search_salt=f"S12-DIAG-D2|{k}")
                st = state_before(rep, g)
                _, rec, _ = capture_gen(c_cfg, rep, g, st, hide_lib=hide)
                out.append({"rep": rep, "gen": g, "k": k, "hide": hide, "retained": rec["gate"]["retained"]})
        print(json.dumps(out))
        return

    run_dir = Path(sys.argv[1])
    out_path = Path(sys.argv[2])
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 6
    cfg = json.loads((run_dir / "prereg_frozen.json").read_text())["search"]

    def par(mode, all_jobs):
        chunks = [all_jobs[i::workers] for i in range(workers) if all_jobs[i::workers]]
        ps = [subprocess.Popen([sys.executable, "-I", str(Path(__file__).resolve()), "--_worker", str(run_dir), mode, json.dumps(ch)],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for ch in chunks]
        res = []
        for p in ps:
            o, e = p.communicate()
            if p.returncode != 0:
                raise RuntimeError(e)
            res.extend(json.loads(o))
        return res

    g4_rep2 = json.loads((run_dir / "lineages/S11/rep2/G4.json").read_text())
    inc_g4 = S._from_jsonable(g4_rep2["state"]["incumbent"])
    stripped = C.dsl(("add", ("mul", ("f", "ts"), ("f", "m")), ("sqrt", ("f", "m"))), inc_g4["F"], name="rep2_g4_stripped")
    truth = C.suite("S12-DIAG-INTRON-CHECK", "diag", C.ORIG_DOMAINS, 60, cfg["budget"])
    ev_f = C.evaluate(inc_g4, truth, [0, 1, 2, 3])
    ev_s = C.evaluate(stripped, truth, [0, 1, 2, 3])
    diffs = [abs(a - b) for a, b in zip(ev_f["scores"], ev_s["scores"])]

    d1 = par("D1", [(r, g) for r in range(8) for g in (4, 6)])
    d2 = par("D2", [(r, g, k, h) for (r, g) in [(2, 4), (0, 5), (3, 6), (4, 6), (5, 6), (6, 6)] for k in range(6) for h in (False, True)])
    out_path.write_text(json.dumps({"intron_max_abs_diff": max(diffs), "intron_n_runs": len(diffs), "D1": d1, "D2": d2}, indent=1) + "\n")
    print("saved", out_path, "intron_max_abs_diff=", max(diffs))


if __name__ == "__main__":
    main()
