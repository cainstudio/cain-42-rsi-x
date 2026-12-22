"""Self-test on SYNTHETIC data only (no experimental content). usage: selftest.py STAGE19_DIR"""
import sys, json, hashlib, random, subprocess, tempfile, shutil; from pathlib import Path
sys.dont_write_bytecode = True; S = Path(sys.argv[1]); H = Path(__file__).resolve().parent; W = Path(tempfile.mkdtemp(dir=H, prefix="selftest.")); r = random.Random(5); C = json.loads((S/"prereg.json").read_text())
def led(p, recs):
    prev = "GENESIS"; o = []
    for x in recs: b = {"prev": prev, **x}; prev = hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest(); o.append(json.dumps({"hash": prev, "body": b}, sort_keys=True))
    p.write_text("\n".join(o)+"\n")
def meta(arm, rep):
    out = []
    for g in range(4):
        ad = 0 if g == 1 else None; tag = arm if g > 1 else ""
        out.append({"type": "metagen", "arm": arm, "rep": rep, "gen": g, "used": g*1500, "alloc": {"K": 5}, "hypothesis_weights": [1]*6, "gates": [{"cand": 0, "group": "gate"}], "adopted": ad, "candidates": [tag+str(g)]})
    return out+[{"type": "final", "arm": arm, "rep": rep, "used": 6000, "adopted": 1, "path": [[0, {"g": 0}]]+[[i*800, {"g": 1}] for i in range(1, 9)]}]
L = []
for k in range(C["replicates"]): p = W/f"train_rep{k}.jsonl"; led(p, [{"type": "header"}]+meta("SELF", k)+meta("FROZEN", k)+[{"type": "final", "arm": "NONMETA", "rep": k}]); L.append(p)
arms = sorted({q[x] for q in C["contrasts"] for x in "ab"}); eff = {a: r.gauss(0, .01) for a in arms}; eff["C"] = .06; rows = W/"rows.jsonl"; ra = {(a, k): r.gauss(0, .004) for a in arms for k in range(C["replicates"])}
with rows.open("w") as f:
    for s in C["strata"]:
        for i in range(C["families_per_stratum"]):
            n = f"{s}-{i}"; b = r.gauss(0, .02); f.write(json.dumps({"family": {"name": n, "cls": (1 if i % 2 else 2) if s == "T5_far" else 0}, "stratum": s})+"\n")
            for a in arms:
                fa = r.gauss(0, .01)
                for k in ([None] if a in C["shared_arms"] else range(C["replicates"])):
                    for j in range(C["lineages_per_cell"]): f.write(json.dumps([a, k, n, j, round(b+eff[a]+fa+ra.get((a, k), 0)*(k is not None)+r.gauss(0, .02), 10), 1, 1, 1, 1, [], "0"])+"\n")
led(W/"final.jsonl", [{"type": "header"}, {"type": "rows", "sha256": hashlib.sha256(rows.read_bytes()).hexdigest()}])
subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import analysis19 as a; a.BOOT = 100; a.main(sys.argv[2], sys.argv[3])", str(S), str(rows), str(W/"res.json")], check=True)
def v(rows=rows, L=L, res=W/"res.json", fl=W/"final.jsonl"):
    p = subprocess.run([sys.executable, "-I", str(H/"verify_campaign.py"), str(S/"prereg.json"), str(rows), *map(str, L), "--results", str(res), "--ledger", str(fl), "--out", str(W/f"o{next(NO)}.json")], capture_output=True, text=True); return p.returncode, p.stdout+p.stderr
bad = 0; from concurrent.futures import ThreadPoolExecutor; import itertools; PO = ThreadPoolExecutor(2); Q = []; NO = itertools.count()
def expect(name, job, want_fail, needle=""): Q.append((name, PO.submit(v, **job), want_fail, needle))
def judge(name, got, want_fail, needle):
    global bad; ok = (got[0] != 0) == want_fail and needle in got[1]; bad += not ok; print("ok  " if ok else "BAD ", name)
    if not ok: print(got[1][-1500:])
expect("clean synthetic campaign passes, contrasts agree with analysis19", dict(), False)
T = rows.read_text().splitlines()
def alt(lines, seal=True):
    k = next(NO); p = W/f"alt{k}.jsonl"; p.write_text("\n".join(lines)+"\n"); led(W/f"alt{k}.final", [{"type": "header"}, {"type": "rows", "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}]); return dict(rows=p, fl=W/f"alt{k}.final") if seal else dict(rows=p)
i = next(i for i, l in enumerate(T) if l.startswith('["C"')); x = json.loads(T[i]); y = x[:]; y[4] += .001
expect("one edited gain is caught by the rows hash", alt(T[:i]+[json.dumps(y)]+T[i+1:], False), True, "FAIL final ledger")
expect("one edited gain, ledger re-sealed, is caught by recalculation", alt(T[:i]+[json.dumps(y)]+T[i+1:]), True, "FAIL published contrasts")
expect("deleted row is caught", alt(T[:i]+T[i+1:]), True, "FAIL every registered cell")
expect("duplicated row is caught", alt(T+[T[i]]), True, "FAIL no duplicate")
Z = json.loads((W/"res.json").read_text()); n = next(k for k, z in Z["contrasts"].items() if "verdict" in z); Z["contrasts"][n]["verdict"] = "SUPPORTED" if Z["contrasts"][n]["verdict"] != "SUPPORTED" else "NOT SUPPORTED"; (W/"res2.json").write_text(json.dumps(Z)); expect(f"flipped verdict on {n} is caught", dict(res=W/"res2.json"), True, "FAIL published contrasts")
t = L[0].read_text(); q = W/"train_bad.jsonl"; q.write_text(t.replace('"adopted": 0', '"adopted": 1', 1)); expect("edited training ledger is caught", dict(L=[q]+L[1:]), True, "FAIL ledger chain")
q = W/"train_div.jsonl"; m = meta("SELF", 0); m[0]["candidates"] = ["different"]; led(q, [{"type": "header"}]+m+meta("FROZEN", 0)+[{"type": "final", "arm": "NONMETA", "rep": 0}]); expect("SELF/FROZEN divergence before adoption is caught", dict(L=[q]+L[1:]), True, "FAIL rep 0")
expect("missing replicate is caught", dict(L=L[1:]), True, "FAIL all training arms")
[judge(n, f.result(), w, k) for n, f, w, k in Q]; shutil.rmtree(W); print("selftest failures:", bad); sys.exit(bad > 0)
