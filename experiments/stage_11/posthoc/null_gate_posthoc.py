#!/usr/bin/env python3
"""POST-HOC (not preregistered): gate false-retain rate under a valid null.
The preregistered H6 null (random tie-breaking twin) turned out not to be a null: random tie-breaking
explores more (8.0 vs 6.6 distinct arms) and is better (+0.007 on 1800 runs).
Valid null used here: the SAME program (greedy, and S11 rep2's final program) on the SAME validation tasks with the
arm labels randomly permuted per task. Arm qualities are exchangeable in the task generator, so expected
quality is equal by construction; realizations differ.
Gates measured: the preregistered run-level paired bootstrap, and a task-clustered bootstrap.
  python3 -I null_gate_posthoc.py RUN_DIR OUT.json"""
import copy, json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))
import core11 as C, search11 as S

run, out = Path(sys.argv[1]), Path(sys.argv[2])
P = json.loads((run / "prereg_frozen.json").read_text()); s = P["search"]
progs = {"greedy": C.SEED_PROGRAMS["greedy"],
         "S11_rep2_final": S._from_jsonable(json.loads((run / "lineages/S11/rep2/FINAL.json").read_text())["incumbent"])}

def permuted(task, k):
    t = copy.copy(task); r = random.Random(C._seed_int("perm", task.uid, k))
    idx = list(range(task.n)); r.shuffle(idx); t.qualities = [task.qualities[i] for i in idx]
    return t

def cluster_lb(diff_by_task, alpha, n_boot, seed):
    r = random.Random(seed); keys = list(diff_by_task); m = len(keys)
    means = []
    for _ in range(n_boot):
        xs = [x for _ in range(m) for x in diff_by_task[keys[r.randrange(m)]]]
        means.append(sum(xs) / len(xs))
    means.sort(); return means[int(alpha * n_boot)]

res = {}
N = 200
for name, prog in progs.items():
    run_level = clus = 0
    for k in range(N):
        val = C.suite(f"S11-POSTHOC-NULL|{name}|{k}", "val", C.ORIG_DOMAINS, s["val_per_domain"], s["budget"])
        perm = [permuted(t, k) for t in val]
        a = C.evaluate(prog, val, s["val_seeds"]); b = C.evaluate(prog, perm, s["val_seeds"])
        d = [y - x for x, y in zip(a["scores"], b["scores"])]
        run_level += S.paired_lower_bound(d, s["alpha"], s["n_boot"], C._seed_int("ph", name, k)) > 0
        nseed = len(s["val_seeds"]); byt = {i: d[i * nseed:(i + 1) * nseed] for i in range(len(val))}
        clus += cluster_lb(byt, s["alpha"], s["n_boot"], C._seed_int("phc", name, k)) > 0
    res[name] = {"n_null_pairs": N, "run_level_bootstrap_false_retains": run_level, "rate": run_level / N,
                 "task_clustered_bootstrap_false_retains": clus, "clustered_rate": clus / N, "nominal_alpha": s["alpha"]}
    print(name, res[name], flush=True)
Path(out).write_text(json.dumps({"posthoc": True, "results": res}, indent=1) + "\n")
