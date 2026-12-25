"""Real processes in a real copy of this repository, with throwaway keys made for each test run. No production key exists here."""
import copy, hashlib, importlib.util, json, os, shutil, sqlite3, subprocess, sys, time
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("RSIX_", "PYTEST_", "GIT_"))} | {"PYTHONDONTWRITEBYTECODE": "1"}


def module(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


signer, verifier = module("sign_campaign", ROOT / "scripts/sign_campaign.py"), module("campaign_receipt_verifier", ROOT / "verification/campaign_receipt_verifier.py")
PROBE = '''import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite
TASKS = make_task_suite("probe", "dev", 1, 16)
def one(i): return evaluate_mechanism({"id": f"m{i}", "kind": "param"}, TASKS[:1], [i])["mean_quality"]      # one task run
if __name__ == "__main__":
    how, n = sys.argv[1], int(sys.argv[2]); out = []
    if how == "run": out = [one(i) for i in range(n)]
    if how == "workers":
        with ProcessPoolExecutor(2) as pool: out = list(pool.map(one, range(n)))
    if how == "hang": one(0); time.sleep(600)
    if how == "fail": one(0); raise SystemExit(7)
    if how == "die": os.kill(os.getpid(), 9)
    if how == "swallow":
        for i in range(n):
            try: out.append(one(i))
            except PermissionError: pass
    Path("probe_result.txt").write_text(repr(out))
    if len(sys.argv) > 3: Path("campaign_result.json").write_text(sys.argv[3])
'''


def sh(*args, cwd, env=None, **kw):
    return subprocess.run([str(a) for a in args], cwd=cwd, env={**ENV, **(env or {})}, capture_output=True, text=True, timeout=300, **kw)


def ok(run):
    assert run.returncode == 0, run.stdout + run.stderr
    return run.stdout


def commit(repo):
    ok(sh("git", "add", "-A", cwd=repo)); ok(sh("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "test", cwd=repo)); return ok(sh("git", "rev-parse", "HEAD", cwd=repo)).strip()


def newkey(folder, name):
    key = folder / f"{name}.key"; subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519", "-out", key], check=True, capture_output=True)
    return key, subprocess.run(["openssl", "pkey", "-in", key, "-pubout"], check=True, capture_output=True, text=True).stdout


def put(path, value):
    """A copy of a nested object with one value replaced."""
    def change(x):
        x = copy.deepcopy(x); at = x
        for k in path[:-1]: at = at[k]
        at[path[-1]] = value; return x
    return change


@pytest.fixture
def attack(request):
    """Write down what was attacked, what had to happen and what did happen."""
    def note(category, name, expected, observed):
        path = os.environ.get("RSIX_ATTACK_LOG")
        if path:
            with open(path, "a") as f: f.write(json.dumps({"category": category, "attack": name, "expected": expected, "observed": str(observed).strip()[-200:], "test": request.node.nodeid.split("/")[-1]}) + "\n")
    return note


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    """This working tree as a commit of its own, with test keys, a witness and a small test program."""
    d = tmp_path_factory.mktemp("gate"); repo = d / "repo"; ok(sh("git", "clone", "-q", ROOT, repo, cwd=d))
    names = {n for n in ok(sh("git", "ls-files", "-z", "-co", "--exclude-standard", cwd=ROOT)).split("\0") if n and (ROOT / n).is_file()}
    for n in names: (repo / n).parent.mkdir(parents=True, exist_ok=True); shutil.copy(ROOT / n, repo / n)
    for n in ok(sh("git", "ls-files", "-z", cwd=repo)).split("\0"):
        if n and n not in names: (repo / n).unlink()
    owner, old, wit = newkey(d, "owner"), newkey(d, "old"), d / "witness"; wit.mkdir(); wkey = newkey(wit, "witness"); (wit / "log.jsonl").touch(); trust = json.loads((repo / "governance/trust.json").read_text())
    trust["root_commit"] = ok(sh("git", "rev-list", "--max-parents=0", "HEAD", cwd=repo)).split()[0]; every = ["RUN_REHEARSAL_CAMPAIGN", "RUN_DEV_CAMPAIGN", "RUN_CONFIRMATORY_CAMPAIGN", "STATISTICAL_REANALYSIS", "ADOPT_CANDIDATE", "PUBLISH_EVIDENCE", "CHANGE_AUTH_POLICY"]
    trust["approvers"] = [{"identity": "owner", "public_key_pem": owner[1], "status": "active", "actions": every}, {"identity": "old", "public_key_pem": old[1], "status": "revoked", "actions": every}]
    trust["witnesses"] = [{"identity": "witness", "public_key_pem": wkey[1], "status": "active"}]; trust["confirmatory_programs"] = ["experiments/probe/probe.py"]; (repo / "governance/trust.json").write_text(json.dumps(trust))
    (repo / "experiments/probe").mkdir(); (repo / "experiments/probe/probe.py").write_text(PROBE); head = commit(repo); return {"dir": d, "repo": repo, "owner": owner, "old": old, "trust": trust, "commit": head}


class World:
    def __init__(self, base, tmp):
        self.__dict__.update(base); self.tmp, self.ledger, self.n = tmp, tmp / "ledger", 0; self.db = self.ledger / "campaigns.sqlite3"
        self.wit = {"RSIX_CAMPAIGN_WITNESS_COMMAND": f"{sys.executable} -B {ROOT / 'scripts/campaign_witness.py'} {self.dir / 'witness'}"}; self.witness_log = lambda: [json.loads(x) for x in (self.dir / "witness/log.jsonl").read_text().splitlines()]

    def command(self, *args): return [sys.executable, "-B", "scripts/campaign_run.py", "--ledger", str(self.ledger), *map(str, args)]
    def cli(self, *args, env=None, repo=None): return sh(*self.command(*args), cwd=repo or self.repo, env=env)

    def sql(self, text, *a):
        c = sqlite3.connect(self.db, timeout=60)
        try: return c.execute(text, a).fetchall()
        finally: c.commit(); c.close()

    def head(self): return ["--head", self.sql("SELECT hash FROM events ORDER BY seq DESC LIMIT 1")[0][0]] if self.db.exists() else []
    def rows(self): return self.sql("SELECT execution_id, state FROM executions") if self.db.exists() else []
    def path(self, text): self.n += 1; f = self.tmp / f"f{self.n}.json"; f.write_text(text if isinstance(text, str) else json.dumps(text)); return f

    def protocol(self, how="run", n=2, *more, **change):
        return {"schema": "rsix.campaign_protocol.v2", "name": "probe-1", "kind": "rehearsal", "question": "Does the gate hold?", "target": {"entrypoint": "experiments/probe/probe.py", "arguments": [how, str(n), *more]},
                "compute_ceiling": {"max_task_runs": 10, "max_wall_seconds": 60}, "approver_key_sha256": hashlib.sha256(self.owner[1].encode()).hexdigest(), **change}

    def request(self, *a, **change):
        self.p = self.protocol(*a, **change); ok(self.cli("freeze", self.path(self.p))); return self.again(self.p["name"])

    def again(self, name): self.n += 1; to = self.tmp / f"r{self.n}.json"; ok(self.cli(*self.head(), "request", name, "--to", to)); return json.loads(to.read_text())

    def sign(self, request, key=None, identity="owner", seconds=900, now=None):
        key = key or self.owner; return signer.sign({**request, "approver_key_sha256": hashlib.sha256(key[1].encode()).hexdigest()}, key[0], identity, seconds, now)

    def token(self, *a, **change): return self.sign(self.request(*a, **change))
    def run(self, token, env=None): return self.cli(*self.head(), "run", self.path(token), env=env)
    def receipt(self): return json.loads(next(self.ledger.glob("runs/*/receipt.json")).read_text())
    def place(self): return next(self.ledger.glob("runs/*"))
    def export(self): self.n += 1; to = self.tmp / f"e{self.n}.json"; ok(self.cli(*self.head(), "export", "--to", to)); return json.loads(to.read_text())

    def verify(self, receipt=None, **change):
        """The verifier as a separate program, with all evidence unless one piece is replaced or taken away. Returns (exit code, answer)."""
        kw = {"trust": self.trust, "repo": self.repo, "protocol": self.p, "export": None, "files": self.place() / "repo", "log": self.place() / "output.txt", "witness_log": self.witness_log(), **change}; kw["export"] = kw["export"] if "export" in change else self.export(); args = []
        for k, v in kw.items():
            if v is None: continue
            if k == "witness_log": f = self.path("".join(json.dumps(e) + "\n" for e in v))
            else: f = v if k in ("repo", "files", "log", "commit") else self.path(v)
            args += ["--" + k.replace("_", "-"), f]
        r = sh(sys.executable, "-I", "-B", ROOT / "verification/campaign_receipt_verifier.py", "receipt", self.path(receipt or self.receipt()), *args, cwd=self.tmp); return r.returncode, json.loads(r.stdout)

    def refused(self, token, why, **kw):
        """Refused, and nothing was used up, started or left behind."""
        there = lambda: sorted(self.ledger.glob("runs/*")); before = self.rows(), there(); r = self.run(token, **kw)
        assert r.returncode == 3 and why in r.stderr, r.stdout + r.stderr; assert (self.rows(), there()) == before; return r.stderr


@pytest.fixture
def w(base, tmp_path):
    yield World(base, tmp_path)
    ok(sh("git", "reset", "-q", "--hard", base["commit"], cwd=base["repo"])); ok(sh("git", "clean", "-qfdx", cwd=base["repo"])); (base["repo"] / ".git/info/exclude").write_text("")
