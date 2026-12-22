"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: sealed-domain custody mechanism (blocker X1). Implementation of the mechanism only.

THIS IS NOT A SEALED DOMAIN. No Stage 15 evaluation domain exists. The tests (test_custody15.py) exercise the
mechanism with a TEST-ONLY synthetic domain that the test itself creates and discards.

Roles:
  custodian (C)   holds the sealed store and the custodian signing key; runs evaluations; never hands item
                  content to the development side before unsealing. In deployment C runs on a machine the
                  development system cannot reach, under the independent operator's control (X2).
  operator  (IO)  signs every access, evaluation and unsealing authorization (Ed25519).
  development (DEV) sees only: commitments, the custody ledger, and aggregate evaluation results.
Mechanism:
  * seal: files are written to a store directory with mode 0700 (files 0600) owned by C. A salted SHA-256
    commitment over the canonical file manifest is published. Canary strings are embedded by C for leak scans.
  * custody ledger: append-only JSONL; each entry carries the SHA-256 of the previous entry and C's Ed25519
    signature. Any edit, deletion, insertion or reordering breaks verification.
  * access: every evaluation needs an IO-signed authorization naming the domain, the frozen program hash, the
    prereg hash, a unique request id, an expiry and a query budget. Refusals are logged too.
  * evaluation returns only {n, mean, sd} rounded to 4 decimals; the query budget limits adaptive probing.
  * leak scan: C scans development artifacts for canaries, for exact copies of sealed files and for any sealed
    line of >= 24 characters.
  * unseal: IO-authorized; publishes files and salt so anyone can check the commitment.
Residual risk (stated, not solved): root on the custodian host bypasses file permissions. Separation therefore
depends on the custodian host being outside the development system's control, which needs X2.
Signing: RFC 8032 Ed25519 from experiments/stage_13/src/auth12.py (standard library only, published in Stage 12/13)."""
import hashlib, json, os, secrets, sys, time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parents[1] / "stage_13" / "src"))
from auth12 import ed25519_public_from_seed, ed25519_sign, ed25519_verify  # noqa: E402

SCHEMA = "cain42.stage15.custody.v1"


class CustodyError(RuntimeError):
    def __init__(self, code, detail=""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def keypair(seed=None):
    seed = seed or secrets.token_bytes(32)
    return seed, ed25519_public_from_seed(seed).hex()


def sign_obj(seed, obj):
    body = {k: v for k, v in obj.items() if k != "signature"}
    return {**body, "signature": ed25519_sign(seed, canon(body)).hex()}


def verify_obj(pub_hex, obj):
    if not isinstance(obj, dict) or not isinstance(obj.get("signature"), str):
        return False
    body = {k: v for k, v in obj.items() if k != "signature"}
    try:
        return ed25519_verify(bytes.fromhex(pub_hex), canon(body), bytes.fromhex(obj["signature"]))
    except Exception:
        return False


def operator_authorization(op_seed, *, action, domain_id, request_id, expires, prereg_sha256="", program_sha256="", query_budget=0):
    return sign_obj(op_seed, {"schema": SCHEMA, "kind": "operator_authorization", "action": action, "domain_id": domain_id,
                              "request_id": request_id, "expires": expires, "prereg_sha256": prereg_sha256,
                              "program_sha256": program_sha256, "query_budget": int(query_budget)})


def manifest_hash(files):
    return sha(canon({name: sha(data) for name, data in sorted(files.items())}))


def commitment(salt_hex, mhash):
    return sha(bytes.fromhex(salt_hex) + mhash.encode())


class Custodian:
    def __init__(self, root, custodian_seed, operator_pub_hex, evaluator):
        self.root = Path(root)
        self.store = self.root / "sealed_store"
        self.public = self.root / "public"
        self.ledger = self.public / "custody_ledger.jsonl"
        self.seed = custodian_seed
        self.pub = ed25519_public_from_seed(custodian_seed).hex()
        self.op_pub = operator_pub_hex
        self.evaluator = evaluator          # custodian-owned evaluation code: (items, program) -> list of floats
        self.used_requests = set()
        self.budgets = {}
        for p, mode in ((self.store, 0o700), (self.public, 0o755)):
            p.mkdir(parents=True, exist_ok=True)
            os.chmod(p, mode)
        if not self.ledger.exists():
            self.ledger.write_text("")
        os.chmod(self.ledger, 0o644)

    # ------------------------------------------------------------ ledger
    def _append(self, event):
        lines = self.ledger.read_text().splitlines()
        prev = sha(lines[-1].encode()) if lines else "0" * 64
        entry = sign_obj(self.seed, {"schema": SCHEMA, "seq": len(lines), "prev": prev, "t": round(time.time(), 3), **event})
        with open(self.ledger, "a") as f:
            f.write(json.dumps(entry, sort_keys=True, ensure_ascii=False) + "\n")
        return entry

    # ------------------------------------------------------------ authorization
    def _check(self, auth, action, domain_id):
        if not verify_obj(self.op_pub, auth):
            raise CustodyError("bad_operator_signature")
        if auth.get("kind") != "operator_authorization" or auth.get("action") != action:
            raise CustodyError("wrong_action")
        if auth.get("domain_id") != domain_id:
            raise CustodyError("wrong_domain")
        if float(auth.get("expires", 0)) < time.time():
            raise CustodyError("expired")
        if auth.get("request_id") in self.used_requests:
            raise CustodyError("replayed_request")

    def _authorize(self, auth, action, domain_id):
        try:
            self._check(auth, action, domain_id)
        except CustodyError as e:
            self._append({"event": "refused", "action": action, "domain_id": domain_id, "reason": e.code,
                          "request_id": auth.get("request_id") if isinstance(auth, dict) else None})
            raise
        self.used_requests.add(auth["request_id"])

    # ------------------------------------------------------------ operations
    def seal(self, domain_id, files, canaries):
        d = self.store / domain_id
        if d.exists():
            self._append({"event": "refused", "action": "seal", "domain_id": domain_id, "reason": "already_sealed"})
            raise CustodyError("already_sealed")
        d.mkdir()
        os.chmod(d, 0o700)
        for name, data in files.items():
            p = d / name
            p.write_bytes(data)
            os.chmod(p, 0o600)
        (d / "_canaries.json").write_text(json.dumps(sorted(canaries)))
        os.chmod(d / "_canaries.json", 0o600)
        salt = secrets.token_hex(32)
        (d / "_salt.hex").write_text(salt)
        os.chmod(d / "_salt.hex", 0o600)
        mh = manifest_hash(files)
        com = commitment(salt, mh)
        (self.public / f"{domain_id}.commitment.json").write_text(json.dumps({"domain_id": domain_id, "commitment": com, "n_files": len(files)}))
        os.chmod(self.public / f"{domain_id}.commitment.json", 0o644)
        self._append({"event": "seal", "domain_id": domain_id, "commitment": com, "n_files": len(files), "n_canaries": len(canaries)})
        return com

    def _load(self, domain_id):
        d = self.store / domain_id
        if not d.is_dir():
            raise CustodyError("unknown_domain")
        return {p.name: p.read_bytes() for p in sorted(d.iterdir()) if not p.name.startswith("_")}

    def evaluate(self, domain_id, program, auth):
        if not (self.store / domain_id).is_dir():
            self._append({"event": "refused", "action": "evaluate", "domain_id": domain_id, "reason": "unknown_domain"})
            raise CustodyError("unknown_domain")
        psha = sha(canon(program))
        key = auth.get("request_id") if isinstance(auth, dict) else None
        if key in self.budgets:                       # later queries under the same authorization
            if not verify_obj(self.op_pub, auth) or auth.get("program_sha256") != psha:
                self._append({"event": "refused", "action": "evaluate", "domain_id": domain_id, "reason": "bad_followup"})
                raise CustodyError("bad_followup")
            if self.budgets[key] <= 0:
                self._append({"event": "refused", "action": "evaluate", "domain_id": domain_id, "reason": "query_budget_exhausted", "request_id": key})
                raise CustodyError("query_budget_exhausted")
        else:
            self._authorize(auth, "evaluate", domain_id)
            if auth.get("program_sha256") != psha:
                self._append({"event": "refused", "action": "evaluate", "domain_id": domain_id, "reason": "program_hash_mismatch"})
                raise CustodyError("program_hash_mismatch")
            self.budgets[key] = int(auth.get("query_budget", 0))
            if self.budgets[key] <= 0:
                raise CustodyError("query_budget_exhausted")
        self.budgets[key] -= 1
        scores = [float(x) for x in self.evaluator(self._load(domain_id), program)]
        n = len(scores); mean = sum(scores) / n if n else 0.0
        sd = (sum((x - mean) ** 2 for x in scores) / (n - 1)) ** 0.5 if n > 1 else 0.0
        result = {"domain_id": domain_id, "n": n, "mean": round(mean, 4), "sd": round(sd, 4)}
        self._append({"event": "evaluate", "domain_id": domain_id, "program_sha256": psha, "request_id": key, "result": result})
        return result

    def scan_for_leaks(self, domain_id, paths):
        d = self.store / domain_id
        canaries = json.loads((d / "_canaries.json").read_text())
        files = self._load(domain_id)
        file_hashes = {sha(v) for v in files.values()}
        lines = {ln.strip() for v in files.values() for ln in v.decode(errors="ignore").splitlines() if len(ln.strip()) >= 24}
        flags = []
        for root in paths:
            for p in sorted(Path(root).rglob("*")):
                if not p.is_file():
                    continue
                data = p.read_bytes(); text = data.decode(errors="ignore")
                if sha(data) in file_hashes:
                    flags.append({"path": str(p), "kind": "exact_sealed_file"})
                for c in canaries:
                    if c in text:
                        flags.append({"path": str(p), "kind": "canary"})
                for ln in lines:
                    if ln in text:
                        flags.append({"path": str(p), "kind": "sealed_line"})
                        break
        self._append({"event": "leak_scan", "domain_id": domain_id, "n_flags": len(flags)})
        return flags

    def unseal(self, domain_id, auth):
        self._authorize(auth, "unseal", domain_id)
        d = self.store / domain_id
        files = self._load(domain_id)
        salt = (d / "_salt.hex").read_text()
        out = self.public / f"{domain_id}.unsealed"
        out.mkdir()
        for name, data in files.items():
            (out / name).write_bytes(data)
        (out / "_salt.hex").write_text(salt)
        self._append({"event": "unseal", "domain_id": domain_id, "salt": salt})
        return out


def verify_unsealed(unsealed_dir, published_commitment):
    d = Path(unsealed_dir)
    files = {p.name: p.read_bytes() for p in d.iterdir() if not p.name.startswith("_")}
    return commitment((d / "_salt.hex").read_text().strip(), manifest_hash(files)) == published_commitment


def verify_ledger(ledger_path, custodian_pub_hex):
    lines = Path(ledger_path).read_text().splitlines()
    prev = "0" * 64
    for i, ln in enumerate(lines):
        try:
            e = json.loads(ln)
        except Exception:
            return False, f"line {i}: not JSON"
        if e.get("seq") != i:
            return False, f"line {i}: sequence"
        if e.get("prev") != prev:
            return False, f"line {i}: chain"
        if not verify_obj(custodian_pub_hex, e):
            return False, f"line {i}: signature"
        prev = sha(ln.encode())
    return True, f"{len(lines)} entries"
