"""Stage 12 authorization and bounded-compute governance gate (100% stdlib-only, RFC 8032 Ed25519).

Core principle: NO AUTHORIZATION -> NO EXECUTION.
Follows CAIN-42 Stage 10.14 cryptographic grant semantics (asymmetric Ed25519 signatures, bound
preregistration hash, explicit oracle-run and generation ceilings, expiry, hash-chained append-only
ledger, duplicate-execution prevention, ledger reconciliation, and fail-closed tamper detection)
with zero third-party dependencies so `python3 -I` works on any clean host.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

SCHEMA = "cain42.stage12.auth.v1"


# ------------------------------------------------------------------ Pure-Python RFC 8032 Ed25519 (stdlib-only)
_P = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, -1, _P)) % _P
_I = pow(2, (_P - 1) // 4, _P)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_D * y * y + 1, -1, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = (x * _I) % _P
    if x % 2 != 0:
        x = _P - x
    return x


_BY = (4 * pow(5, -1, _P)) % _P
_BX = _xrecover(_BY)
_B = (_BX % _P, _BY % _P, 1, (_BX * _BY) % _P)


def _ed_add(P1, P2):
    X1, Y1, Z1, T1 = P1
    X2, Y2, Z2, T2 = P2
    A = ((Y1 - X1) * (Y2 - X2)) % _P
    B = ((Y1 + X1) * (Y2 + X2)) % _P
    C = (2 * _D * T1 * T2) % _P
    D = (2 * Z1 * Z2) % _P
    E = (B - A) % _P
    F = (D - C) % _P
    G = (D + C) % _P
    H = (B + A) % _P
    return ((E * F) % _P, (G * H) % _P, (F * G) % _P, (E * H) % _P)


def _ed_mul(Q, s: int):
    R = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            R = _ed_add(R, Q)
        Q = _ed_add(Q, Q)
        s >>= 1
    return R


def _ed_encode(P) -> bytes:
    X, Y, Z, _ = P
    zi = pow(Z, -1, _P)
    x = (X * zi) % _P
    y = (Y * zi) % _P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _ed_decode(b: bytes):
    if len(b) != 32:
        raise ValueError("bad_point_len")
    v = int.from_bytes(b, "little")
    y = v & ((1 << 255) - 1)
    if y >= _P:
        raise ValueError("y_out_of_range")
    sign = v >> 255
    xx = (y * y - 1) * pow(_D * y * y + 1, -1, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = (x * _I) % _P
    if (x * x - xx) % _P != 0:
        raise ValueError("not_on_curve")
    if (x & 1) != sign:
        if x == 0:
            raise ValueError("invalid_zero_sign")
        x = _P - x
    return (x, y, 1, (x * y) % _P)


def _ed_secret_expand(seed: bytes) -> Tuple[int, bytes]:
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def ed25519_public_from_seed(seed: bytes) -> bytes:
    a, _ = _ed_secret_expand(seed)
    return _ed_encode(_ed_mul(_B, a))


def ed25519_sign(seed: bytes, msg: bytes) -> bytes:
    a, prefix = _ed_secret_expand(seed)
    A = _ed_encode(_ed_mul(_B, a))
    r = int.from_bytes(hashlib.sha512(prefix + msg).digest(), "little") % _L
    R = _ed_encode(_ed_mul(_B, r))
    k = int.from_bytes(hashlib.sha512(R + A + msg).digest(), "little") % _L
    S = (r + k * a) % _L
    return R + S.to_bytes(32, "little")


def ed25519_verify(pub: bytes, msg: bytes, sig: bytes) -> bool:
    if len(pub) != 32 or len(sig) != 64:
        return False
    try:
        A = _ed_decode(pub)
        R = _ed_decode(sig[:32])
        S = int.from_bytes(sig[32:], "little")
        if S >= _L:
            return False
        k = int.from_bytes(hashlib.sha512(sig[:32] + pub + msg).digest(), "little") % _L
        lhs = _ed_mul(_B, S)
        rhs = _ed_add(R, _ed_mul(A, k))
        return _ed_encode(lhs) == _ed_encode(rhs)
    except Exception:
        return False


# ------------------------------------------------------------------ Authorization & Ledger
class AuthorizationError(RuntimeError):
    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


def canon_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha256_hex(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _atomic_write(path: Path, data: bytes, mode: int = 0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.chmod(tmp, mode)
    os.replace(tmp, path)


class Authority12:
    """Offline authority holding a 32-byte Ed25519 seed that issues bounded campaign grants."""

    def __init__(self, key_dir: Path):
        self.key_dir = Path(key_dir)
        self.key_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(self.key_dir, 0o700)
        priv = self.key_dir / "authority12_ed25519.seed.hex"
        if priv.exists():
            self._seed = bytes.fromhex(priv.read_text().strip())
        else:
            self._seed = secrets.token_bytes(32)
            _atomic_write(priv, (self._seed.hex() + "\n").encode(), mode=0o600)
        self.pub_raw = ed25519_public_from_seed(self._seed)
        self.pubkey_hex = self.pub_raw.hex()
        self.pubkey_path = self.key_dir / "authority12_ed25519.pub.hex"
        _atomic_write(self.pubkey_path, (self.pubkey_hex + "\n").encode(), mode=0o644)
        self.fingerprint = sha256_hex(self.pub_raw)[:16]

    def sign(self, body: Dict[str, Any]) -> Dict[str, Any]:
        clean = {k: v for k, v in body.items() if k != "signature"}
        clean["issuer_fpr"] = self.fingerprint
        sig = ed25519_sign(self._seed, canon_bytes(clean)).hex()
        return {**clean, "signature": sig}

    def issue_grant(
        self,
        *,
        grant_id: str,
        campaign_id: str,
        prereg_sha256: str,
        max_oracle_runs: int,
        max_generations: int,
        max_lineages: int,
        ttl_seconds: float = 86400.0,
        expires_utc_epoch: Optional[float] = None,
    ) -> Dict[str, Any]:
        now = time.time()
        exp = float(expires_utc_epoch) if expires_utc_epoch is not None else now + float(ttl_seconds)
        return self.sign(
            {
                "schema": SCHEMA,
                "kind": "bounded_campaign_grant",
                "grant_id": grant_id,
                "campaign_id": campaign_id,
                "prereg_sha256": prereg_sha256,
                "max_oracle_runs": int(max_oracle_runs),
                "max_generations": int(max_generations),
                "max_lineages": int(max_lineages),
                "issued_at": round(now, 3),
                "expires_utc_epoch": round(exp, 3),
                "nonce": secrets.token_hex(16),
            }
        )


def verify_grant_signature(grant: Dict[str, Any], pubkey_hex: str) -> None:
    if not isinstance(grant, dict) or grant.get("schema") != SCHEMA or grant.get("kind") != "bounded_campaign_grant":
        raise AuthorizationError("invalid_grant_schema")
    sig_hex = grant.get("signature")
    if not isinstance(sig_hex, str):
        raise AuthorizationError("missing_signature")
    try:
        pub_raw = bytes.fromhex(pubkey_hex.strip())
        sig_raw = bytes.fromhex(sig_hex)
    except Exception as e:
        raise AuthorizationError("invalid_hex", repr(e))
    if grant.get("issuer_fpr") != sha256_hex(pub_raw)[:16]:
        raise AuthorizationError("issuer_fingerprint_mismatch")
    body = {k: v for k, v in grant.items() if k != "signature"}
    if not ed25519_verify(pub_raw, canon_bytes(body), sig_raw):
        raise AuthorizationError("invalid_ed25519_signature")


class AuthLedger12:
    """Append-only, hash-chained execution authorization ledger with duplicate-execution
    prevention, bounded-compute enforcement, and reconciliation."""

    def __init__(self, grant_path: Path, pubkey_path: Path, ledger_path: Path, expected_prereg_sha256: str):
        if not grant_path or not Path(grant_path).exists():
            raise AuthorizationError("no_grant_file", str(grant_path))
        if not pubkey_path or not Path(pubkey_path).exists():
            raise AuthorizationError("no_pubkey_file", str(pubkey_path))
        try:
            self.grant = json.loads(Path(grant_path).read_text())
        except Exception as e:
            raise AuthorizationError("malformed_grant_json", repr(e))
        self.pubkey_hex = Path(pubkey_path).read_text().strip()
        verify_grant_signature(self.grant, self.pubkey_hex)
        if self.grant.get("prereg_sha256") != expected_prereg_sha256:
            raise AuthorizationError(
                "prereg_hash_mismatch",
                f"grant={self.grant.get('prereg_sha256')} expected={expected_prereg_sha256}",
            )
        if time.time() > float(self.grant["expires_utc_epoch"]):
            raise AuthorizationError("grant_expired")

        self.grant_sha256 = sha256_hex(canon_bytes(self.grant))
        self.ledger_path = Path(ledger_path)
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self.seq = 0
        self.head = "LEDGER_GENESIS:" + self.grant_sha256
        self.committed_slots: Dict[str, str] = {}
        self.committed_lineages = set()
        self.used_oracle_runs = 0
        self.used_generations = 0

        if self.ledger_path.exists():
            self._load_and_verify()
        else:
            self._append(
                "GRANT_OPENED",
                {
                    "grant_id": self.grant["grant_id"],
                    "grant_sha256": self.grant_sha256,
                    "prereg_sha256": expected_prereg_sha256,
                    "max_oracle_runs": self.grant["max_oracle_runs"],
                    "max_generations": self.grant["max_generations"],
                    "max_lineages": self.grant["max_lineages"],
                },
            )

    def _load_and_verify(self):
        lines = [ln for ln in self.ledger_path.read_text().splitlines() if ln.strip()]
        prev = "LEDGER_GENESIS:" + self.grant_sha256
        for i, ln in enumerate(lines):
            try:
                rec = json.loads(ln)
            except Exception as e:
                raise AuthorizationError("ledger_corrupted_json", f"line={i}: {e}")
            body = {k: v for k, v in rec.items() if k != "hash"}
            if rec.get("seq") != i or rec.get("prev_hash") != prev or sha256_hex(canon_bytes(body)) != rec.get("hash"):
                raise AuthorizationError("ledger_chain_broken", f"seq={i}")
            prev = rec["hash"]
            if rec.get("event") == "COMMIT_GEN":
                d = rec.get("detail", {})
                slot = d["slot"]
                if slot in self.committed_slots:
                    raise AuthorizationError("ledger_duplicate_slot", slot)
                self.committed_slots[slot] = d["checkpoint_hash"]
                self.committed_lineages.add(d["lineage"])
                self.used_oracle_runs += int(d["oracle_runs"])
                self.used_generations += 1
        self.seq = len(lines)
        self.head = prev

    def _append(self, event: str, detail: Dict[str, Any]) -> Dict[str, Any]:
        body = {
            "seq": self.seq,
            "ts": round(time.time(), 3),
            "pid": os.getpid(),
            "event": event,
            "prev_hash": self.head,
            "detail": detail,
        }
        rec = {**body, "hash": sha256_hex(canon_bytes(body))}
        fd = os.open(self.ledger_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            os.write(fd, (json.dumps(rec, sort_keys=True) + "\n").encode())
            os.fsync(fd)
        finally:
            os.close(fd)
        self.seq += 1
        self.head = rec["hash"]
        return rec

    def check_budget_before(self, phase: str, arm: str, rep: int, gen: int, planned_runs: int) -> None:
        if time.time() > float(self.grant["expires_utc_epoch"]):
            raise AuthorizationError("grant_expired")
        slot = f"{phase}|{arm}|rep{rep}|G{gen}"
        if slot in self.committed_slots:
            self._append("DUPLICATE_BLOCKED", {"slot": slot})
            raise AuthorizationError("duplicate_execution_blocked", slot)
        lineage = f"{phase}|{arm}|rep{rep}"
        next_lineages = len(self.committed_lineages | {lineage})
        if next_lineages > int(self.grant["max_lineages"]):
            raise AuthorizationError("max_lineages_exceeded", f"{next_lineages} > {self.grant['max_lineages']}")
        if self.used_generations + 1 > int(self.grant["max_generations"]):
            raise AuthorizationError("max_generations_exceeded", f"{self.used_generations + 1} > {self.grant['max_generations']}")
        if self.used_oracle_runs + int(planned_runs) > int(self.grant["max_oracle_runs"]):
            raise AuthorizationError(
                "max_oracle_runs_exceeded",
                f"{self.used_oracle_runs + int(planned_runs)} > {self.grant['max_oracle_runs']}",
            )

    def record_commit(self, phase: str, arm: str, rep: int, gen: int, checkpoint_hash: str, oracle_runs: int) -> Dict[str, Any]:
        slot = f"{phase}|{arm}|rep{rep}|G{gen}"
        lineage = f"{phase}|{arm}|rep{rep}"
        if slot in self.committed_slots:
            self._append("DUPLICATE_BLOCKED", {"slot": slot})
            raise AuthorizationError("duplicate_execution_blocked", slot)
        if self.used_oracle_runs + int(oracle_runs) > int(self.grant["max_oracle_runs"]):
            raise AuthorizationError("max_oracle_runs_exceeded")
        if self.used_generations + 1 > int(self.grant["max_generations"]):
            raise AuthorizationError("max_generations_exceeded")
        self.committed_slots[slot] = checkpoint_hash
        self.committed_lineages.add(lineage)
        self.used_oracle_runs += int(oracle_runs)
        self.used_generations += 1
        return self._append(
            "COMMIT_GEN",
            {
                "slot": slot,
                "lineage": lineage,
                "checkpoint_hash": checkpoint_hash,
                "oracle_runs": int(oracle_runs),
                "cum_oracle_runs": self.used_oracle_runs,
                "cum_generations": self.used_generations,
            },
        )

    def reconcile_checkpoint(self, phase: str, arm: str, rep: int, gen: int, checkpoint_hash: str) -> bool:
        slot = f"{phase}|{arm}|rep{rep}|G{gen}"
        if slot in self.committed_slots:
            if self.committed_slots[slot] != checkpoint_hash:
                raise AuthorizationError("ledger_checkpoint_mismatch", f"{slot}: ledger={self.committed_slots[slot]} disk={checkpoint_hash}")
            return True
        return False

    def close(self, note: str = "COMPLETED") -> Dict[str, Any]:
        return self._append(
            "RUN_CLOSED",
            {
                "note": note,
                "total_oracle_runs": self.used_oracle_runs,
                "total_generations": self.used_generations,
                "total_lineages": len(self.committed_lineages),
            },
        )


def verify_ledger_offline(grant_path: Path, pubkey_path: Path, ledger_path: Path, expected_prereg_sha256: str) -> Tuple[bool, Dict[str, Any]]:
    try:
        grant = json.loads(Path(grant_path).read_text())
        pub = Path(pubkey_path).read_text().strip()
        verify_grant_signature(grant, pub)
        if grant.get("prereg_sha256") != expected_prereg_sha256:
            return False, {"error": "prereg_hash_mismatch"}
        gsha = sha256_hex(canon_bytes(grant))
        lines = [ln for ln in Path(ledger_path).read_text().splitlines() if ln.strip()]
        prev = "LEDGER_GENESIS:" + gsha
        slots = {}
        runs = 0
        gens = 0
        lineages = set()
        for i, ln in enumerate(lines):
            rec = json.loads(ln)
            body = {k: v for k, v in rec.items() if k != "hash"}
            if rec.get("seq") != i or rec.get("prev_hash") != prev or sha256_hex(canon_bytes(body)) != rec.get("hash"):
                return False, {"error": "ledger_chain_broken", "seq": i}
            prev = rec["hash"]
            if rec.get("event") == "COMMIT_GEN":
                d = rec["detail"]
                if d["slot"] in slots:
                    return False, {"error": "duplicate_slot", "slot": d["slot"]}
                slots[d["slot"]] = d["checkpoint_hash"]
                lineages.add(d["lineage"])
                runs += int(d["oracle_runs"])
                gens += 1
        if runs > int(grant["max_oracle_runs"]) or gens > int(grant["max_generations"]) or len(lineages) > int(grant["max_lineages"]):
            return False, {"error": "budget_exceeded", "runs": runs, "gens": gens, "lineages": len(lineages)}
        return True, {"n_events": len(lines), "total_oracle_runs": runs, "total_generations": gens,
                      "total_lineages": len(lineages), "ledger_head": prev, "grant_id": grant["grant_id"]}
    except Exception as e:
        return False, {"error": repr(e)}
