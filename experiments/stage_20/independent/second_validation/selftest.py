"""Self-test on SYNTHETIC data only (no experimental content). usage: selftest.py STAGE19_DIR"""
import sys, json, hashlib, random, subprocess, tempfile, shutil; from pathlib import Path
sys.dont_write_bytecode = True; S = Path(sys.argv[1]); H = Path(__file__).resolve().parent; W = Path(tempfile.mkdtemp(dir=H, prefix="selftest.")); r = random.Random(5); C = json.loads((S/"prereg.json").read_text())
def led(p, recs):
    prev = "GENESIS"; o = []
    for x in recs: b = {"prev": prev, **x}; prev = hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest(); o.append(json.dumps({"hash": prev, "body": b}, sort_keys=True))
    p.write_text("\n".join(o)+"\n")
EXTRA = [("TUNED", "tuned"), ("DRIFT", "drift"), ("TRANS_SELF", None), ("TRANS_G0", "g0"), ("TRANS_MID", "mid"), ("NEXT_SELF", None), ("NEXT_MID", "mid"), ("NEXT_G0", "g0")]
def rest(rep): return [x for a, c in EXTRA for x in meta(a, rep, c or f"n{rep}")]+[x for a in C["mechanisms"] if rep < C["mechanism_replicates"] for x in meta(a, rep)]+[{"type": "final", "arm": "NONMETA", "rep": rep}]
def meta(arm, rep, ctl=None):
    out = []; new = f"n{rep}"
    for g in range(4):
        ad = 0 if g == 1 else None; tag = arm if g > 1 else ""
        out.append({"type": "hypothesis", "arm": arm, "rep": rep, "gen": g, "parent_sha256_16": ("mid" if arm.startswith("NEXT") else "g0") if g < 2 else new, "controller_sha256_16": ctl or ("g0" if g < 2 or arm not in ("SELF", *C["mechanisms"]) else new)}); out.append({"type": "metagen", "arm": arm, "rep": rep, "gen": g, "used": g*1500, "alloc": {"K": 5}, "hypothesis_weights": [1]*6, "gates": [{"cand": 0, "group": "gate"}], "adopted": ad, "candidates": [f"{tag}{g}" if g < 2 and rep < 0 else f"{tag}{g}r{rep}"]})
    return out+[{"type": "final", "arm": arm, "rep": rep, "used": 6000, "adopted": 1, "path": [[0, {"g": 0}]]+[[i*800, {"g": 1, "lib": [[1.0, ["mul", "m", ["sub", "r", ["mul", "p", "w"]]]], [1.0, ["add", ["mul", "m", 1.0], ["sqrt", ["div", ["log", ["add", "t", 0.0]], ["add", "p", 1.0]]]]]]}] for i in range(1, 9)]}]
L = []
for k in range(C["replicates"]): p = W/f"train_rep{k}.jsonl"; led(p, [{"type": "header"}]+meta("SELF", k)+meta("FROZEN", k)+rest(k)); L.append(p)
arms = sorted({q[x] for q in C["contrasts"] for x in "ab"}); eff = {a: r.gauss(0, .01) for a in arms}; eff["C"] = .06; rows = W/"rows.jsonl"; ra = {(a, k): r.gauss(0, .004) for a in arms for k in range(C["replicates"])}
with rows.open("w") as f:
    for s in C["strata"]:
        for i in range(C["families_per_stratum"]):
            n = f"{s}-{i}"; b = r.gauss(0, .02); f.write(json.dumps({"family": {"name": n, "cls": (1 if i % 2 else 2) if s == "T5_far" else 0}, "stratum": s})+"\n")
            for a in arms:
                fa = r.gauss(0, .01)
                for k in ([None] if a in C["shared_arms"] else range(C["mechanism_replicates"] if a[2:] in C["mechanisms"] else C["replicates"])):
                    for j in range(C["lineages_per_cell"]): f.write(json.dumps([a, k, n, j, round(b+eff[a]+fa+ra.get((a, k), 0)*(k is not None)+r.gauss(0, .02), 10), 1, {"D2": 2, "D4": 4, "D8": 8, "C": 1.1}.get(a, 1), 1, 1, [], "0"])+"\n")
led(W/"final.jsonl", [{"type": "header"}, {"type": "rows", "sha256": hashlib.sha256(rows.read_bytes()).hexdigest()}])
subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import analysis19 as a; a.BOOT = 100; a.main(sys.argv[2], sys.argv[3])", str(S), str(rows), str(W/"res.json")], check=True)
def v(rows=rows, L=L, res=W/"res.json", fl=W/"final.jsonl", out=None):
    p = subprocess.run([sys.executable, "-I", str(H/"verify_campaign.py"), str(S/"prereg.json"), str(rows), *map(str, L), "--results", str(res), "--ledger", str(fl), "--out", str(W/(out or f"o{next(NO)}.json"))], capture_output=True, text=True); return p.returncode, p.stdout+p.stderr
bad = 0; from concurrent.futures import ThreadPoolExecutor; import itertools; PO = ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 2); Q = []; NO = itertools.count()
def expect(name, job, want_fail, needle=""): Q.append((name, PO.submit(v, **job), want_fail, needle))
def judge(name, got, want_fail, needle):
    global bad; ok = (got[0] != 0) == want_fail and needle in got[1]; bad += not ok; print("ok  " if ok else "BAD ", name)
    if not ok: print(got[1][-1500:])
expect("clean synthetic campaign passes, contrasts agree with analysis19", dict(out="o_clean.json"), False)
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
q = W/"train_div.jsonl"; m = meta("SELF", 0); m[1]["candidates"] = ["different"]; led(q, [{"type": "header"}]+m+meta("FROZEN", 0)+rest(0)); expect("SELF/FROZEN divergence before adoption is caught", dict(L=[q]+L[1:]), True, "FAIL rep 0")
def bad_train(n, recs): z = W/f"train_{n}.jsonl"; led(z, recs); return dict(L=[z]+L[1:])
base = lambda: [{"type": "header"}]+meta("SELF", 0)+meta("FROZEN", 0)+rest(0)
m = base(); m[1], m[2] = m[2], m[1]; expect("reordered records, re-sealed, are caught", bad_train("order", m), True, "FAIL each cycle's hypothesis")
z = W/"train_swapline.jsonl"; q = L[0].read_text().splitlines(); q[1], q[2] = q[2], q[1]; z.write_text("\n".join(q)+"\n"); expect("reordered ledger lines are caught", dict(L=[z]+L[1:]), True, "FAIL ledger chain")
z = W/"train_cut.jsonl"; z.write_text(L[0].read_text()[:-400]); expect("truncated ledger is caught", dict(L=[z]+L[1:]), True, "FAIL ledger chain")
m = json.loads(json.dumps(base()).replace('r0"', 'r1"')); expect("replicate cloned under another label is caught", bad_train("clone", m), True, "FAIL no replicate is a copy")
k = next(NO); z = W/f"cut{k}.jsonl"; z.write_text(rows.read_text()[:-30]); expect("truncated rows file is caught", dict(rows=z), True, "FAIL every row parses")
sw = {"C": "E", "E": "C"}; expect("arms C and E swapped, re-sealed, are caught", alt([json.dumps([sw.get(x[0], x[0]), *x[1:]]) if isinstance(x := json.loads(l), list) else l for l in T]), True, "FAIL published contrasts")
expect("rows reordered only: accepted, order carries no information", alt([l for l in T if l[0] == "{"]+sorted(l for l in T if l[0] == "[")), False, "PASS published contrasts")
expect("missing replicate is caught", dict(L=L[1:]), True, "FAIL all training arms")
def ctl(arm, gen, val):
    m = base()
    for x in m:
        if x["type"] == "hypothesis" and x["arm"] == arm and x["gen"] >= gen: x["controller_sha256_16"] = val
    return m
expect("frozen arm secretly controlled by an evolved genome is caught", bad_train("fz1", ctl("FROZEN", 2, "n0")), True, "FAIL fixed-controller arms")
expect("frozen arm on a wrong but constant controller is caught", bad_train("fz2", ctl("FROZEN", 0, "tuned")), True, "FAIL all arms start")
expect("SELF not run by its own genome is caught", bad_train("sf", ctl("SELF", 2, "g0")), True, "FAIL SELF and its mechanism")
expect("transplant of a controller other than SELF's final one is caught", bad_train("tr", ctl("TRANS_SELF", 0, "tuned")), True, "FAIL the transplanted controller")
expect("missing drift control is caught", bad_train("nodrift", [x for x in base() if x.get("arm") != "DRIFT"]), True, "FAIL all training arms")
expect("missing mechanism arm is caught", bad_train("nomech", [x for x in base() if x.get("arm") != C["mechanisms"][0]]), True, "FAIL all training arms")
def start(a, h): z = base(); [x.update(parent_sha256_16=h) for x in z if x.get("arm") == a and x["type"] == "hypothesis" and x["gen"] < 2]; return z
expect("next-improver arm with another start genome is caught", bad_train("nx", start("NEXT_G0", "g0")), True, "FAIL next-improver arms")
expect("next-improver arm with the wrong controller is caught", bad_train("nxc", ctl("NEXT_SELF", 0, "tuned")), True, "FAIL")
expect("missing halfway transplant is caught", bad_train("nomid", [x for x in base() if x.get("arm") != "TRANS_MID"]), True, "FAIL all training arms")
expect("mechanism arm not run by its own genome is caught", bad_train("mc", ctl(C["mechanisms"][0], 2, "g0")), True, "FAIL SELF and its mechanism")
PO.shutdown(); mp = json.loads((W/"o_clean.json").read_text())["motif_provenance"][:2] if (W/"o_clean.json").exists() else None; print("synthetic motifs, real then padded copy:", [(x["distance"], x["behaviour"], x["quiet_behaviour"], x["counts"]) for x in mp]) if mp else None; bad += not (mp and mp[0]["counts"] and not mp[1]["counts"]); [judge(n, f.result(), w, k) for n, f, w, k in Q]; shutil.rmtree(W); print("selftest failures:", bad); sys.exit(bad > 0)
