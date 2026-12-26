"""Ed25519 signatures and the trust store (OpenSSL CLI; no third-party packages).

A signer holds a private key file. A verifier holds only the trust store, which contains public keys, so
being able to verify gives no ability to sign.

Scheme: Ed25519 (RFC 8032). Message: canonical JSON of {"type": T, "body": B}; T separates record kinds.
Keys: PKCS#8 PEM (private), SubjectPublicKeyInfo PEM (public). Key id: "ed25519:" + SHA-256 of the DER public key.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import stat
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .receipt import AuthorizationError, _is_inside_repo, canonical_json

SCHEMA = "cain42.trust_store.v1"
ROLES = ("receipt", "checkpoint")
STATUSES = ("ACTIVE", "RETIRED", "REVOKED")
KEY_FIELDS = {"key_id", "public_key_pem", "role", "principal", "operations", "status", "not_before_utc", "not_after_utc"}


def _memfd(data: bytes) -> int:
    fd = os.memfd_create("cain42", 0)
    view = memoryview(data)
    while view:
        view = view[os.write(fd, view):]
    return fd


def _openssl(args: List[str], fds: Tuple[int, ...] = ()) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["openssl", *args], capture_output=True, pass_fds=fds, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        raise AuthorizationError("signature_backend_unavailable")


def key_id(public_pem: str) -> str:
    lines = public_pem.strip().splitlines()
    if len(lines) < 3 or lines[0] != "-----BEGIN PUBLIC KEY-----" or lines[-1] != "-----END PUBLIC KEY-----":
        raise AuthorizationError("malformed_public_key")
    try:
        der = base64.b64decode("".join(lines[1:-1]), validate=True)
    except ValueError:
        raise AuthorizationError("malformed_public_key")
    if len(der) != 44 or der[:12] != bytes.fromhex("302a300506032b6570032100"):
        raise AuthorizationError("public_key_not_ed25519")
    return "ed25519:" + hashlib.sha256(der).hexdigest()


def generate_key(path: str | Path) -> str:
    """Create a private key file (0600, never overwritten) outside the repository. Returns the public PEM."""
    p = Path(path)
    if _is_inside_repo(p):
        raise AuthorizationError("private_key_inside_repo_forbidden")
    r = _openssl(["genpkey", "-algorithm", "ed25519"])
    if r.returncode:
        raise AuthorizationError("key_generation_failed")
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(r.stdout)
    return public_key(p)


def public_key(private_path: str | Path) -> str:
    r = _openssl(["pkey", "-in", str(private_path), "-pubout"])
    if r.returncode:
        raise AuthorizationError("signing_key_unusable")
    return r.stdout.decode()


def sign(rtype: str, body: Dict[str, Any], private_path: str | Path) -> str:
    if not Path(private_path).is_file():
        raise AuthorizationError("signing_key_not_found")
    fd = _memfd(canonical_json({"type": rtype, "body": body}))
    try:
        r = _openssl(["pkeyutl", "-sign", "-rawin", "-inkey", str(private_path), "-in", f"/dev/fd/{fd}"], (fd,))
    finally:
        os.close(fd)
    if r.returncode or len(r.stdout) != 64:
        raise AuthorizationError("signing_failed")
    return r.stdout.hex()


def signature_ok(rtype: str, body: Dict[str, Any], signature: Any, public_pem: str) -> bool:
    if not isinstance(signature, str) or len(signature) != 128 or signature != signature.lower():
        return False
    try:
        raw = bytes.fromhex(signature)
    except ValueError:
        return False
    if len(raw) != 64:
        return False
    fds = [_memfd(x) for x in (canonical_json({"type": rtype, "body": body}), raw, public_pem.encode())]
    try:
        return _openssl(["pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", f"/dev/fd/{fds[2]}", "-sigfile",
                         f"/dev/fd/{fds[1]}", "-in", f"/dev/fd/{fds[0]}"], tuple(fds)).returncode == 0
    finally:
        for fd in fds:
            os.close(fd)


class TrustStore:
    """Explicitly trusted public keys. A key not listed here is not trusted, whatever it signs."""

    def __init__(self, keys: List[Dict[str, Any]]):
        self.keys: Dict[str, Dict[str, Any]] = {}
        for k in keys:
            if not isinstance(k, dict) or set(k) != KEY_FIELDS:
                raise AuthorizationError("trust_store_malformed")
            if key_id(k["public_key_pem"]) != k["key_id"] or k["key_id"] in self.keys:
                raise AuthorizationError("trust_store_key_id_mismatch")
            if k["role"] not in ROLES or k["status"] not in STATUSES or not isinstance(k["operations"], list):
                raise AuthorizationError("trust_store_malformed")
            if not float(k["not_before_utc"]) < float(k["not_after_utc"]):
                raise AuthorizationError("trust_store_malformed")
            self.keys[k["key_id"]] = k

    @classmethod
    def load(cls, path: str | Path) -> "TrustStore":
        p = Path(path)
        if _is_inside_repo(p):
            raise AuthorizationError("trust_store_inside_repo_forbidden")
        try:
            fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except OSError:
            raise AuthorizationError("AUTHORIZATION_REQUIRED_NO_TRUST_STORE", {"path": str(p)})
        with os.fdopen(fd, "rb") as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o022 or st.st_uid not in (0, os.geteuid()):
                raise AuthorizationError("trust_store_permissions_unsafe")
            raw = f.read()
        try:
            doc = json.loads(raw)
            if doc["schema"] != SCHEMA:
                raise ValueError
            return cls(doc["keys"])
        except (ValueError, KeyError, TypeError):
            raise AuthorizationError("trust_store_malformed")

    def save(self, path: str | Path) -> None:
        p = Path(path)
        if _is_inside_repo(p):
            raise AuthorizationError("trust_store_inside_repo_forbidden")
        tmp = p.with_name(f".{p.name}.{os.getpid()}")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        with os.fdopen(fd, "w") as f:
            json.dump({"schema": SCHEMA, "keys": list(self.keys.values())}, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)

    def add(self, public_pem: str, *, role: str, principal: str, operations: Optional[List[str]] = None,
            not_before_utc: Optional[float] = None, lifetime_seconds: float = 90 * 86400) -> str:
        start = time.time() - 1 if not_before_utc is None else not_before_utc
        kid = key_id(public_pem)
        self.__init__([*self.keys.values(), {
            "key_id": kid, "public_key_pem": public_pem, "role": role, "principal": principal,
            "operations": sorted(operations or []), "status": "ACTIVE", "not_before_utc": start,
            "not_after_utc": start + lifetime_seconds}])
        return kid

    def set_status(self, kid: str, status: str) -> None:
        """ACTIVE -> RETIRED (planned rotation) or -> REVOKED (compromise). Never back to a stronger state."""
        k = self.keys.get(kid)
        if k is None or status not in STATUSES or STATUSES.index(status) <= STATUSES.index(k["status"]):
            raise AuthorizationError("invalid_key_status_change")
        k["status"] = status

    def verify(self, rtype: str, body: Dict[str, Any], signature: Any, kid: Any, *, role: str, at_utc: float,
               operation: Optional[str] = None, principal: Optional[str] = None, historical: bool = False) -> None:
        """Raise unless a trusted, authorized key made this signature.

        historical=True accepts RETIRED keys for audit. It never accepts REVOKED ones: whoever holds a
        compromised key can backdate, so its signatures prove nothing.
        """
        k = self.keys.get(kid) if isinstance(kid, str) else None
        if k is None:
            raise AuthorizationError("unknown_signing_key")
        if k["role"] != role:
            raise AuthorizationError("signing_key_role_mismatch")
        if k["status"] == "REVOKED":
            raise AuthorizationError("signing_key_revoked")
        if k["status"] == "RETIRED" and not historical:
            raise AuthorizationError("signing_key_retired")
        if not float(k["not_before_utc"]) <= at_utc < float(k["not_after_utc"]):
            raise AuthorizationError("signing_key_expired_or_not_yet_valid")
        if operation is not None and operation not in k["operations"]:
            raise AuthorizationError("signing_key_not_authorized_for_operation")
        if principal is not None and principal != k["principal"]:
            raise AuthorizationError("signing_key_principal_mismatch")
        if not signature_ok(rtype, body, signature, k["public_key_pem"]):
            raise AuthorizationError("invalid_signature")


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser(description="Key and trust-store management. Run on the approver's own machine.")
    ap.add_argument("action", choices=["generate", "trust", "retire", "revoke", "list"])
    ap.add_argument("--private-key")
    ap.add_argument("--public-key")
    ap.add_argument("--store")
    ap.add_argument("--key-id")
    ap.add_argument("--role", choices=ROLES, default="receipt")
    ap.add_argument("--principal")
    ap.add_argument("--operation", action="append", default=[])
    ap.add_argument("--days", type=float, default=90)
    a = ap.parse_args()
    if a.action == "generate":
        print(generate_key(a.private_key), end="")
        return
    store = TrustStore([]) if a.action == "trust" and not Path(a.store).exists() else TrustStore.load(a.store)
    if a.action == "trust":
        print(store.add(Path(a.public_key).read_text(), role=a.role, principal=a.principal, operations=a.operation,
                        lifetime_seconds=a.days * 86400))
    elif a.action != "list":
        store.set_status(a.key_id, {"retire": "RETIRED", "revoke": "REVOKED"}[a.action])
    if a.action == "list":
        for k in store.keys.values():
            print(k["key_id"], k["role"], k["status"], k["principal"], ",".join(k["operations"]))
    else:
        store.save(a.store)


if __name__ == "__main__":
    main()
