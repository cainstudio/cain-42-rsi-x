"""Holdout custodian service: sole holder of protected tasks, labels and observation keys.

The hash-chained log is the single source of truth for consumed grants, sessions and outputs. Every
entry is mirrored to the witness before the operation it records is acknowledged.
"""
from __future__ import annotations

import base64
import fcntl
import hashlib
import hmac
import json
import os
import random
import secrets
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from governance.execution_state import classify_recovery, create_execution, get_execution, transition_execution
from governance.ledger import merkle_root
from governance.receipt import AuthorizationError, canonical_json, check_emergency_stop

from . import grants
from .common import (BLIND, SPLIT, TASK, Client, Ctx, Denied, _memfd, digest, harden, load_json, serve, sha256,
                     tree_hash, verify_record, write_once)

STATUSES = ("OK", "CRASH", "TIMEOUT", "INVALID_OUTPUT")
GENESIS = "0" * 64
DENIAL_LOG_CAP = 500


def observe(key: bytes, task: Dict[str, Any], tid: str, seed: int, arm: int, k: int) -> float:
    """k-th noisy observation of an arm. Keyed, so it is reproducible after release only.

    Independent of the candidate, so paired candidates see common random numbers.
    """
    d = hmac.new(key, f"{tid}|{seed}|{arm}|{k}".encode(), hashlib.sha256).digest()
    u = [int.from_bytes(d[i:i + 8], "big") / 2 ** 64 for i in (0, 8)]
    p = task["qualities"][arm] + (2 * u[0] - 1) * task["noise"] * 0.3
    return 1.0 if u[1] < min(1.0, max(0.0, p)) else 0.0


def commit(task: Dict[str, Any]) -> str:
    return sha256(canonical_json(task))


class Log:
    """Append-only hash chain, mirrored to the witness."""

    def __init__(self, ctx: Ctx):
        self.ctx, self.path, self.entries = ctx, ctx.private() / "log.jsonl", []
        raw = self.path.read_bytes() if self.path.exists() else b""
        good, _, torn = raw.rpartition(b"\n")
        prev = GENESIS
        for i, line in enumerate(good.split(b"\n") if good else []):
            try:
                e = json.loads(line)
                body = {k: v for k, v in e.items() if k != "hash"}
                ok = e["seq"] == i and e["prev"] == prev and e["hash"] == digest(body)
            except (ValueError, KeyError, TypeError):
                ok = False
            if not ok:
                raise Denied("access_log_corrupt", seq=i)
            prev = e["hash"]
            self.entries.append(e)
        seen = self._witness("entries")["hashes"]
        mine = [e["hash"] for e in self.entries]
        if len(seen) > len(mine):
            raise Denied("access_log_truncated_or_rolled_back", local=len(mine), witnessed=len(seen))
        if seen != mine[:len(seen)]:
            raise Denied("access_log_diverges_from_witness")
        if len(mine) > len(seen) + 1:
            raise Denied("access_log_has_unwitnessed_entries")
        if torn:  # only possible for an entry never acknowledged; keep the bytes, then cut it off
            (ctx.private() / f"torn-{int(time.time() * 1000)}.bin").write_bytes(torn)
            with self.path.open("r+b") as f:
                f.truncate(len(good) + 1 if good else 0)
                os.fsync(f.fileno())
        if len(mine) == len(seen) + 1:
            self._witness("append", seq=len(seen), hash=mine[-1])

    def _witness(self, op: str, **kw: Any) -> Any:
        c = Client(self.ctx.sock("witness"), 15)
        try:
            return c.call(op, **kw)
        finally:
            c.close()

    def append(self, event: str, **data: Any) -> Dict[str, Any]:
        body = {"seq": len(self.entries), "ts": time.time(), "event": event, "data": data,
                "prev": self.entries[-1]["hash"] if self.entries else GENESIS}
        e = {**body, "hash": digest(body)}
        with self.path.open("ab") as f:
            f.write(canonical_json(e) + b"\n")
            f.flush()
            os.fsync(f.fileno())
        self.entries.append(e)
        try:
            self._witness("append", seq=e["seq"], hash=e["hash"])
        except (OSError, Denied, ValueError) as exc:
            raise RuntimeError(f"witness unavailable: {exc}")  # fatal: service stops
        return e


# --------------------------------------------------------------------------- sealing
def make_dataset(split: str, cfg: Dict[str, Any], code: Path) -> Dict[str, Any]:
    sys.path.insert(0, str(code / "solver"))
    from evaluator import make_task  # staged copy of improver/evaluation_engine/evaluator.py
    salt = secrets.token_hex(32)
    raw = [make_task(d, salt, split, i, cfg["budget"]) for d in cfg["domains"] for i in range(cfg["per_domain"])]
    secrets.SystemRandom().shuffle(raw)
    tasks = {f"t{i:03d}": {"tid": f"t{i:03d}", "domain": t.domain, "n": t.n, "qualities": t.qualities,
                           "noise": t.noise, "budget": t.budget, "nonce": secrets.token_hex(32)}
             for i, t in enumerate(raw)}
    return {"split": split, "salt": salt, "observation_key": secrets.token_hex(32),
            "max_sessions": cfg["max_sessions"], "tasks": tasks}


def public_manifest(ds: Dict[str, Any]) -> Dict[str, Any]:
    leaves = [commit(ds["tasks"][t]) for t in sorted(ds["tasks"])]
    return {"split": ds["split"], "n_tasks": len(leaves), "leaves": leaves, "root": merkle_root(leaves),
            "salt_commitment": sha256(ds["salt"].encode()),
            "observation_key_commitment": sha256(ds["observation_key"].encode()),
            "max_sessions": ds["max_sessions"]}


class Custodian:
    def __init__(self, ctx: Ctx):
        self.ctx, self.dir = ctx, ctx.private()
        self.lockfile = (self.dir / "lock").open("w")
        try:
            fcntl.flock(self.lockfile, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Denied("store_already_in_use")
        self.lock = threading.RLock()
        self.log = Log(ctx)
        self.db = self.dir / "execution.db"
        self.runs: Dict[tuple, Dict[str, Any]] = {}
        self.denials: Dict[int, int] = {}
        self.data: Dict[str, Dict[str, Any]] = {}
        self.consumed, self.revoked, self.sessions = set(), set(), {}
        for e in self.log.entries:
            self._apply(e)
        self.manifest = None
        if (self.dir / "manifest.json").exists():
            self._load_store()
        self._recover()

    # ------------------------------------------------------------- state
    def _apply(self, e: Dict[str, Any]) -> None:
        d, ev = e["data"], e["event"]
        if ev == "GRANT_CONSUMED":
            self.consumed.add(d["grant_id"])
            if d["op"] == "EVALUATE_HOLDOUT":
                self.sessions[d["session"]] = {**d, "outputs": {}, "state": "OPEN"}
        elif ev == "GRANT_REVOKED":
            self.revoked.add(d["grant_id"])
        elif ev == "OUTPUT":
            self.sessions[d["session"]]["outputs"][(d["blind"], d["tid"], d["seed"])] = d
        elif ev in ("SESSION_CLOSED", "SESSION_INTERRUPTED"):
            self.sessions[d["session"]].update(state=ev[8:], close=d)

    def record(self, event: str, **data: Any) -> None:
        self._apply(self.log.append(event, **data))

    def _load_store(self) -> None:
        self.manifest = load_json(self.dir / "manifest.json")
        sealed = [e["data"]["manifest_sha256"] for e in self.log.entries if e["event"] == "STORE_SEALED"]
        if sealed != [digest(self.manifest)]:
            raise Denied("manifest_does_not_match_log")
        for split, m in self.manifest["splits"].items():
            ds = load_json(self.dir / f"{split}.json")
            if public_manifest(ds) != m:
                raise Denied("dataset_integrity_failure", split=split)
            self.data[split] = ds

    def _recover(self) -> None:
        """A session open at startup was interrupted: never resume, never complete, never refund."""
        for sid, s in self.sessions.items():
            if s["state"] == "OPEN":
                cls = classify_recovery(self.db, sid)
                if get_execution(self.db, sid):
                    transition_execution(self.db, execution_id=sid, to_state="RECOVERY_REQUIRED")
                self.record("SESSION_INTERRUPTED", session=sid, classification=cls["classification"],
                            reason=cls["reason"], outputs=len(s["outputs"]), split_remains_spent=True)

    def _authorize(self, rec: Any, op: str, target: str, expected: Dict[str, Any], **extra: Any) -> Dict[str, Any]:
        try:
            check_emergency_stop(str(self.ctx.state / "trust/EMERGENCY_STOP"))
        except AuthorizationError as exc:
            raise Denied(exc.reason)
        g = grants.check(rec, self.ctx.trust, op=op, target=target, expected=expected)
        if g["grant_id"] in self.revoked:
            raise Denied("grant_revoked")
        if g["grant_id"] in self.consumed:
            raise Denied("grant_already_consumed")
        self.record("GRANT_CONSUMED", grant_id=g["grant_id"], op=op, target=target, approver=g["approver"],
                    grant=g, **extra)
        return g

    # ------------------------------------------------------------- operations
    def seal(self, grant: Any) -> None:
        cfg = self.ctx.config["datasets"]
        if self.manifest is not None or self.log.entries:
            raise Denied("store_already_sealed")
        self._authorize(grant, "SEAL_DATASET", "holdout-store", {"dataset_config_sha256": digest(cfg)})
        splits = {}
        for split, c in cfg.items():
            if not SPLIT.match(split):
                raise Denied("unknown_split")
            ds = make_dataset(split, c, self.ctx.code)
            write_once(self.dir / f"{split}.json", ds, 0o600)
            splits[split] = public_manifest(ds)
        m = {"mode": grants.MODE, "splits": splits}
        write_once(self.dir / "manifest.json", m, 0o600)
        self.record("STORE_SEALED", manifest_sha256=digest(m))
        write_once(self.ctx.exchange() / "manifest.json", self.ctx.sign("manifest", m))
        self._load_store()

    def _split(self, split: Any) -> Dict[str, Any]:
        if not isinstance(split, str) or not SPLIT.match(split) or split not in self.data:
            raise Denied("unknown_split")
        return self.data[split]

    def open_session(self, req: Dict[str, Any]) -> Any:
        split = req["split"]
        ds = self._split(split)
        reg = verify_record(req["registry"], "registry", "registrar", self.ctx.trust)
        blinds, seeds = [c["blind"] for c in reg["candidates"]], req["seeds"]
        if not blinds or len(set(blinds)) != len(blinds) or not all(BLIND.match(b) for b in blinds):
            raise Denied("invalid_registry")
        if not seeds or not all(type(s) is int for s in seeds) or len(set(seeds)) != len(seeds):
            raise Denied("invalid_seeds")
        used = sum(1 for s in self.sessions.values() if s["target"] == split)
        if used >= ds["max_sessions"]:
            raise Denied("split_exhausted", sessions_used=used)
        _, rules = self.ctx.rules()
        sid = "s" + secrets.token_hex(12)
        expected = {"registry_sha256": digest(reg), "evaluator_code_sha256": tree_hash(self.ctx.code),
                    "rules_sha256": rules, "dataset_root": self.manifest["splits"][split]["root"], "seeds": seeds}
        g = self._authorize(req["grant"], "EVALUATE_HOLDOUT", split, expected,
                            session=sid, blinds=blinds, seeds=seeds)
        create_execution(self.db, execution_id=sid, receipt_id=g["grant_id"], operation="EVALUATE_HOLDOUT",
                         target=split, payload_hash=digest(expected), actor="executor", generation_identity="fixture")
        transition_execution(self.db, execution_id=sid, to_state="STARTED")
        return {"session": sid, "tasks": sorted(ds["tasks"]), "blinds": blinds, "seeds": seeds}

    def _session(self, sid: Any) -> Dict[str, Any]:
        s = self.sessions.get(sid) if isinstance(sid, str) else None
        if s is None:
            raise Denied("unknown_session")
        if s["state"] != "OPEN":
            raise Denied("session_not_open", state=s["state"])
        if s["grant_id"] in self.revoked:
            raise Denied("grant_revoked")
        grants.check_time(s["grant"])
        return s

    def _run(self, req: Dict[str, Any]) -> tuple:
        s = self._session(req["session"])
        blind, tid, seed = req["blind"], req["tid"], req["seed"]
        if blind not in s["blinds"] or type(seed) is not int or seed not in s["seeds"] \
                or not isinstance(tid, str) or not TASK.match(tid):
            raise Denied("run_not_in_session")
        ds = self.data[s["target"]]
        if tid not in ds["tasks"]:
            raise Denied("run_not_in_session")
        if (blind, tid, seed) in s["outputs"]:
            raise Denied("output_already_committed")
        key = (s["session"], blind, tid, seed)
        return s, ds, ds["tasks"][tid], self.runs.setdefault(key, {"pulls": []})

    def task_info(self, req: Dict[str, Any]) -> Any:
        _, _, t, _ = self._run(req)
        return {"n": t["n"], "budget": t["budget"]}

    def pull(self, req: Dict[str, Any]) -> Any:
        _, ds, t, run = self._run(req)
        arm = req["arm"]
        if type(arm) is not int or not 0 <= arm < t["n"]:
            raise Denied("invalid_arm")
        if len(run["pulls"]) >= t["budget"]:
            raise Denied("budget_exceeded")
        k = sum(1 for a, _ in run["pulls"] if a == arm)
        obs = observe(bytes.fromhex(ds["observation_key"]), t, t["tid"], req["seed"], arm, k)
        run["pulls"].append((arm, obs))
        return {"obs": obs}

    def commit_output(self, req: Dict[str, Any]) -> Any:
        s, _, t, run = self._run(req)
        status, choice = req["status"], req.get("choice")
        if status not in STATUSES:
            raise Denied("invalid_status")
        raw = None
        if status == "OK" and not (type(choice) is int and 0 <= choice < t["n"]):
            status, raw = "INVALID_OUTPUT", repr(choice)[:200]
        elif status == "OK" and choice not in {a for a, _ in run["pulls"]}:
            status, raw = "NO_VALID_OBSERVATION", repr(choice)  # an answer with nothing observed behind it
        if status != "OK":
            choice = None
        rec = {"session": s["session"], "blind": req["blind"], "tid": t["tid"], "seed": req["seed"]}
        with (self.dir / "transcripts.jsonl").open("a") as f:
            f.write(json.dumps({**rec, "pulls": run["pulls"]}) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.record("OUTPUT", **rec, status=status, choice=choice, rejected_value=raw,
                    n_pulls=len(run["pulls"]), pulls_sha256=digest(run["pulls"]))
        return {"status": status}

    def close_session(self, req: Dict[str, Any]) -> Any:
        """Completion is decided here, from the custodian's own records, not by the executor."""
        s = self._session(req["session"])
        tids = sorted(self.data[s["target"]]["tasks"])
        expected = [(b, t, x) for b in s["blinds"] for t in tids for x in s["seeds"]]
        missing = [list(k) for k in expected if k not in s["outputs"]]
        outs = [s["outputs"][k] for k in expected if k in s["outputs"]]
        self.record("SESSION_CLOSED", session=s["session"], n_expected=len(expected), missing=missing,
                    outputs_sha256=digest(outs), complete=not missing)
        transition_execution(self.db, execution_id=s["session"], to_state="FAILED" if missing else "COMPLETED",
                             evidence_hash=digest(outs))
        return {"complete": not missing, "missing": missing}

    def _closed(self, sid: Any) -> Dict[str, Any]:
        s = self.sessions.get(sid) if isinstance(sid, str) else None
        if s is None:
            raise Denied("unknown_session")
        if s["state"] != "CLOSED":
            raise Denied("session_not_closed", state=s["state"])
        return s

    def session_record(self, req: Dict[str, Any]) -> Any:
        s = self.sessions.get(req["session"])
        if s is None:
            raise Denied("unknown_session")
        if s["state"] == "OPEN":
            raise Denied("session_not_closed", state="OPEN")
        return self.ctx.sign("session", {
            "session": s["session"], "split": s["target"], "state": s["state"], "close": s["close"],
            "blinds": s["blinds"], "seeds": s["seeds"], "tasks": sorted(self.data[s["target"]]["tasks"]),
            "bindings": s["grant"]["bindings"], "outputs": [s["outputs"][k] for k in sorted(s["outputs"])]})

    def _transcripts(self) -> list:
        p = self.dir / "transcripts.jsonl"  # absent until the first run is committed
        return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []

    def scoring_inputs(self, req: Dict[str, Any], role: str) -> Any:
        s = self._closed(req["session"])
        self._authorize(req["grant"], "READ_SCORING_INPUTS", s["target"],
                        {"session": s["session"], "scorer": role, "rules_sha256": self.ctx.rules()[1]})
        lines = self._transcripts()
        labels = {t: {"n": v["n"], "budget": v["budget"], "domain": v["domain"], "qualities": v["qualities"]}
                  for t, v in self.data[s["target"]]["tasks"].items()}
        return self.ctx.sign("scoring_inputs", {
            "session": s["session"], "labels": labels, "blinds": s["blinds"], "seeds": s["seeds"],
            "transcripts": [x for x in lines if x["session"] == s["session"]],
            "outputs": [s["outputs"][k] for k in sorted(s["outputs"])]})

    def release(self, req: Dict[str, Any]) -> Any:
        s = self._closed(req["session"])
        split = s["target"]
        if any(x["target"] == split and x["state"] == "OPEN" for x in self.sessions.values()):
            raise Denied("split_has_open_session")
        ds = self.data[split]
        if sum(1 for x in self.sessions.values() if x["target"] == split) < ds["max_sessions"]:
            raise Denied("split_not_exhausted")  # releasing now would expose data still usable for evaluation
        analysis = self.ctx.read_signed("analyst", f"analysis_{s['session']}.json", "analysis")
        self._authorize(req["grant"], "RELEASE_HOLDOUT", split,
                        {"session": s["session"], "dataset_root": self.manifest["splits"][split]["root"],
                         "analysis_sha256": digest(analysis)})
        lines = self._transcripts()
        write_once(self.ctx.exchange() / f"release_{split}.json", self.ctx.sign("release", {
            "dataset": ds, "transcripts": [x for x in lines if x["session"] == s["session"]],
            "outputs": [s["outputs"][k] for k in sorted(s["outputs"])], "session": s["session"]}))
        self.record("HOLDOUT_RELEASED", split=split, session=s["session"])
        return {"file": f"release_{split}.json"}

    def backup(self, req: Dict[str, Any]) -> Any:
        self._authorize(req["grant"], "EXPORT_BACKUP", "holdout-store",
                        {"dataset_root": digest(self.manifest)})
        blob = export_backup(self.dir)
        name = f"backup_{len(self.log.entries)}.json"
        write_once(self.ctx.exchange() / name, blob)
        self.record("BACKUP_EXPORTED", file=name, sha256=digest(blob))
        return {"file": name}

    def revoke(self, req: Dict[str, Any]) -> Any:
        r = verify_record(req["revocation"], "revocation", "authority", self.ctx.trust)
        if r["grant_id"] not in self.revoked:
            self.record("GRANT_REVOKED", grant_id=r["grant_id"], reason=r["reason"])
            for sid, s in list(self.sessions.items()):
                if s["grant_id"] == r["grant_id"] and s["state"] == "OPEN":
                    transition_execution(self.db, execution_id=sid, to_state="INTERRUPTED")
                    self.record("SESSION_INTERRUPTED", session=sid, classification="REVOKED",
                                reason="authorization_revoked", outputs=len(s["outputs"]), split_remains_spent=True)
        return {"revoked": r["grant_id"]}

    def status(self) -> Any:
        return {"mode": grants.MODE, "entries": len(self.log.entries),
                "head": self.log.entries[-1]["hash"] if self.log.entries else None,
                "sessions": {k: v["state"] for k, v in self.sessions.items()}}

    ACL = {"open_session": {"executor"}, "task_info": {"executor"}, "pull": {"executor"},
           "commit_output": {"executor"}, "close_session": {"executor"},
           "session_record": {"scorer_a", "scorer_b", "adjudicator", "analyst"},
           "scoring_inputs": {"scorer_a", "scorer_b"},
           "release": {"operator"}, "backup": {"operator"}, "revoke": {"operator"},
           "status": {"operator", "analyst"}}

    def dispatch(self, uid: int, req: Dict[str, Any]) -> Any:
        role = self.ctx.roles.get(uid, "operator" if uid == 0 else None)
        op = req["op"]
        if op not in self.ACL:
            raise Denied("operation_not_defined")
        if role not in self.ACL[op]:
            raise Denied("peer_not_permitted")
        with self.lock:
            if op == "scoring_inputs":
                return self.scoring_inputs(req, role)
            return self.status() if op == "status" else getattr(self, op)(req)

    def denied(self, uid: int, op: str, reason: str) -> None:
        with self.lock:
            n = self.denials[uid] = self.denials.get(uid, 0) + 1
            if n <= DENIAL_LOG_CAP or n % 100 == 0:
                self.record("DENIED", uid=uid, role=self.ctx.roles.get(uid), op=op, reason=reason, count=n)


# --------------------------------------------------------------------------- backup
def _crypt(key: bytes, data: bytes, decrypt: bool = False) -> bytes:
    fd = _memfd(key.hex().encode() + b"\n")
    try:
        r = subprocess.run(["openssl", "enc", "-aes-256-ctr", "-pbkdf2", "-salt", "-pass", f"fd:{fd}",
                            *(["-d"] if decrypt else [])], input=data, capture_output=True, pass_fds=(fd,))
    finally:
        os.close(fd)
    if r.returncode:
        raise Denied("backup_crypto_failure")
    return r.stdout


def export_backup(store: Path) -> Dict[str, Any]:
    key = bytes.fromhex((store / "backup.key").read_text())
    names = [p for p in sorted(store.iterdir()) if p.suffix in (".json", ".jsonl")]
    ct = _crypt(key, json.dumps({p.name: p.read_text() for p in names}).encode())
    return {"ciphertext": base64.b64encode(ct).decode(),
            "mac": hmac.new(hashlib.sha256(b"mac" + key).digest(), ct, hashlib.sha256).hexdigest()}


def restore_backup(blob: Dict[str, Any], key: bytes, dest: Path) -> List[str]:
    """Decrypt into dest. Startup still compares the restored log with the witness."""
    ct = base64.b64decode(blob["ciphertext"], validate=True)
    if not hmac.compare_digest(hmac.new(hashlib.sha256(b"mac" + key).digest(), ct, hashlib.sha256).hexdigest(),
                               str(blob["mac"])):
        raise Denied("backup_mac_invalid")
    files = json.loads(_crypt(key, ct, True))
    for name, text in files.items():
        if "/" in name or name.startswith("."):
            raise Denied("backup_bad_name")
        (dest / name).write_text(text)
    return sorted(files)


def main(state: str, seal_grant: Optional[str] = None) -> None:
    os.umask(0o077)
    harden()
    ctx = Ctx(state, "custodian")
    try:
        c = Custodian(ctx)
        if seal_grant:
            c.seal(load_json(Path(seal_grant), 0))
            return
        if c.manifest is None:
            raise Denied("store_not_sealed")
    except Denied as d:
        print(json.dumps({"ok": False, "error": d.reason, "details": d.details}), file=sys.stderr)
        raise SystemExit(3)

    def fatal(exc: BaseException) -> None:
        print(json.dumps({"ok": False, "fatal": f"{type(exc).__name__}: {exc}"}), file=sys.stderr, flush=True)
        os._exit(70)

    serve(ctx.sock("custodian"), c.dispatch, c.denied, fatal)


if __name__ == "__main__":
    main(*sys.argv[1:])
