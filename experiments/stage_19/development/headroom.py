"""Development check: how far is a G0 lineage's final solver from the best solvers known on the development families? usage: headroom.py OUT N"""
import json, sys; from pathlib import Path; S = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(S), str(S / "src")]
import lib19 as X; from lib19 import h64; from families19 import dev_families; from meta19 import LB; from concurrent.futures import ThreadPoolExecutor
F = dev_families(); N = int(sys.argv[2]); G = X.genome(); o = {}
for b in (1, 4, 16):
    n = max(48, N // b); R = X.run([G], [(F[i % len(F)], h64("headroom", i), LB * b, 2000, i // len(F) % 2, 0, 0) for i in range(n)]); fin = sum(r.final_truth for r in R) / n; st_ = sum(r.start_truth for r in R) / n; o[f"G0 x{b} compute"] = fin; print(f"G0 lineage, {b:2d}x compute: start {st_:.4f} final {fin:.4f} gain {fin-st_:+.4f} (n {n})", flush=True)
Q = {"m": ("m", "m"), "UCB": (["add", "m", ["sqrt", ["div", ["log", "t"], ["add", "p", 1.0]]]], "m")}
for r in (0, 1):
    for l in open(f"/root/stage19/work/pilot2/pilot_rep{r}.jsonl"):
        b = json.loads(l)["body"]
        if b["type"] == "final" and b["arm"] == "NONMETA": Q[f"NONMETA {r}"] = tuple(b["solver"])
ex = ThreadPoolExecutor(X.os.cpu_count())
for k, (s, f) in Q.items(): p = X.prog(s, f); v = list(ex.map(lambda z: X.truth(z, h64("headroom-truth", z.name), 8000, p), F)); o[k] = sum(v) / len(v); print(f"fixed solver {k:10s} mean over dev families {o[k]:.4f}", X.show(s), flush=True)
json.dump(o, open(sys.argv[1], "w"), indent=1)
