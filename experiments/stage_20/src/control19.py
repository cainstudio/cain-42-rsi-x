"""Arm B: spend the SAME total compute as one meta-lineage on ordinary (first-order) search with the unmodified improver G0,
then keep the single best general-purpose solver by successive halving over the development families."""
import ctypes as ct, json, os, lib19 as X; from concurrent.futures import ThreadPoolExecutor
from lib19 import h64
from meta19 import LB, TRUTH_DEV
def nonmeta(rep, T, fams, led, salt, search_share=0.7):
    G0 = X.genome(); total = T * (LB + TRUTH_DEV); n = int(T * search_share); led.reserve(total)
    R = X.run([G0], [(fams[i % len(fams)], h64(salt, "B", rep, i), LB, TRUTH_DEV, i // len(fams) % 2, 0, 0) for i in range(n)])
    P = {json.dumps(X.prog_json(r.final)): X.Prog.from_buffer_copy(r.final) for r in R}; pool = sorted(P); left = total - n * (LB + TRUTH_DEV); rounds = 6; score = {k: 0.0 for k in pool}; seen = 0; hist = []
    ex = ThreadPoolExecutor(int(os.environ.get("STAGE19_THREADS", os.cpu_count())))
    for q in range(rounds):
        per = max(1, int(left / (rounds - q) / (len(pool) * len(fams))))
        sc = list(ex.map(lambda z: X.truth(z[1], h64(salt, "Bval", rep, q, z[1].name), per, P[z[0]]), [(k, f) for k in pool for f in fams]))          # threads only; summed in the same order as a serial loop
        for i, k in enumerate(pool): score[k] = (score[k] * seen + sum(sc[i * len(fams):(i + 1) * len(fams)]) / len(fams) * per) / (seen + per)
        left -= per * len(pool) * len(fams); seen += per; hist.append([len(pool), per]); pool = sorted(pool, key=lambda k: -score[k])[:max(1, len(pool) // 4)]
    out = {"arm": "NONMETA", "rep": rep, "T": T, "runs_reserved": total, "solver": json.loads(pool[0]), "dev_score": score[pool[0]], "halving": hist, "lineages": n}
    led.write({"type": "final", **out}); return out
