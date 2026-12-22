"""Whole statistical qualification from a checkout. usage: run_all.py OUTDIR [WORKERS]
Runs every check in its own process, keeps each log, hashes inputs before and after, and writes QUALIFICATION_MATRIX.json.
The verdict is QUALIFIED only if every gated item passes. SciPy is optional: without it the reference item is BLOCKED and the verdict cannot be QUALIFIED."""
import hashlib, json, platform, subprocess, sys, time; from concurrent.futures import ThreadPoolExecutor; from pathlib import Path
S = Path(__file__).resolve().parents[1]; O = Path(sys.argv[1]).resolve(); O.mkdir(parents=True); W = int(sys.argv[2]) if len(sys.argv) > 2 else 2
IN = ["stats19.py", "analysis19.py", "registry.py", "prereg.json", "independent/recalc19.py", "closure19.py", "checks19.py", "statistics_audit/closure_tests.py", "statistics_audit/unit_tests.py", "statistics_audit/reference_check.py", "statistics_audit/design_tests.py", "statistics_audit/fwer.py", "statistics_audit/calibrate2.py"]
h = lambda: {p: hashlib.sha256((S / p).read_bytes()).hexdigest() for p in IN}; h0 = h(); py = sys.executable; N = 12
sys.path.insert(0, str(S / "statistics_audit")); from calibrate2 import S as SCEN; NS = len(SCEN)
J = {"unit_tests": [py, "statistics_audit/unit_tests.py"], "reference_check": [py, "statistics_audit/reference_check.py"], "design_tests": [py, "statistics_audit/design_tests.py"], "closure_tests": [py, "statistics_audit/closure_tests.py"], "fwer": [py, "statistics_audit/fwer.py", str(O / "fwer.json"), "4000"],
     **{f"calibration_{i}": [py, "statistics_audit/calibrate2.py", str(O / f"calibration_{i}.json"), "4000", f"{i}/{N}"] for i in range(N)}}
def go(k):
    t = time.time(); p = subprocess.run(J[k], cwd=S, capture_output=True, text=True); (O / f"{k}.log").write_text(f"$ {' '.join(J[k])}\nrc={p.returncode} seconds={time.time()-t:.1f}\n{p.stdout}{p.stderr}"); print(k, p.returncode, f"{time.time()-t:.0f}s", flush=True); return k, p.returncode, p.stdout + p.stderr
with ThreadPoolExecutor(W) as ex: R = {k: (c, o) for k, c, o in ex.map(go, J)}
M = {}
for k in ("unit_tests", "design_tests", "closure_tests"): M[k] = "PASS" if R[k][0] == 0 and ", 0 failed" in R[k][1] else "FAIL"
M["reference_check"] = "BLOCKED (SciPy not installed)" if "No module named 'scipy'" in R["reference_check"][1] else "PASS" if R["reference_check"][0] == 0 else "FAIL"
fw = json.loads((O / "fwer.json").read_text()) if R["fwer"][0] == 0 else None; M["family_wise_error (exact 95% upper limit of decision FWER <= 0.05)"] = "PASS" if fw and fw["decision_fwer_ci95"][1] <= .05 else "FAIL"
cal = [x for i in range(N) if (O / f"calibration_{i}.json").exists() for x in json.loads((O / f"calibration_{i}.json").read_text())]; bad = [x["scenario"] for x in cal if x["pass"] is False]
M["calibration (all scenarios, all gated ones pass)"] = "PASS" if len(cal) == NS and not bad and all(R[f"calibration_{i}"][0] == 0 for i in range(N)) else "FAIL"
M["inputs unchanged during run"] = "PASS" if h() == h0 else "FAIL"
v = "QUALIFIED" if all(x == "PASS" for x in M.values()) else "NOT QUALIFIED" if "FAIL" in M.values() else "PARTIAL"
git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=S, capture_output=True, text=True).stdout.strip(); dirty = subprocess.run(["git", "status", "--porcelain", "."], cwd=S, capture_output=True, text=True).stdout.strip()
(O / "QUALIFICATION_MATRIX.json").write_text(json.dumps({"verdict": v, "matrix": M, "failed_calibration_scenarios": bad, "worst_decision_error": max(cal, key=lambda x: x["decision_type1"]) if cal else None, "fwer": fw, "commit": git, "working_tree": "clean" if not dirty else dirty.splitlines(), "python": sys.version, "platform": platform.platform(), "input_sha256": h0, "commands": J, "scope": "synthetic data only; no held-out outcome was read"}, indent=1))
(O / "calibration.json").write_text(json.dumps(cal, indent=1)); print(json.dumps(M, indent=1), v); sys.exit(v != "QUALIFIED")
