"""Campaign authorization v2: the only place where a campaign starts.

The owner signs a token on another machine. `run` checks it, uses it up and records the start in one transaction, lets the witness sign the start
where the trust policy demands one, copies the approved commit into a new private folder and runs the approved program there. So the working tree,
planted files, old byte code and later edits are not what runs. The calculation checks everything again from inside (permit.py). The end is recorded
with a receipt that verification/campaign_receipt_verifier.py checks without this code.

Outside its reach: whoever administers this machine, or runs code with the same rights, can replace all of it. Against that only an approver and
a witness on other machines help, and they show it afterwards; they do not prevent it.
"""
from __future__ import annotations
import hashlib, json, math, os, re, resource, secrets, shlex, shutil, signal, sqlite3, subprocess, sys, tempfile, time, uuid
from contextlib import contextmanager
from pathlib import Path
from . import permit as P

ROOT, NoPermit = P.ROOT, P.NoPermit
MESSAGE, RECEIPT = "rsix.campaign_authorization.v2:", "rsix.campaign_receipt.v2"
REHEARSAL, DEV, CONFIRM = "RUN_REHEARSAL_CAMPAIGN", "RUN_DEV_CAMPAIGN", "RUN_CONFIRMATORY_CAMPAIGN"
KINDS = {"rehearsal": REHEARSAL, "exploratory": DEV, "confirmatory": CONFIRM}
REHEARSAL_LIMIT = {"max_task_runs": 5000, "max_wall_seconds": 600}
MAX_VALID, MAX_BYTES = 86400, 4_000_000
LABELS = {"AGI": "NOT ESTABLISHED", "RSI": "EXPERIMENTAL", "LEVEL_E": "NOT ESTABLISHED", "FULL_RSI_X_LOOP": "NOT ESTABLISHED", "INDEPENDENT_EXTERNAL_REPLICATIONS": 0}
NOT_CAMPAIGNS = ("scripts/", "verification/", "tests/", "improver/", "governance/")


def need(ok, why):
    if not ok:
        raise NoPermit(why)


def canon(x) -> bytes:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def digest(x) -> str:
    return hashlib.sha256(canon(x)).hexdigest()


# --- strict reading and the schemas
def read(raw: bytes):
    """JSON without duplicate names, NaN or excessive size. Anything ambiguous is refused."""
    def pairs(items):
        need(len({k for k, _ in items}) == len(items), "json_duplicate_name"); return dict(items)
    def bad(_):
        raise NoPermit("json_not_a_number")
    need(len(raw) <= MAX_BYTES, "json_too_large")
    try:
        x = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=bad); canon(x); return x      # what has no canonical form, like 1e999 or half a character, is refused
    except (ValueError, RecursionError) as exc:
        raise NoPermit("json_malformed") from exc


def fits_schema(x, s, at="") -> None:
    """The part of JSON Schema that our schemas use. An unknown keyword is an error, not ignored."""
    need(set(s) <= {"$schema", "title", "type", "const", "enum", "anyOf", "pattern", "minLength", "maxLength", "minimum", "maximum", "required", "properties", "additionalProperties", "items", "maxItems"}, "schema_keyword_unknown")
    same = lambda a, b: type(a) is type(b) and a == b
    if "anyOf" in s:
        for option in s["anyOf"]:
            try: return fits_schema(x, option, at)
            except NoPermit: pass
        raise NoPermit(f"schema:{at}")
    kinds = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None), "integer": int, "number": (int, float)}
    ok = ("type" not in s or (isinstance(x, kinds[s["type"]]) and (s["type"] not in ("integer", "number") or (type(x) is int or (type(x) is float and math.isfinite(x)))))) and ("const" not in s or same(x, s["const"])) and ("enum" not in s or any(same(x, e) for e in s["enum"]))
    if ok and isinstance(x, str): ok = ("pattern" not in s or re.search(s["pattern"].removesuffix("$") + (r"\Z" if s["pattern"].endswith("$") else ""), x)) and s.get("minLength", 0) <= len(x) <= s.get("maxLength", 10**6) and "\0" not in x
    if ok and type(x) in (int, float): ok = s.get("minimum", x) <= x <= s.get("maximum", x)
    if ok and isinstance(x, list): ok = len(x) <= s.get("maxItems", 10**6)
    need(ok, f"schema:{at or 'top'}")
    if isinstance(x, dict):
        need(set(s.get("required", [])) <= set(x), f"schema:{at or 'top'}:missing:{sorted(set(s.get('required', [])) - set(x))}"); more = s.get("additionalProperties", False)
        for k, v in x.items():
            need(k in s.get("properties", {}) or more, f"schema:{at or 'top'}:unknown_field"); fits_schema(v, s["properties"][k] if k in s.get("properties", {}) else more, f"{at}.{k}")
    if isinstance(x, list):
        for i, v in enumerate(x): fits_schema(v, s["items"], f"{at}[{i}]")


def schema(name):
    return json.loads((ROOT / f"governance/schemas/rsix.{name}.v2.schema.json").read_text())


def trust() -> dict:
    t = read((ROOT / "governance/trust.json").read_bytes())
    need(isinstance(t, dict) and set(t) == {"schema", "repository", "root_commit", "note", "witness_required_for", "confirmatory_programs", "revoked_authorizations", "approvers", "witnesses"} and t["schema"] == "rsix.trust.v2", "trust_file_invalid"); return t


def verify_ed25519(pem, message: bytes, signature: str) -> bool:
    if not re.fullmatch("[0-9a-f]{128}", str(signature)):
        return False
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); (d / "k").write_text(pem); (d / "m").write_bytes(message); (d / "s").write_bytes(bytes.fromhex(signature)); go = lambda *a: subprocess.run(["openssl", *a], capture_output=True, timeout=20)
        kind = go("pkey", "-pubin", "-in", str(d / "k"), "-noout", "-text")
        return kind.returncode == 0 and b"ED25519" in kind.stdout.upper() and go("pkeyutl", "-verify", "-pubin", "-inkey", str(d / "k"), "-rawin", "-in", str(d / "m"), "-sigfile", str(d / "s")).returncode == 0


# --- what will run
def git(*args, root=None, raw=False):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_NO_REPLACE_OBJECTS": "1"}
    run = subprocess.run(["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", *args], cwd=root or ROOT, capture_output=True, env=env, timeout=120)
    need(run.returncode == 0, f"git_failed:{args[0]}"); return run.stdout if raw else run.stdout.decode()


def blobs(commit) -> dict:
    """path -> git blob id of every file of the commit. Links and submodules are not supported."""
    out = {}
    for entry in git("ls-tree", "-rz", commit).split("\0"):
        if entry:
            meta, name = entry.split("\t", 1); mode, kind, blob = meta.split(); need(kind == "blob" and mode != "120000", f"unsupported_entry:{name}"); out[name] = blob
    return out


def blob_id(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def clean_commit():
    """(HEAD, manifest) if every file on disk is exactly the committed one. Contents are compared; git's own marks are not trusted."""
    commit = git("rev-parse", "HEAD").strip(); need(git("rev-list", "--max-parents=0", "HEAD").split() == [trust()["root_commit"]], "another_repository"); found = {}
    for name, blob in blobs(commit).items():
        path = ROOT / name; data = path.read_bytes() if path.is_file() and not path.is_symlink() else None
        need(data is not None and blob_id(data) == blob, f"file_differs_from_the_commit:{name}"); found[name] = hashlib.sha256(data).hexdigest()
    need(not git("status", "--porcelain", "-z", "--untracked-files=all").strip("\0"), "working_tree_not_clean")
    hidden = [n for n in git("ls-files", "-z", "--others", "--ignored", "--exclude-standard").split("\0") if n.endswith((".py", ".so", ".pth", ".sh"))]
    need(not hidden, f"ignored_program_files:{hidden[:3]}"); return commit, digest(found)


def snapshot(commit, target: Path) -> dict:
    """A private copy of the repository at the approved commit. Returns the SHA-256 of all its files."""
    target.parent.mkdir(parents=True, mode=0o700); listed = blobs(commit); found = {}
    git("clone", "-q", "--shared", "--no-checkout", "--template=", str(ROOT), str(target)); git("checkout", "-q", "--detach", commit, root=target)
    for path in target.rglob("*"):
        name = path.relative_to(target).as_posix()
        if path.is_file() and not name.startswith(".git/"):
            data = path.read_bytes(); need(not path.is_symlink() and name in listed and blob_id(data) == listed[name], f"copy_differs:{name}"); found[name] = hashlib.sha256(data).hexdigest()
    need(set(found) == set(listed), "copy_incomplete"); return found


def unguarded() -> list:
    """The program files that calculate without asking for a permit: the two frozen copies of the first engine. The list is checked by scripts/check_execution_paths.py."""
    try: return sorted(n for n, x in read((ROOT / "governance/execution_paths.json").read_bytes())["files"].items() if x["class"] == "UNPROTECTED")
    except (OSError, KeyError, TypeError, AttributeError) as exc: raise NoPermit("list_of_execution_paths_unusable") from exc


# --- protocols: an append-only list of digests
def check_protocol(p) -> str:
    fits_schema(p, schema("campaign_protocol"), "protocol"); name = p["target"]["entrypoint"]
    need((p["kind"] == "confirmatory") == p["name"].startswith("confirm-"), "protocol_name_and_kind_disagree"); check_ceiling(p["compute_ceiling"], KINDS[p["kind"]])
    need(not name.startswith(NOT_CAMPAIGNS) and name in blobs("HEAD") and (ROOT / name).resolve() == ROOT.resolve() / name, "not_a_campaign_program"); need(name not in unguarded(), "target_is_an_unguarded_engine_copy")
    need(p["kind"] != "confirmatory" or name in trust()["confirmatory_programs"], "program_not_fit_for_a_confirmatory_campaign"); return digest(p)


def check_ceiling(c, action):
    need(action != REHEARSAL or all(c[k] <= v for k, v in REHEARSAL_LIMIT.items()), "too_large_for_a_rehearsal")


def registry(folder):
    before, out, path = "0" * 64, [], Path(folder) / "registry.jsonl"
    for line in path.read_bytes().splitlines() if path.exists() else []:
        e = read(line); need(isinstance(e, dict) and set(e) == {"name", "protocol_sha256", "before", "sha256"} and e["before"] == before and digest({k: v for k, v in e.items() if k != "sha256"}) == e["sha256"], "registry_damaged")
        before = e["sha256"]; out.append(e)
    return out, before


def freeze(folder, p) -> str:
    """Record a protocol. This gives no right to run anything. A name is used once."""
    folder = outside(folder); sha = check_protocol(p); entries, before = registry(folder); old = next((e for e in entries if e["name"] == p["name"]), None)
    if old:
        need(old["protocol_sha256"] == sha, "frozen_protocol_cannot_change"); return sha
    (folder / "protocols").mkdir(parents=True, exist_ok=True, mode=0o700); (folder / "protocols" / f"{p['name']}.json").write_bytes(canon(p)); body = {"name": p["name"], "protocol_sha256": sha, "before": before}
    with open(folder / "registry.jsonl", "ab") as f:
        f.write(canon({**body, "sha256": digest(body)}) + b"\n"); f.flush(); os.fsync(f.fileno())
    return sha


def frozen(folder, name):
    entries, head = registry(folder); e = next((e for e in entries if e["name"] == name), None); need(e, "protocol_not_frozen"); path = Path(folder) / "protocols" / f"{name}.json"
    need(path.is_file(), "frozen_protocol_missing"); p = read(path.read_bytes()); need(check_protocol(p) == e["protocol_sha256"] and p["name"] == name, "frozen_protocol_changed"); return p, e["protocol_sha256"], head


def outside(folder) -> Path:
    folder = Path(folder).resolve(); need(ROOT.resolve() not in [folder, *folder.parents], "ledger_inside_the_repository"); return folder


# --- the token
def check_token(t, now=None):
    """Form, hashes and time. The signature is separate; whether the token fits this run is decided in `fits`."""
    need(isinstance(t, dict) and t.get("schema") == "rsix.campaign_authorization.v2", "unknown_authorization_version"); fits_schema(t, schema("campaign_authorization"), "token"); v = t["validity"]
    need(digest({k: x for k, x in t.items() if k not in ("payload_sha256", "signature")}) == t["payload_sha256"], "payload_hash_mismatch"); need(t["signature"]["signed_message"] == MESSAGE + t["payload_sha256"], "signed_message_mismatch"); check_ceiling(t["binding"]["compute_ceiling"], t["action_type"])
    if now is not None:
        need(v["issued_at_utc"] <= now + v["max_clock_skew_seconds"], "issued_in_the_future"); need(0 < v["expires_at_utc"] - v["issued_at_utc"] <= MAX_VALID, "valid_for_too_long"); need(now <= v["expires_at_utc"], "expired")


def key_id(k) -> str:
    return hashlib.sha256(str(k.get("public_key_pem")).encode()).hexdigest()


def check_signature(t):
    """With the approver's key in the committed trust file. A key given by whoever starts the run is never used."""
    a, trusted = t["approver"], trust(); k = next((k for k in trusted["approvers"] if k.get("identity") == a["identity"] and key_id(k) == a["public_key_sha256"]), None)
    need(k, "approver_not_trusted"); need(k.get("status") == "active", "approver_key_retired_or_revoked"); need(t["action_type"] in k.get("actions", []), "key_may_not_approve_this_action"); need(t["authorization_id"] not in trusted["revoked_authorizations"], "authorization_revoked")
    need(verify_ed25519(k["public_key_pem"], t["signature"]["signed_message"].encode(), t["signature"]["signature_hex"]), "signature_invalid")


# --- the witness
def required_witness(action):
    """What the token has to say about the witness: exactly one active witness key where the policy demands one."""
    t = trust(); active = [w for w in t["witnesses"] if w.get("status") == "active"]
    if action not in t["witness_required_for"]:
        return None
    need(len(active) == 1, "witness_needed_but_not_configured"); return {"identity": active[0]["identity"], "public_key_sha256": key_id(active[0])}


def check_witness(token, entry, head):
    """The witness named in the token signed exactly this ledger head."""
    w = token["binding"]["witness"]
    if w is None:
        return
    need(isinstance(entry, dict), "not_witnessed"); need(entry.get("ledger_id") == token["binding"]["ledger_id"] and entry.get("kind") == "checkpoint" and entry.get("head") == head, "witness_entry_mismatch")
    k = next((k for k in trust()["witnesses"] if k.get("status") == "active" and k.get("identity") == w["identity"] and key_id(k) == w["public_key_sha256"]), None)
    need(k and verify_ed25519(k["public_key_pem"], canon({x: y for x, y in entry.items() if x != "signature"}), str(entry.get("signature"))), "witness_signature_invalid")


def checkpoint(ledger, token) -> dict:
    """Tell the witness everything new and get its signature. It refuses a history that does not continue the one it knows."""
    command = shlex.split(os.environ.get("RSIX_CAMPAIGN_WITNESS_COMMAND", "")); need(command, "witness_needed")
    def ask(q):
        try:
            return read(subprocess.run(command, input=canon(q), capture_output=True, timeout=60).stdout)
        except (OSError, subprocess.SubprocessError) as exc:
            raise NoPermit("witness_unavailable") from exc
    _, head, rows = ledger.read(); known = ask({"ask": "latest", "ledger_id": ledger.id}); need(isinstance(known, dict) and type(known.get("seq")) is int, "witness_unavailable")
    reply = ask({"ask": "checkpoint", "ledger_id": ledger.id, "events": [dict(r) for r in rows[known["seq"]:]], "seq": len(rows), "head": head}); need(isinstance(reply, dict) and reply.get("ok") is True, f"witness_refused:{reply.get('refused') if isinstance(reply, dict) else None}")
    check_witness(token, reply.get("entry"), head); return reply["entry"]


# --- the ledger
END = "('COMPLETED','FAILED','INTERRUPTED','UNKNOWN')"
GUARDS = [("token_new", "tokens", "INSERT", "NEW.status <> 'ISSUED' OR EXISTS (SELECT 1 FROM tokens t WHERE t.authorization_id = NEW.authorization_id OR t.nonce = NEW.nonce)"),
          ("token_change", "tokens", "UPDATE", "NOT (OLD.status = 'ISSUED' AND NEW.status = 'CONSUMED') OR NEW.token_json IS NOT OLD.token_json OR NEW.nonce IS NOT OLD.nonce OR NEW.authorization_id IS NOT OLD.authorization_id"),
          ("token_delete", "tokens", "DELETE", "1"), ("run_delete", "executions", "DELETE", "1"), ("event_delete", "events", "DELETE", "1"), ("event_change", "events", "UPDATE", "1"),
          ("run_new", "executions", "INSERT", "NEW.state <> 'STARTED' OR EXISTS (SELECT 1 FROM executions e WHERE e.execution_id = NEW.execution_id OR e.authorization_id = NEW.authorization_id OR e.campaign_id = NEW.campaign_id)"),
          ("run_change", "executions", "UPDATE", f"OLD.state <> 'STARTED' OR NEW.execution_id IS NOT OLD.execution_id OR NEW.authorization_id IS NOT OLD.authorization_id OR NEW.campaign_id IS NOT OLD.campaign_id OR NEW.owner IS NOT OLD.owner OR (OLD.witness_json IS NOT NULL AND NEW.witness_json IS NOT OLD.witness_json) OR (NEW.state IN {END}) <> (NEW.receipt_json IS NOT NULL)"),
          ("event_new", "events", "INSERT", "NEW.seq <> (SELECT COUNT(*) FROM events) + 1"), ("meta_change", "meta", "UPDATE", "1"), ("meta_delete", "meta", "DELETE", "1")]
DDL = ["CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID",
       "CREATE TABLE tokens (authorization_id TEXT PRIMARY KEY, nonce TEXT NOT NULL UNIQUE, status TEXT NOT NULL CHECK (status IN ('ISSUED','CONSUMED')), token_json TEXT NOT NULL) WITHOUT ROWID",
       f"CREATE TABLE executions (execution_id TEXT PRIMARY KEY, authorization_id TEXT NOT NULL UNIQUE REFERENCES tokens, campaign_id TEXT NOT NULL UNIQUE, state TEXT NOT NULL CHECK (state = 'STARTED' OR state IN {END}), owner TEXT NOT NULL, witness_json TEXT, receipt_json TEXT) WITHOUT ROWID",
       "CREATE TABLE events (seq INTEGER PRIMARY KEY, body_json TEXT NOT NULL, prev TEXT NOT NULL UNIQUE, hash TEXT NOT NULL UNIQUE)",
       *[f"CREATE TRIGGER {n} BEFORE {e} ON {t} WHEN {w} BEGIN SELECT RAISE(ABORT, 'forbidden:{n}'); END" for n, t, e, w in GUARDS]]


def check_history(conn):
    """The tables must say exactly what the hash-chained history says. Returns (ledger id, last hash, events)."""
    need([r[0] for r in conn.execute("PRAGMA integrity_check")] == ["ok"], "ledger_file_damaged")        # a damaged index could switch off a UNIQUE rule
    need(sorted(r[0] for r in conn.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL")) == sorted(DDL), "ledger_structure_changed")
    rows, head, tokens, runs, ledger = conn.execute("SELECT * FROM events ORDER BY seq").fetchall(), "0" * 64, {}, {}, None
    for i, r in enumerate(rows, 1):
        need(r["seq"] == i and r["prev"] == head and hashlib.sha256((r["prev"] + r["body_json"]).encode()).hexdigest() == r["hash"], "ledger_history_damaged"); head, b = r["hash"], json.loads(r["body_json"]); need(b["seq"] == i and (b["event"] == "CREATE") == (i == 1), "ledger_history_damaged")
        if b["event"] == "CREATE": ledger = b["ledger_id"]
        elif b["event"] == "START": need(b["authorization_id"] not in tokens and b["execution_id"] not in runs, "ledger_history_damaged"); tokens[b["authorization_id"]] = b["payload_sha256"]; runs[b["execution_id"]] = ["STARTED", None, b["authorization_id"], b["campaign_id"], b["owner"]]
        elif b["event"] == "FINISH": need(runs[b["execution_id"]][0] == "STARTED", "ledger_history_damaged"); runs[b["execution_id"]][:2] = [b["state"], b["receipt"]]
        else: need(b["event"] == "REVOKE", "ledger_history_damaged")
    need(ledger and [tuple(r) for r in conn.execute("SELECT * FROM meta")] == [("ledger_id", ledger)], "ledger_history_damaged"); stored = {}
    for r in conn.execute("SELECT * FROM tokens"):
        t = json.loads(r["token_json"]); check_token(t); need(r["status"] == "CONSUMED" and t["authorization_id"] == r["authorization_id"] and t["nonce"] == r["nonce"], "ledger_tables_changed"); stored[r["authorization_id"]] = t["payload_sha256"]
    done = {}
    for r in conn.execute("SELECT * FROM executions"):
        receipt = json.loads(r["receipt_json"]) if r["receipt_json"] else None; need(receipt is None or digest({k: v for k, v in receipt.items() if k != "receipt_hash"}) == receipt["receipt_hash"], "ledger_tables_changed")
        done[r["execution_id"]] = [r["state"], receipt and receipt["receipt_hash"], r["authorization_id"], r["campaign_id"], r["owner"]]
    need(stored == tokens and done == runs, "ledger_tables_changed"); return ledger, head, rows


class Ledger:
    """SQLite, one file, full synchronisation: a committed change survives a crash of the program or the machine as far as the disk keeps its promises."""

    def __init__(self, folder, expected_head=None):
        self.folder = outside(folder); self.path = self.folder / "campaigns.sqlite3"
        if not self.path.exists():
            need(not expected_head, "ledger_missing"); self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self._conn() as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master").fetchone():
                need(not expected_head and not (self.folder / "runs").exists(), "ledger_missing"); conn.execute("BEGIN IMMEDIATE")
                if not conn.execute("SELECT 1 FROM sqlite_master").fetchone():
                    for s in DDL: conn.execute(s)
                    ledger = uuid.uuid4().hex; conn.execute("INSERT INTO meta VALUES ('ledger_id', ?)", (ledger,)); self._event(conn, "CREATE", ledger_id=ledger)
                conn.execute("COMMIT")
        self.id, self.head, _ = self.read(); need(not expected_head or expected_head == self.head, "ledger_is_not_in_the_expected_state")

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path, timeout=60, isolation_level=None); conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA synchronous=FULL"); conn.execute("PRAGMA foreign_keys=ON"); yield conn
        except (sqlite3.Error, ValueError, KeyError, TypeError) as exc:
            raise NoPermit(f"ledger_refused:{exc}") from exc
        finally:
            conn.close()

    @contextmanager
    def change(self):
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                _, head, rows = check_history(conn); yield conn, head, rows; conn.execute("COMMIT")
            except BaseException:
                if conn.in_transaction: conn.execute("ROLLBACK")
                raise
            self.head = conn.execute("SELECT hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()[0]

    @staticmethod
    def _event(conn, event, **body):
        last = conn.execute("SELECT seq, hash FROM events ORDER BY seq DESC LIMIT 1").fetchone(); seq, prev = (last["seq"] + 1, last["hash"]) if last else (1, "0" * 64)
        text = canon({"seq": seq, "event": event, "time": int(time.time()), **body}).decode(); conn.execute("INSERT INTO events VALUES (?,?,?,?)", (seq, text, prev, hashlib.sha256((prev + text).encode()).hexdigest()))

    def read(self):
        with self._conn() as conn:
            conn.execute("BEGIN"); return check_history(conn)

    def runs(self):
        with self._conn() as conn: return [dict(r) for r in conn.execute("SELECT * FROM executions JOIN tokens USING (authorization_id)")]

    def revoke(self, authorization_id):
        """Only takes a right away, so it needs no signature. It also moves the ledger, so every token requested earlier stops fitting."""
        need(re.fullmatch("auth-[0-9a-f]{32}", authorization_id), "bad_authorization_id")
        with self.change() as (conn, _, _): self._event(conn, "REVOKE", authorization_id=authorization_id)

    def start(self, token, execution) -> str:
        """Use up the token and record the start: both or neither."""
        with self.change() as (conn, head, rows):
            need(not any((b := json.loads(r["body_json"]))["event"] == "REVOKE" and b["authorization_id"] == token["authorization_id"] for r in rows), "authorization_revoked")
            need(head == token["binding"]["expected_ledger_head"], "binding_mismatch:expected_ledger_head"); need(int(time.time()) <= token["validity"]["expires_at_utc"], "expired")
            conn.execute("INSERT INTO tokens VALUES (?,?,'ISSUED',?)", (token["authorization_id"], token["nonce"], canon(token).decode()))
            need(conn.execute("UPDATE tokens SET status='CONSUMED' WHERE authorization_id=? AND status='ISSUED'", (token["authorization_id"],)).rowcount == 1, "token_already_used"); owner = P.identity(os.getpid())
            conn.execute("INSERT INTO executions VALUES (?,?,?,'STARTED',?,NULL,NULL)", (execution, token["authorization_id"], token["campaign_id"], owner))
            self._event(conn, "START", execution_id=execution, authorization_id=token["authorization_id"], payload_sha256=token["payload_sha256"], campaign_id=token["campaign_id"], owner=owner)
        return self.head

    def witnessed(self, execution, entry):
        with self._conn() as conn: need(conn.execute("UPDATE executions SET witness_json=? WHERE execution_id=? AND state='STARTED'", (canon(entry).decode(), execution)).rowcount == 1, "execution_not_open")

    def finish(self, execution, receipt):
        fits_schema(receipt, schema("campaign_receipt"), "receipt"); state = receipt["execution_accounting"]["terminal_state"]
        with self.change() as (conn, _, _):
            need(conn.execute("UPDATE executions SET state=?, receipt_json=? WHERE execution_id=? AND state='STARTED'", (state, canon(receipt).decode(), execution)).rowcount == 1, "execution_not_open")
            self._event(conn, "FINISH", execution_id=execution, state=state, receipt=receipt["receipt_hash"])
        return self.head

    def recover(self):
        """A start whose launcher is gone gets the end UNKNOWN. It is never continued or repeated. A receipt that was not written out yet is written."""
        out = []
        for r in self.runs():
            place = self.folder / "runs" / r["execution_id"]
            if r["state"] == "STARTED" and not P.alive(r["owner"]):
                start = next(json.loads(e["body_json"]) | {"hash": e["hash"]} for e in self.read()[2] if json.loads(e["body_json"]).get("execution_id") == r["execution_id"])
                receipt = make_receipt(json.loads(r["token_json"]), r["execution_id"], start["hash"], json.loads(r["witness_json"] or "null"), start["time"], "UNKNOWN", None, "launcher_gone", None, None, None, {})
                try: self.finish(r["execution_id"], receipt)
                except NoPermit as exc:
                    if "execution_not_open" in str(exc): continue                 # someone else recorded the end in the meantime
                    raise
                r = {**r, "receipt_json": canon(receipt).decode()}; out.append(r["execution_id"])
            if r["receipt_json"] and not (place / "receipt.json").exists():
                place.mkdir(parents=True, exist_ok=True, mode=0o700); (place / "receipt.json").write_text(r["receipt_json"] + "\n")
        return out


# --- request, start, end
def request(folder, name, head=None) -> dict:
    """What the owner has to sign. It has no effect."""
    commit, code = clean_commit(); ledger = Ledger(folder, head); ledger.recover(); p, sha, registry_head = frozen(folder, name); t = trust(); action = KINDS[p["kind"]]
    return {"schema": "rsix.campaign_authorization.v2", "campaign_id": name, "action_type": action, "approver_key_sha256": p["approver_key_sha256"], "question": p["question"],
            "binding": {"repository": t["repository"], "root_commit": t["root_commit"], "commit_sha": commit, "require_clean_worktree": True, "code_manifest_sha256": code, "protocol_sha256": sha, "protocol_registry_head": registry_head,
                        "ledger_id": ledger.id, "expected_ledger_head": ledger.head, "target": p["target"], "compute_ceiling": p["compute_ceiling"], "witness": required_witness(action)}}


def fits(token, folder, ledger):
    """Every binding of the token against what is really here. The token's words are compared, never used."""
    need(token["action_type"] in KINDS.values(), "action_type_mismatch"); real = request(folder, token["campaign_id"], None); need(real["action_type"] == token["action_type"], "action_type_mismatch")
    need(token["approver"]["public_key_sha256"] == real["approver_key_sha256"], "not_the_approver_named_in_the_protocol")
    for key, value in real["binding"].items(): need(canon(token["binding"][key]) == canon(value), f"binding_mismatch:{key}")
    need(token["campaign_id"] not in {r["campaign_id"] for r in ledger.runs()}, "campaign_already_ran")


def written(folder, before):
    """Every file that the program created, changed or deleted, with its hash."""
    out = {}
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        if name == ".git" or name.startswith(".git/"): continue
        if path.is_symlink(): out[name] = "symlink:" + hashlib.sha256(os.readlink(path).encode()).hexdigest()
        elif path.is_file() and before.get(name) != (h := hashlib.sha256(path.read_bytes()).hexdigest()): out[name] = h
    return {**out, **{n: "deleted" for n in before if not (folder / n).exists()}}


def make_receipt(token, execution, start_head, witness, started, state, code, stopped, used, outputs, log, detail) -> dict:
    limit = token["binding"]["compute_ceiling"]["max_task_runs"]; delta, verdict = detail.get("rename_delta"), detail.get("verdict")
    body = {"schema": RECEIPT, "receipt_id": f"rcpt-{uuid.uuid4().hex}", "execution_id": execution, "campaign_id": token["campaign_id"], "action_type": token["action_type"],
            "authorization_ref": {"authorization_id": token["authorization_id"], "payload_sha256": token["payload_sha256"], "approver_identity": token["approver"]["identity"], "approver_key_sha256": token["approver"]["public_key_sha256"]},
            "provenance": {"binding": token["binding"], "git_status_clean": True, "ledger_head_after_start": start_head, "witness_start_entry": witness, "witness_on_another_host": "NOT VERIFIED" if token["binding"]["witness"] else "NO WITNESS"},
            "execution_accounting": {"started_at_utc": int(started), "finished_at_utc": max(int(time.time()), int(started)), "terminal_state": state, "exit_code": code, "stopped": stopped, "task_runs": None if used is None else min(used, limit),
                                     "within_compute_ceiling": None if used is None else used <= limit, "rename_delta": delta if type(delta) is float and math.isfinite(delta) else None},
            "outputs": {"files": outputs, "log_sha256": log, "verdict": verdict if isinstance(verdict, str) and 0 < len(verdict) <= 200 else None}, "epistemic_labels": LABELS}
    return {**body, "receipt_hash": digest(body)}


def _cpu() -> dict:
    try: found = re.search(r"^model name\s*:\s*(.+)$", Path("/proc/cpuinfo").read_text(), re.M)
    except OSError: found = None
    return {"cpu_model": found[1].strip()} if found else {}


def _child(launcher):
    """In the new process, before the program: die with the launcher."""
    import ctypes
    ctypes.CDLL(None).prctl(1, signal.SIGKILL)
    if os.getppid() != launcher: os._exit(9)


def run(folder, token, head=None):
    """Check, use up the token, run the approved program once, record the end. Returns (receipt, ledger head).
    The private copy that runs is the approved commit without the unguarded engine copies: their work would not be counted. Their hashes stay in the token's file list."""
    check_token(token, int(time.time())); need(token["action_type"] in KINDS.values(), "action_type_mismatch"); check_signature(token); b = token["binding"]
    ledger = Ledger(folder, head); ledger.recover(); fits(token, folder, ledger)
    if b["witness"]: checkpoint(ledger, token)                                  # an older copy of the ledger is refused here, before anything is used up
    execution = f"exec-{token['campaign_id']}-{secrets.token_hex(8)}"; place = ledger.folder / "runs" / execution; repo = place / "repo"
    try:
        files = snapshot(b["commit_sha"], repo); need(digest(files) == b["code_manifest_sha256"], "binding_mismatch:code_manifest_sha256"); without = unguarded(); [(repo / n).unlink(missing_ok=True) for n in without]; files = {n: h for n, h in files.items() if n not in without}; (place / "meter").touch(mode=0o600); started, start_head = time.time(), ledger.start(token, execution)
    except BaseException:
        if not any(r["execution_id"] == execution for r in ledger.runs()): shutil.rmtree(place, ignore_errors=True)      # nothing was used up and nothing ran
        raise
    entry = code = why = None; spent = resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        if b["witness"]: entry = checkpoint(ledger, token); ledger.witnessed(execution, entry)
        env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "LC_ALL", "TZ")} | {"RSIX_CAMPAIGN_LEDGER": str(ledger.folder), "RSIX_CAMPAIGN_RUN": execution, "TMPDIR": str(place)}; me = os.getpid()
        with open(place / "output.txt", "wb") as log:
            child = subprocess.Popen([sys.executable, "-B", "-s", str(repo / b["target"]["entrypoint"]), *b["target"]["arguments"]], cwd=repo, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True, preexec_fn=lambda: _child(me))
            try: code = child.wait(timeout=b["compute_ceiling"]["max_wall_seconds"])
            except subprocess.TimeoutExpired: why = "wall_time_reached"
            except KeyboardInterrupt: why = "stopped_by_hand"
            finally:
                try: os.killpg(child.pid, signal.SIGKILL)                       # also workers that outlived their parent
                except ProcessLookupError: pass
                code = child.wait() if code is None else code
    except (NoPermit, OSError, subprocess.SubprocessError) as exc:
        why = f"not_started:{exc}"[:300]
    now = resource.getrusage(resource.RUSAGE_CHILDREN); (place / "measured.json").write_bytes(canon({"cpu_seconds": round(now.ru_utime + now.ru_stime - spent.ru_utime - spent.ru_stime, 3), "largest_process_bytes": now.ru_maxrss * 1024, "cpu_count": os.cpu_count() or 0, **_cpu()}) + b"\n")
    used = (place / "meter").stat().st_size; within = used <= b["compute_ceiling"]["max_task_runs"]; detail = {}
    state = "INTERRUPTED" if why or (code is not None and code < 0) else "COMPLETED" if code == 0 and within else "FAILED"
    try: detail = read((repo / "campaign_result.json").read_bytes())
    except (OSError, NoPermit): pass
    receipt = make_receipt(token, execution, start_head, entry, started, state, code, why, used, written(repo, files), hashlib.sha256((place / "output.txt").read_bytes()).hexdigest() if (place / "output.txt").exists() else None, detail if isinstance(detail, dict) and state == "COMPLETED" else {})
    end = ledger.finish(execution, receipt); (place / "receipt.json").write_bytes(canon(receipt) + b"\n")
    if b["witness"]:
        try: (place / "witness_finish.json").write_bytes(canon(checkpoint(ledger, token)) + b"\n")
        except NoPermit as exc: print(f"the end is not witnessed yet: {exc}", file=sys.stderr)
    return receipt, end


def export(folder, head=None) -> dict:
    ledger = Ledger(folder, head); _, last, rows = ledger.read(); runs = ledger.runs()
    return {"schema": "rsix.campaign_ledger_export.v2", "ledger_id": ledger.id, "head": last, "events": [dict(r) for r in rows], "tokens": [json.loads(r["token_json"]) for r in runs], "receipts": [json.loads(r["receipt_json"]) for r in runs if r["receipt_json"]]}
