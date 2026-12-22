"""Real engine, real governor, real sandbox: both as separate systemd services on a throw-away copy (T=1000). Needs root. usage: service_test.py WORKDIR OUT.json
Job 0 is stopped by its run-time limit, job 1 by a REVOKED file. Nothing it produces is evidence about the improver."""
import hashlib, json, os, shutil, subprocess, sys, time; from pathlib import Path
S = Path(__file__).resolve().parents[1]; W = Path(sys.argv[1]).resolve(); D = W / "stage"; W.mkdir(parents=True); R = []; N = f"cain20gov{os.getpid()}"
shutil.copytree(S, D, ignore=shutil.ignore_patterns("selftest.????????", "__pycache__", "results", "evidence", "*.so")); sys.path[:0] = [str(D), str(D / "beacon")]; import drand19 as B; from auth12 import ed25519_sign; import run19
def case(n, want, got, ok): R.append({"check": n, "expected": want, "actual": str(got)[:300], "as_expected": bool(ok)}); print("ok  " if ok else "FAIL", n, "->", str(got)[:200], flush=True)
def sh(*a, **e): return subprocess.run([str(x) for x in a], cwd=D, capture_output=True, text=True, env={**os.environ, **e})
C = json.loads((D / "prereg.json").read_text()); C.update(status="SERVICE TEST", T=1000, replicates=2, mechanism_replicates=2, max_runs_final=10**9, beacon_min_lead_s=5, train_round=B.round_at(time.time() + 16))
for k, f in (("grant_pubkey", "grant.key"), ("governor_pubkey", "gov.key")): C[k] = sh(sys.executable, "authorize19.py", W / f, "keygen").stdout.strip()
(D / "prereg.json").write_text(json.dumps(C, indent=1)); sh(sys.executable, "registry.py"); C = json.loads((D / "prereg.json").read_text())
b = {"issued_unix": int(time.time()), "expires_unix": int(time.time()) + 3600, "phases": ["train"], "max_runs_train_per_rep": C["max_runs_train_per_rep"], "max_runs_final": 10**9, "sha256": {p: run19.sha(D / p) for p in run19.BOUND}}
(D / "grant.json").write_text(json.dumps({"body": b, "sig": ed25519_sign((W / "grant.key").read_bytes(), json.dumps(b, sort_keys=True, separators=(",", ":")).encode()).hex()}))
(D / "results").mkdir(); (D / "results/train").mkdir(); os.chmod(D / "results/train", 0o1777)
p = sh("sh", "governor_unit.sh", N, W / "gov.key", "/usr/bin/python3", "governor20.py", "unit", "train"); t = time.time()
while not Path(f"/run/{N}/governor.sock").exists() and time.time() - t < 15: time.sleep(.2)
case("governor service starts", "socket present", p.stderr.strip() or "socket present" if Path(f"/run/{N}/governor.sock").exists() else sh("journalctl", "-u", N, "-n", "12", "--no-pager").stdout, Path(f"/run/{N}/governor.sock").exists())
from governor20 import Gateway
try: Gateway(f"/run/{N}/governor.sock", C["governor_pubkey"], "train_rep0", run19.signature_check()).ask("compute", {"runs": 1}, "GENESIS"); case("root, not the experiment, asks the governor", "refused", "APPROVED", False)
except (PermissionError, OSError) as e: case("root, not the experiment, asks the governor", "refused", e, True)
time.sleep(max(0, B.round_time(C["train_round"]) - time.time() + 4)); p = sh("/usr/bin/python3", "-I", "-B", "run19.py", "train", "results/train", "fetch"); case("random value fetched in its own step", "exit 0", p.returncode or "exit 0", p.returncode == 0)
J = [subprocess.Popen(["sh", "isolated.sh", f"{N}job{r}", "/usr/bin/python3", "run19.py", "train", "results/train", str(r)], cwd=D, env={**os.environ, "GOVERNOR": N, "ISOLATED_WAIT": "1", "STAGE20_SECONDS": "35" if r == 0 else "300", "STAGE20_CPU": "100%", "STAGE20_MEMORY": "2G", "STAGE19_THREADS": "1"}) for r in (0, 1)]
time.sleep(20); L = lambda r: [json.loads(x) for x in (D / f"results/train/train_rep{r}.jsonl").read_text().splitlines()] if (D / f"results/train/train_rep{r}.jsonl").exists() else []
usage = sh("systemctl", "show", f"{N}job0", "-p", "CPUUsageNSec,MemoryPeak,TasksCurrent,User").stdout.split(); J[0].wait(90); case("run-time limit", "work recorded, then stopped by systemd", f"exit {J[0].returncode}; at 20 s {usage}" + f"; {len(L(0))} records", J[0].returncode != 0 and len(L(0)) > 1 and L(0)[-1]["body"]["type"] != "stopped")
(D / "REVOKED").write_text("test"); t = time.time()
try: J[1].wait(120)
except subprocess.TimeoutExpired: sh("systemctl", "stop", f"{N}job1"); J[1].wait()
case("revocation during a real run", "job stops itself, exit 3, 'stopped' recorded", f"exit {J[1].returncode} after {time.time()-t:.0f}s, last record {L(1)[-1]['body']['type'] if L(1) else None}", J[1].returncode == 3 and L(1) and L(1)[-1]["body"]["type"] == "stopped")
sh("systemctl", "stop", N); mk = f"shm_{N}"; (D / "results/shm.py").write_text(f"import os; open('/dev/shm/{mk}', 'w').write('x'); print(os.path.exists('/dev/shm/{mk}'))"); sh("sh", "isolated.sh", f"{N}shm", "/usr/bin/python3", "results/shm.py", GOVERNOR="", ISOLATED_WAIT="1"); wrote = (D / f"results/{N}shm.log").read_text().strip(); seen = Path(f"/dev/shm/{mk}").exists(); case("shared memory of the host", "written inside, invisible outside", f"inside {wrote}, visible outside {seen}", wrote == "True" and not seen)
lg = Path(f"/var/lib/private/{N}/governor_train.jsonl"); G = [json.loads(x)["body"] for x in lg.read_text().splitlines()] if lg.exists() else []; import governor20 as V; V.read(lg) if G else None
rc = {r: [x for x in G if x["type"] == "receipt" and x["proposal"]["ledger"] == f"train_rep{r}"] for r in (0, 1)}
for r in (0, 1): H = {x["hash"] for x in L(r)} | {"GENESIS"}; case(f"replicate {r}: receipts in the governor's log, all anchored in the ledger", "at least one, none loose", f"{len(rc[r])} receipts, {len(L(r))} records", rc[r] and all(x["proposal"]["ledger_head"] in H for x in rc[r]))
log = "".join(q.read_text() for q in (D / "results").glob("*.log")); print(log[-1500:]); shutil.copy(lg, W / "governor_train.jsonl") if G else None
shutil.rmtree(f"/var/lib/private/{N}", ignore_errors=True); Path(f"/var/lib/{N}").unlink(missing_ok=True)          # this test's own throw-away state
Path(sys.argv[2]).write_text(json.dumps(R, indent=1)); f = [x for x in R if not x["as_expected"]]; print(f"{len(R)} checks, {len(f)} not as expected; {N}"); sys.exit(bool(f))
