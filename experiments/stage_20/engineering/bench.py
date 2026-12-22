"""Historical vs current engine, identical workloads, interleaved repeated trials after a discarded warm-up. Run alone.
A 'fixed': the same 60 programs x 12 families x 100 runs scored by every version (same work requested everywhere).
B 'lineage': 24 full G0 lineages (v4+ do bit-identical work; v0-v3 follow different search paths, so only runs/ops-normalised time is comparable)."""
import ctypes as ct, json, resource, statistics as st, subprocess, sys, time; from pathlib import Path
S = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(S / "src")); import lib19 as X, families19 as F
OUT = Path(sys.argv[1]); B = OUT / "bin"; B.mkdir(parents=True, exist_ok=True); V = {}; TH = 4
for v in ("v1", "v3", "v4", "v5", "v6", "v7"):
    p = S / ("src/rsi19.c" if v == "v7" else f"engineering/engine_history/{v}.c"); subprocess.run(["gcc", *X.CFLAGS, str(p), "-o", f"{B}/b_{v}.so", "-lm", "-lpthread"], check=True); V[v] = ct.CDLL(f"{B}/b_{v}.so"); V[v].truth_score.restype = ct.c_double; V[v].truth_score.argtypes = X.L.truth_score.argtypes
D = F.dev_families(); g = X.genome({"p_const": .3}); P = []
for i in range(60):
    p = X.Prog(); X.L.random_expr(ct.byref(g), 9000 + i, 1 + i % 15, ct.byref(p.S)); p.F = X.to_expr("m"); P.append(p)
J = (X.Job * 24)(); G = (X.Genome * 1)(X.genome())
for i in range(24): J[i].fam = D[i]; J[i].seed = X.h64("bench", i); J[i].budget = 13184; J[i].truth_n = 200
def fixed(v):
    o = ct.c_double(0)
    for i, p in enumerate(P): V[v].truth_score(ct.byref(D[i % 12]), i, 100, ct.byref(p), ct.byref(o))
    return 6000, o.value
def lineage(v):
    R = (X.Result * 24)()
    if v == "v7": V[v].run_batch(G, 1, J, None, 0, R, 24, TH)
    else: V[v].run_batch(G, J, None, R, 24, TH)
    return sum(r.runs for r in R) + 24 * 200, sum(r.ops + r.truth_ops for r in R)
def cpu(): r = resource.getrusage(resource.RUSAGE_SELF); return r.ru_utime + r.ru_stime
out = {}
for nm, fn, reps in (("fixed", fixed, 25), ("lineage", lineage, 11)):
    rec = {v: [] for v in V}
    for k in range(reps + 1):
        for v in list(V)[k % 6:] + list(V)[:k % 6]:
            if nm == "lineage" and v == "v1" and k > 5: continue
            c = cpu(); t = time.perf_counter(); runs, ops = fn(v); rec[v].append((time.perf_counter() - t, cpu() - c, runs, ops)) if k else None
    for v, r in rec.items():
        w = sorted(x[0] / x[2] * 1e6 for x in r); c = [x[1] / x[2] * 1e6 for x in r]
        out[f"{nm}/{v}"] = d = dict(trials=len(w), runs=r[0][2], nominal_ops=r[0][3], wall_us_per_run_median=round(st.median(w), 3), p95=round(w[min(len(w) - 1, int(.95 * len(w)))], 3), cv=round(st.stdev(w) / st.mean(w), 3), cpu_us_per_run_median=round(st.median(c), 3)); print(nm, v, d, flush=True)
out["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024; out["threads_lineage"] = TH; out["cflags"] = X.CFLAGS; (OUT / "BENCHMARK.json").write_text(json.dumps(out, indent=1))
