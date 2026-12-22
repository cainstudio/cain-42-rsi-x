"""Re-score final programs from raw rows with the blind scorer. Stdlib only; imports nothing from the campaign.
usage: score_rows.py ROWS.jsonl OUT.json [N_SAMPLE|all] [PROCS]    (needs ./scorer; see scorer.c for the build line)"""
import json, subprocess, sys, hashlib, time; from pathlib import Path
H = Path(__file__).resolve().parent; OP = ["sqrt", "log", "neg", "inv", "add", "sub", "mul", "div", "min", "max", "ifpos"]; SL = ["m", "p", "w", "t", "r", "B", "n", "u", "sd", "ts"]
START = [("m", "m"), (["add", "m", ["sqrt", ["div", ["log", "t"], ["add", "p", 1.0]]]], "m")]
def post(t):
    if isinstance(t, str): return [f"s{SL.index(t)}"]
    if isinstance(t, (int, float)): return [f"c{float(t)!r}"]
    return [x for a in t[1:] for x in post(a)]+[f"o{OP.index(t[0])}"]
def job(f, seed, S, F, n=2000):
    a, b = post(S), post(F); return " ".join([*(str(f[k]) for k in ("cls", "n", "B", "nbest", "nmed", "rtype", "obj", "id")), *(repr(float(f[k])) for k in ("lo0", "lo1", "b0", "b1", "m0", "m1", "noise", "scale")), str(seed), str(n), str(len(a)), *a, str(len(b)), *b])
def score(jobs, procs=1):
    P = [subprocess.Popen([str(H/"scorer")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) for _ in range(procs)]; import threading; out = [None]*procs
    def go(i): out[i] = P[i].communicate("\n".join(jobs[i::procs])+"\n")[0].split()
    T = [threading.Thread(target=go, args=(i,)) for i in range(procs)]; [t.start() for t in T]; [t.join() for t in T]; r = [None]*len(jobs)
    for i in range(procs): assert P[i].returncode == 0 and len(out[i]) == len(jobs[i::procs]), "scorer failed"; r[i::procs] = map(float, out[i])
    return r
def main():
    fam, rows = {}, []; raw = Path(sys.argv[1]).read_bytes()
    for l in raw.decode().splitlines():
        r = json.loads(l)
        if isinstance(r, dict): fam[r["family"]["name"]] = r["family"]
        else: rows.append(r)
    ns = sys.argv[3] if len(sys.argv) > 3 else "all"; pick = rows if ns == "all" else sorted(rows, key=lambda r: hashlib.sha256(json.dumps(["blind", *r[:4]]).encode()).digest())[:int(ns)]; t = time.time()
    seeds = {(r[2], r[3], r[0] == "AA"): r[10] for r in rows}; share = sum(seeds[r[2], r[3], r[0] == "AA"] != r[10] for r in rows)
    U = {}      # identical (family, seed, program) jobs are scored once
    for r in pick:
        for p in (tuple(map(json.dumps, r[9])), tuple(map(json.dumps, START[r[3] % 2]))): U.setdefault((r[2], r[10], p), len(U))
    v = score([job(fam[f], s, *map(json.loads, p)) for f, s, p in U], int(sys.argv[4]) if len(sys.argv) > 4 else 2); bad = []; worst = 0.
    for r in pick:
        g = v[U[r[2], r[10], tuple(map(json.dumps, r[9]))]]-v[U[r[2], r[10], tuple(map(json.dumps, START[r[3] % 2]))]]; d = abs(round(g, 10)-r[4]); worst = max(worst, d)
        if d > 1.5e-10: bad.append([*r[:5], g])
    o = {"rows_sha256": hashlib.sha256(raw).hexdigest(), "rows_total": len(rows), "rows_checked": len(pick), "distinct_scorings": len(U), "mismatches": len(bad), "max_abs_difference": worst, "rows_breaking_shared_seed_design": share, "examples": bad[:20], "seconds": round(time.time()-t, 1)}
    Path(sys.argv[2]).write_text(json.dumps(o, indent=1)); print(json.dumps(o)); sys.exit(bool(bad or share))
if __name__ == "__main__": main()
