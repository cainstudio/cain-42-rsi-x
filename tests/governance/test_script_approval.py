"""Experiment scripts start only with a signed approval for exactly this start. Runs the real command in a small copy of the program."""
import hashlib, json, os, re, shutil, signal, subprocess, sys, time
from pathlib import Path
import pytest
from improver.governance import entry

ROOT = entry.ROOT
SCRIPT = """import sys, time
sys.path.insert(0, sys.path[0] + "/..")
import improver
from pathlib import Path
Path("ran.txt").write_text(" ".join(sys.argv[1:]))
if "wait" in sys.argv: time.sleep(60)
if "fail" in sys.argv: raise SystemExit("bad end")
if "crash" in sys.argv: raise RuntimeError
"""


class Place:
    def __init__(self, tmp):
        self.root, self.gov, self.head = tmp / "repo", tmp / "gov", None
        shutil.copytree(ROOT / "improver", self.root / "improver", ignore=shutil.ignore_patterns("__pycache__")); (self.root / "verification").mkdir()
        shutil.copy(ROOT / "verification/receipt_verifier.py", self.root / "verification"); (self.root / "experiments").mkdir()
        for n in ("a", "b"): (self.root / f"experiments/{n}.py").write_text(SCRIPT + f"# {n}\n")
        self.keys(tmp, "owner"); self.keys(tmp, "other"); self.tmp, self.key = tmp, "owner"; self.git("init", "-q"); self.approvers(); self.git("add", "."); self.git("commit", "-qm", "one")

    def approvers(self, *entries, raw=None):
        entries = entries or ({"name": "owner", "public_key_sha256": hashlib.sha256((self.tmp / "owner.pub").read_bytes()).hexdigest(), "status": "active"},)
        (self.root / entry.APPROVERS).write_text(raw if raw is not None else json.dumps({"schema": "rsix.script_approvers.v1", "approvers": entries}))

    def git(self, *a): return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], cwd=self.root, check=True, capture_output=True, text=True).stdout

    def keys(self, tmp, name):
        subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519", "-out", tmp / f"{name}.key"], check=True, capture_output=True); subprocess.run(["openssl", "pkey", "-in", tmp / f"{name}.key", "-pubout", "-out", tmp / f"{name}.pub"], check=True, capture_output=True)

    def env(self, **extra):
        env = {k: v for k, v in os.environ.items() if not k.startswith("RSIX_")}
        return {**env, "RSIX_SCRIPT_LEDGER_DIR": str(self.gov), "RSIX_APPROVER_PUBLIC_KEY_FILE": str(self.tmp / f"{self.key}.pub"), **({"RSIX_SCRIPT_LEDGER_HEAD": self.head} if self.head else {}), **extra}

    def start(self, *args, script="a", env=None):
        (self.root / "ran.txt").unlink(missing_ok=True); r = subprocess.run([sys.executable, "-B", f"experiments/{script}.py", *args], cwd=self.root, env=env or self.env(), capture_output=True, text=True, timeout=60)
        heads = re.findall(r"ledger head[^:]*: ([0-9a-f]{64})", r.stderr); self.head = heads[-1] if heads else self.head; self.said = r.stderr
        return r.returncode, (self.root / "ran.txt").exists()

    def sign(self, by="owner", change=lambda s: s, ttl=3600, action=None):
        sys.path.insert(0, str(ROOT)); from improver.governance import authorization as gov
        path = max((self.gov / "approvals").glob("*.request.json"), key=lambda p: p.stat().st_mtime_ns); q = json.loads(path.read_text())
        auth = gov.issue_authorization(issued_by="owner", action=action or q["action"], ttl_seconds=ttl, now=None if ttl > 10 else 1000, **change(q["scope"])); (self.tmp / "m").write_text(auth["authorization_hash"])
        sig = subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", self.tmp / f"{by}.key", "-rawin", "-in", self.tmp / "m"], check=True, capture_output=True).stdout.hex()
        path.with_name(path.name.replace(".request.", ".approval.")).write_text(json.dumps({**auth, "signature": sig}))

    def ends(self):
        from improver.governance import authorization as gov
        d = gov.AuthorizationLedger(self.gov / "scripts.sqlite3", approver_public_key=(self.tmp / "owner.pub").read_text(), expected_head=self.head).export()
        return [e["state"] for e in d["executions"]], [json.loads(r["receipt_json"])["result"] for r in d["receipts"]]


@pytest.fixture
def place(tmp_path): return Place(tmp_path)


def test_every_experiment_script_is_covered_and_free_programs_exist():
    names = subprocess.run(["git", "ls-files", "run_campaign*.py", "experiments/*.py", "evidence/*.py"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    if not names: pytest.skip("not a git checkout")
    for n in names: assert (entry.needs_approval(ROOT / n, []) == n) == (entry.FREE.get(n, 0) is not None)
    for n in ("run_campaign2.py", "run_campaign3.py", "run_campaign4_dev.py", entry.M + "campaign.py", entry.M + "recursion.py", entry.M + "self_application.py"): assert entry.needs_approval(ROOT / n, ["show"]) == n
    for n in ("operators.py", "recursion_arms.py"): assert entry.needs_approval(ROOT / entry.M / n, ["run"]) and entry.needs_approval(ROOT / entry.M / n, []) and not entry.needs_approval(ROOT / entry.M / n, ["show"])
    assert all((ROOT / n).is_file() for n in entry.FREE) and entry.needs_approval(ROOT / "experiments/new_script.py", []) and not entry.needs_approval(ROOT / "run_rsix.py", [])


@pytest.mark.parametrize("name", ["run_campaign2.py", "run_campaign3.py", "run_campaign4_dev.py", "run_campaign4_dev_pilot.py", "run_campaign4b_dev.py", "experiments/campaign4/run_campaign4_dev_pilot.py", "experiments/campaign4b/run_campaign4b_dev.py", *[entry.M + n for n in ("campaign.py", "recursion.py", "recursion_arms.py", "self_application.py", "operators.py", "reexamine_trial.py")]])
def test_the_real_scripts_refuse_without_approval(name):
    env = {k: v for k, v in os.environ.items() if not k.startswith("RSIX_")}; r = subprocess.run([sys.executable, "-B", str(ROOT / name), "run", "explore-x"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 3 and "script_refused" in r.stderr and not r.stdout


def test_the_list_of_uncovered_scripts_is_complete():
    """A script escapes if it starts work without this repository's package. Each such file must be on the list, with its reason."""
    names = subprocess.run(["git", "ls-files", "run_campaign*.py", "experiments/*.py", "evidence/*.py"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    if not names: pytest.skip("not a git checkout")
    escapes = set()
    for n in names:
        text = (ROOT / n).read_text()
        if n in entry.FREE or "/improver/" in n: continue
        if re.search(r"""Path\(['"]/""", text) or n.startswith("experiments/baseline_snapshot/code/") or ("run_rsix.py" in text and "subprocess" in text) or (Path(n).name.startswith("run_") and not re.search(r"(from|import) improver", text)): escapes.add(n)
    assert escapes == set(entry.NOT_COVERED)


def test_one_approval_one_start_with_receipt(place):
    assert place.start("x") == (3, False); place.sign(); assert place.start("x") == (0, True) and place.start("x") == (3, False)
    states, results = place.ends(); assert states == ["COMPLETED"] and results[0]["exit_code"] == 0 and list(results[0]["files_written"]) == ["ran.txt"] and results[0]["arguments"] == ["x"]


@pytest.mark.parametrize("kind", ["fail", "crash"])
def test_a_bad_end_is_recorded_as_failed(place, kind):
    place.start(kind); place.sign(); assert place.start(kind) == (1, True); states, results = place.ends(); assert states == ["FAILED"] and results[0]["exit_code"] == 1


def test_a_killed_script_is_recorded(place):
    place.start("wait"); place.sign(); p = subprocess.Popen([sys.executable, "-B", "experiments/a.py", "wait"], cwd=place.root, env=place.env(), stderr=subprocess.PIPE, text=True)
    while not (place.root / "ran.txt").exists(): time.sleep(.05)
    child = int(Path(f"/proc/{p.pid}/task/{p.pid}/children").read_text().split()[0]); os.kill(child, signal.SIGKILL); said = p.communicate(timeout=30)[1]
    place.head = re.findall(r"ledger head[^:]*: ([0-9a-f]{64})", said)[-1]; states, results = place.ends(); assert p.returncode == 137 and states == ["FAILED"] and results[0]["exit_code"] == -9


def test_an_approval_for_something_else_starts_nothing(place):
    place.start("x"); place.sign(); assert place.start("y") == (3, False) and place.start("x", script="b") == (3, False)
    (place.root / "experiments/a.py").write_text(SCRIPT + "# changed\n"); assert place.start("x") == (3, False) and "differs_from_the_commit" in place.said
    place.git("commit", "-qam", "two"); assert place.start("x") == (3, False)


@pytest.mark.parametrize("how", [dict(by="other"), dict(ttl=1), dict(change=lambda s: {**s, "commit": "0" * 40}), dict(change=lambda s: {**s, "candidate_id": "script:experiments/b.py"}), dict(change=lambda s: {**s, "repo": "a/b"}), dict(action="OPEN_EXAM")])
def test_false_approvals_start_nothing(place, how):
    place.start("x"); place.sign(**how); assert place.start("x") == (3, False)


def test_wrong_surroundings_start_nothing(place):
    env = place.env(); assert place.start(env={k: v for k, v in env.items() if not k.startswith("RSIX_")}) == (3, False)
    assert place.start(env={**env, "RSIX_SCRIPT_LEDGER_DIR": str(place.root / "g")}) == (3, False)
    place.start("x"); place.sign(); head = place.head
    for wrong in ("", "0" * 64): assert place.start("x", env={**place.env(), "RSIX_SCRIPT_LEDGER_HEAD": wrong}) == (3, False)
    place.head = head
    for run in ("script-made-up", "1"): assert place.start("x", env=place.env(RSIX_SCRIPT_RUN=run)) == (3, False)
    assert place.start("x") == (0, True)


def test_two_starts_at_once_use_an_approval_once(place):
    place.start("x"); place.sign(); ps = [subprocess.Popen([sys.executable, "-B", "experiments/a.py", "x"], cwd=place.root, env=place.env(), stderr=subprocess.DEVNULL) for _ in range(4)]
    assert sorted(p.wait(timeout=60) for p in ps) == [0, 3, 3, 3]


def test_the_starter_cannot_approve_with_an_own_key(place):
    """Mission 006, RT-07b: the same person made a key, named it as the approver's and signed the own request. That started the script."""
    place.key = "other"; assert place.start("x") == (3, False) and "approver_key_is_not_listed" in place.said and not list(place.gov.glob("**/*.request.json"))
    mine = {"name": "me", "public_key_sha256": hashlib.sha256((place.tmp / "other.pub").read_bytes()).hexdigest(), "status": "active"}
    place.approvers(mine); assert place.start("x") == (3, False) and "approver_key_is_not_listed" in place.said     # changed on disk only
    place.approvers({**mine, "status": "retired"}); place.git("commit", "-qam", "retired"); assert place.start("x") == (3, False) and "approver_key_is_not_listed" in place.said


def test_the_child_checks_the_key_too(place):
    """A start that is already open does not help a process that names another key."""
    place.start("wait"); place.sign(); p = subprocess.Popen([sys.executable, "-B", "experiments/a.py", "wait"], cwd=place.root, env=place.env(), stderr=subprocess.PIPE, text=True)
    while not (place.root / "ran.txt").exists(): time.sleep(.05)
    child = int(Path(f"/proc/{p.pid}/task/{p.pid}/children").read_text().split()[0]); run = next(v for v in Path(f"/proc/{child}/environ").read_text().split("\0") if v.startswith("RSIX_SCRIPT_RUN="))
    try:
        place.key = "other"; assert place.start("wait", env=place.env(RSIX_SCRIPT_RUN=run.split("=")[1])) == (3, False) and "approver_key_is_not_listed" in place.said
    finally:
        os.kill(child, signal.SIGKILL); p.communicate(timeout=30)


@pytest.mark.parametrize("raw", ["", "[]", "{}", '{"schema": "rsix.script_approvers.v2", "approvers": []}', '{"schema": "rsix.script_approvers.v1", "approvers": [{"status": "active", "public_key_sha256": null}]}', '{"schema": "rsix.script_approvers.v1", "approvers": 1}', None])
def test_an_unusable_list_starts_nothing(place, raw):
    if raw is None: (place.root / entry.APPROVERS).unlink()
    else: place.approvers(raw=raw)
    place.git("commit", "-qam", "list"); assert place.start("x") == (3, False) and "script_refused" in place.said and not place.gov.exists()


def test_the_published_list_is_empty_or_well_formed():
    d = json.loads((ROOT / entry.APPROVERS).read_text()); assert d["schema"] == "rsix.script_approvers.v1"
    for a in d["approvers"]: assert set(a) == {"name", "public_key_sha256", "status"} and re.fullmatch("[0-9a-f]{64}", a["public_key_sha256"]) and a["status"] in ("active", "retired")
