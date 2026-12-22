"""Full dress rehearsal of the frozen pipeline on a temporary COPY with a tiny search budget. Nothing it produces is evidence.
Real code paths: keygen, grant, both drand rounds, training, announcement, final evaluation, analysis, recalculation, blind rescoring, reproduction, checks, verdicts, second verifier.
usage: rehearse.py WORKDIR"""
import hashlib, json, os, shutil, subprocess, sys, time; from pathlib import Path
S = Path(__file__).resolve().parents[1]; W = Path(sys.argv[1]).resolve(); D = W / "stage"; PY = sys.executable; W.mkdir(parents=True)
shutil.copytree(S, D, ignore=shutil.ignore_patterns("selftest.????????", "__pycache__", "results", "*.so")); t0 = time.time(); sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path[:0] = [str(D / "beacon")]; import drand19 as B
def sh(*a, fail=False):
    a = (a[0], "-I", "-B", *a[1:]) if a[1] == "run19.py" else a; p = subprocess.run([str(x) for x in a], cwd=D, capture_output=True, text=True); ok = (p.returncode != 0) == fail; print("ok  " if ok else "BAD ", f"{time.time()-t0:6.0f}s", " ".join(Path(str(x)).name for x in a[1:6]), flush=True)
    if not ok: print((p.stdout + p.stderr)[-3000:]); sys.exit(1)
    return p.stdout
C = json.loads((D / "prereg.json").read_text()); C.update(status="REHEARSAL", T=1000, replicates=2, mechanism_replicates=2, mechanisms=["noCross", "noneOfFour"], families_per_stratum=2, lineages_per_cell=2, min_rescored=20, max_runs_final=10**9, beacon_min_lead_s=30)
C["families_of_tests"]["mechanisms"] = ["MECH noCross", "MECH noneOfFour"]; C["grant_pubkey"] = sh(PY, "authorize19.py", W / "key", "keygen").strip(); C["train_round"] = B.round_at(time.time() + 120)
(D / "prereg.json").write_text(json.dumps(C, indent=1)); sh(PY, "registry.py"); (D / "results").mkdir(); sh(PY, "run19.py", "train", "results/train", "0", fail=True)
sh(PY, "authorize19.py", W / "key", "sign", "5"); sh(PY, "run19.py", "train", "results/train", "0", fail=True)          # beacon round not out yet
time.sleep(max(0, B.round_time(C["train_round"]) - time.time() + 6)); [sh(PY, "run19.py", "train", "results/train", r) for r in (0, 1)]; sh(PY, "run19.py", "train", "results/train", "0", fail=True)          # an existing ledger is never overwritten
A = {"round": B.round_at(time.time() + 60), "announced_unix": int(time.time()), "training_sha256": {f"results/train/train_rep{r}.jsonl": sha(D / f"results/train/train_rep{r}.jsonl") for r in (0, 1)}, "attempts_sha256": sha(D / "results/train/attempts.jsonl")}
(D / "FINAL_ROUND.json").write_text(json.dumps(A)); time.sleep(max(0, B.round_time(A["round"]) - time.time() + 6)); sh(PY, "run19.py", "final", "results/final", A["round"]); (D / "results/qualification").mkdir(); (D / "results/qualification/QUALIFICATION_MATRIX.json").write_text(json.dumps({"verdict": "QUALIFIED", "note": "placeholder of the rehearsal, not a qualification"}))
p = subprocess.run([PY, "postrun.py", str(os.cpu_count())], cwd=D, capture_output=True, text=True); print(p.stdout + p.stderr[-1500:]); K = json.loads((D / "results/CHECKS.json").read_text())
want = ("limitation_recorded_before_experiment", "beacon_signatures_valid", "protocol_followed", "compute_within_budget", "every_attempt_accounted_for", "training_salt_from_frozen_beacon_round", "integrity", "every_row_rescored_by_blind_scorer", "recalculation", "reproduction"); bad = [k for k in want if K[k] is not True]
dis = json.loads((D / "results/SECOND_CLOSURE.json").read_text()).get("disagreements"); print("procedural checks not true:", bad or "none", "| verdict programs disagree on:", dis or "nothing", "| seconds", round(time.time() - t0)); sys.exit(bool(bad or dis or p.returncode))
