"""End-to-end tests of loading, cell handling, contrast definitions and verdicts on synthetic campaigns with known truth."""
import hashlib, json, random, subprocess, sys, tempfile; from pathlib import Path
R0 = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R0)); import analysis19 as A
A.BOOT = 50; C = A.C; bad = n = 0; T = Path(tempfile.mkdtemp()); K = C["families_per_stratum"]
def ck(nm, ok):
    global bad, n; n += 1; bad += not ok; print("ok  " if ok else "FAIL", nm)
REP = [f"S{i}" for i in range(1, 8)] + ["C", "E", "E4", "B", "CB", "PLACEBO", "FT", "FD", "TS", "T0", "TM", "Cx4", "Ex4", "C-scrambled", "Conly-library"] + ["C-" + g for g in ("proposal", "vocab", "alloc", "gate", "rule", "library")]
MEC = ["M-" + k for k in C["mechanisms"]]; REP += MEC
def campaign(seed, eff, sr=.004, sf=.008, se=.012, far=1):
    r = random.Random(seed); L = []; reps = range(C["replicates"]); ar = {(a, q): r.gauss(0, sr) for a in REP for q in reps}
    for s in C["strata"]:
        for i in range(K):
            f = f"{s}-{i}"; L.append({"family": {"name": f, "cls": (1 if i % 2 else 2) if s == C["strata"][4] else 0}, "stratum": s}); b = .035 + r.gauss(0, .02); af = {a: r.gauss(0, sf) for a in REP + C["shared_arms"]}; nj = [r.gauss(0, se) for _ in range(C["lineages_per_cell"])]
            for a in C["shared_arms"] + REP:
                for q in ([None] if a in C["shared_arms"] else range(C["mechanism_replicates"]) if a in MEC else reps):
                    for j in range(C["lineages_per_cell"]): L.append([a, q, f, j, b + (0 if a == "A" else af[a]) + ar.get((a, q), 0) + eff.get(a, 0) + nj[j] + r.gauss(0, se), 13000., 1e6, 1, 8, ["m", "m"], "1"])
    return L
def write(L, nm="x"): p = T / f"{nm}.jsonl"; p.write_text("\n".join(map(json.dumps, L)) + "\n"); return str(p)
L = campaign(1, {"C": .02}); p = write(L); res, dec, _, _ = A.main(p, str(T / "r.json"))
ck("known +0.02 effect: P1 supported, estimate within 0.01", dec["P1"] == "SUPPORTED" and abs(res["P1"]["diff"] - .02) < .01); ck("sample sizes are clusters, not lineages", (res["P1"]["n_rep"], res["P1"]["n_fam"]) == (C["replicates"], 3 * K) and res["MECH noCross"]["n_rep"] == C["mechanism_replicates"])
ck("independent recalculation agrees on the synthetic campaign", subprocess.run([sys.executable, str(R0 / "independent/recalc19.py"), p, str(T / "r.json"), "0"], capture_output=True).returncode == 0)
q = json.loads((T / "r.json").read_text()); q["contrasts"]["P1"]["p_null"] += .01; (T / "t.json").write_text(json.dumps(q)); ck("independent recalculation detects a tampered p-value", subprocess.run([sys.executable, str(R0 / "independent/recalc19.py"), p, str(T / "t.json"), "0"], capture_output=True).returncode == 1)
def recalc(q, rows=p): (T / "t.json").write_text(json.dumps(q)); return subprocess.run([sys.executable, str(R0 / "independent/recalc19.py"), rows, str(T / "t.json"), "0"], capture_output=True).returncode
q = json.loads((T / "r.json").read_text()); q["decisions"]["P3"] = "NOT SUPPORTED" if q["decisions"]["P3"] != "NOT SUPPORTED" else "SUPPORTED"; ck("independent recalculation detects a flipped verdict", recalc(q) == 1)
q = json.loads((T / "r.json").read_text()); q["contrasts"]["P3"] = {"a": "C", "b": "E", "verdict": "NOT EVALUABLE", "missing": "invented"}; q["decisions"]["P3"] = "NOT EVALUABLE"; ck("a contrast hidden as NOT EVALUABLE is detected", recalc(q) == 1)
from checks19 import recalc_ok, ordered
RD = T / "rc"; RD.mkdir(exist_ok=True); good = {"ok": True, "rows_sha256": hashlib.sha256(Path(p).read_bytes()).hexdigest(), "rescored": C["min_rescored"], "rescore_mismatches": 0, "contrasts_compared": 5, "contrast_mismatches": 0, "decisions_compared": 5, "decision_mismatches": 0}
def rcheck(**k): (RD / "recalc_0.json").write_text(json.dumps({**good, **k})); return recalc_ok(RD, p, C)
ck("recalculation gate: clean passes; 10 mismatches, no work, wrong rows, ok=False and empty folder all fail", rcheck() and not any((rcheck(contrast_mismatches=10), rcheck(rescore_mismatches=10), rcheck(rescored=0), rcheck(contrasts_compared=0), rcheck(rows_sha256="x"), rcheck(ok=False), recalc_ok(T / "none", p, C))) and not ordered([]))
_, d2, _, _ = A.main(write(campaign(2, {"C": -.03})), str(T / "n.json")); ck("negative effect: CONTRADICTED", d2["P1"] == "CONTRADICTED")
def raises(L):
    try: A.main(write(L, "bad"), str(T / "b.json")); return False
    except AssertionError: return True
i = next(k for k, r in enumerate(L) if isinstance(r, list) and r[0] == "C" and r[1] == 3)
ck("one missing lineage is refused", raises(L[:i] + L[i + 1:])); ck("duplicate row is refused", raises(L + [L[i]])); ck("row for undeclared family is refused", raises(L + [["C", 0, "T9-0"] + L[i][3:]]))
ck("replicate arm labelled as shared is refused", raises(L[:i] + [[L[i][0], None] + L[i][2:]] + L[i + 1:])); ck("shared arm labelled with a replicate is refused", raises(L + [["A", 0] + L[i][2:]]))
f0 = L[i][2]; M = [r for r in L if not (isinstance(r, list) and r[0] == "C" and r[1] == 3 and r[2] == f0)]; r3, d3, _, _ = A.main(write(M), str(T / "m.json")); ck("missing whole cell: contrast NOT EVALUABLE, no pooling, no dropped replicate", d3["P1"] == "NOT EVALUABLE" and "rep 3" in r3["P1"]["missing"]); g = [r3[x] for x in C["families_of_tests"]["generations"]]; mp = min((x for x in g if "missing" not in x), key=lambda x: x["p_null"]); ck("non-evaluable tests still count in their Holm family", d3["LATE"] == "NOT EVALUABLE" and abs(mp["p_holm"] - min(1, len(g) * mp["p_null"])) < 1e-12)
# registry test: a marker of +1 in ONE arm x ONE stratum must move exactly the contrasts the registry says, by exactly the expected amount
def expected(q, arm, s):          # hand-written, independent of the analysis
    share = sum(1 for k in range(K) if q["problem_class"] is None or (1 if k % 2 else 2) == q["problem_class"]) if s in q["strata"] else 0; tot = sum(K if q["problem_class"] is None else K // 2 for _ in q["strata"])
    return ((q["a"] == arm) - (q["b"] == arm)) * share / tot
A.BOOT = 2; A.boot_original = lambda *a: (1.0, [0, 0])
# one lineage per cell is enough: the marker acts on whole cells. Every arm x stratum x contrast is still checked.
Lz = [r if isinstance(r, dict) else r[:4] + [.03 + 1e-6 * random.Random(str(r[:4])).random()] + r[5:] for r in L if isinstance(r, dict) or r[3] == 0]
def marker(z_):
    arm, s = z_; m = C["lineages_per_cell"]; C["lineages_per_cell"] = 1; w = []; t = 0
    try: z, _, _, _ = A.main(write([r if isinstance(r, dict) else r[:4] + [r[4] + (1.0 if r[0] == arm and r[2].rsplit("-", 1)[0] == s else 0)] + r[5:] for r in Lz], f"m-{arm}-{s}"), str(T / f"z-{arm}-{s}.json"))
    finally: C["lineages_per_cell"] = m
    for q in C["contrasts"]:
        ok = (abs(z[q["name"]]["diff"]) > 1e3) == (expected(q, arm, s) != 0) if q["unit"] == "G0_sd" else abs(z[q["name"]]["diff"] - expected(q, arm, s)) < 1e-4
        t += 1; w += [] if ok else [(arm, s, q["name"])]
    return t, w
import multiprocessing, os
with multiprocessing.get_context("fork").Pool(int(os.environ.get("AUDIT_WORKERS", 2))) as po: G = po.map(marker, [(a, s) for a in ("C", "E", "B", "S4", "D4", "C-library", "PLACEBO", "Conly-library", "TM", "M-noLibrary") for s in C["strata"]], chunksize=1)
tot = sum(t for t, _ in G); wrong = [x for _, w in G for x in w]
ck(f"marker effects: {tot} arm x stratum x contrast cells, {len(wrong)} wrong (expected effects present, no cross-stratum contamination)", not wrong)
Z = [({**r, "stratum": C["strata"][1]} if isinstance(r, dict) and r["family"]["name"] == C["strata"][0] + "-0" else r) for r in L]; ck("family in the wrong stratum is refused", raises(Z))
Z = [r if isinstance(r, dict) else r[:4] + [r[4] * (50 if r[0] != "A" and not r[2].rsplit("-", 1)[0] == C["strata"][4] else 1)] + r[5:] for r in L]; z, _, _, _ = A.main(write(Z), str(T / "z.json")); ck("far-stratum scale depends only on G0 rows of the far stratum", abs(z["T:" + C["strata"][4]]["diff"] - res["T:" + C["strata"][4]]["diff"]) < 1e-12)
print(f"{n} checks, {bad} failed"); sys.exit(bad > 0)
