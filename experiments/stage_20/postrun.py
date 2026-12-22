"""Everything after the held-out evaluation, in one fixed order. Frozen with the protocol; the rehearsal uses the same file.
usage: postrun.py WORKERS   (run after `run19.py final`; needs results/train, results/final, results/qualification/QUALIFICATION_MATRIX.json, FINAL_ROUND.json; interpreter with py_ecc)
A failing check does not stop the sequence: it is recorded, and the verdict programs count it as failed."""
import gzip, json, shutil, subprocess, sys, time; from concurrent.futures import ThreadPoolExecutor; from pathlib import Path
S = Path(__file__).resolve().parent; R = S / "results"; V = "independent/second_validation"; W = int(sys.argv[1]); py = sys.executable; T = [str(p.relative_to(S)) for p in sorted((R / "train").glob("train_rep*.jsonl"))]; LOG = R / "postrun"; LOG.mkdir(exist_ok=False); steps = []
sys.path.insert(0, str(S)); import run19; assert not run19.planted(S), run19.planted(S)
assert json.loads((S / "FINAL_GOVERNOR.json").read_text())["governor_final_sha256"] == run19.sha(R / "governor/governor_final.jsonl"), "commit and push FINAL_GOVERNOR.json (hash of the governor's final log) before any analysis"
def go(name, *a, out=None):
    t = time.time(); p = subprocess.run([str(x) for x in a], cwd=S, capture_output=True, text=True); (LOG / f"{name}.log").write_text(f"$ {' '.join(map(str, a))}\nrc={p.returncode} seconds={time.time()-t:.1f}\n{p.stdout}{p.stderr}"); steps.append({"step": name, "rc": p.returncode, "seconds": round(time.time() - t, 1)}); print(f"{name:22s} rc={p.returncode} {time.time()-t:.0f}s", flush=True); return p
rows = "results/final/rows.jsonl"; Q = "results/qualification/QUALIFICATION_MATRIX.json"
with open(S / rows, "rb") as a, open(S / (rows + ".gz"), "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as b: shutil.copyfileobj(a, b)
go("analysis", py, "analysis19.py", rows, "results/RESULTS.json")
(R / "recalc").mkdir(exist_ok=True); n = json.loads((S / "prereg.json").read_text())["min_rescored"]
with ThreadPoolExecutor(W) as ex: list(ex.map(lambda i: go(f"recalc_{i}", py, "independent/recalc19.py", rows, "results/RESULTS.json", n + 40, f"{i}/{W}", f"results/recalc/recalc_{i}.json"), range(W)))
go("build_scorer", "gcc", "-O2", "-ffp-contract=off", "-o", f"{V}/scorer", f"{V}/scorer.c", "-lm"); go("blind_rescore", py, f"{V}/score_rows.py", rows, "results/BLIND_RESCORE.json", "all", W)
need = go("required", py, "reproduce19.py", "required").stdout.split(); fam = [x[7:] for x in need if x.startswith("family_")]; rep = [x for x in need if x.startswith("train_rep") and not (R / "repro" / f"{x}.json").is_file()]          # records delivered by the reviewing session are used as they are; collect fails if one is not identical
with ThreadPoolExecutor(max(1, W // 2)) as ex: list(ex.map(lambda x: go(f"reproduce_{x}", "env", "STAGE19_THREADS=2", py, "reproduce19.py", "train", x[9:], f"results/train/{x}.jsonl"), rep))
go("reproduce_families", py, "reproduce19.py", "final", *fam); go("reproduce_collect", py, "reproduce19.py", "collect")
go("checks", py, "checks19.py", "results/final", "results/train", "results/recalc", "results/REPRO.json", "results/CHECKS.json", "results/BLIND_RESCORE.json")
go("closure", py, "closure19.py", "results/RESULTS.json", Q, "results/CHECKS.json", "results/CLOSURE"); go("matrix", py, "matrix20.py", "results/CLOSURE.json", "results/RESULTS.json", "results/CHECKS.json", "results/MATRIX")
go("lineage", py, "lineage19.py", "results/LINEAGE.md", "results/LINEAGE.json", *T)
go("second_verify_campaign", py, "-I", f"{V}/verify_campaign.py", "prereg.json", rows, *T, "--results", "results/RESULTS.json", "--ledger", "results/final/final_ledger.jsonl", "--out", "results/SECOND_VERIFY.json")
go("second_verify_closure", py, "-I", f"{V}/verify_closure.py", "prereg.json", "results/SECOND_VERIFY.json", "results/BLIND_RESCORE.json", Q, "results/REPRO.json", "FINAL_ROUND.json", "results/final/final_ledger.jsonl", ".", "results/CLOSURE.json", "results/SECOND_CLOSURE.json", *T)
(LOG / "STEPS.json").write_text(json.dumps(steps, indent=1)); bad = [s for s in steps if s["rc"]]; print("steps with a non-zero exit:", [s["step"] for s in bad] or "none"); sys.exit(bool(bad))
