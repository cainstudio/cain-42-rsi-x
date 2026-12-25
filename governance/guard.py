"""Governance boundary guard for campaign entrypoints.

Default: FAIL CLOSED. Legacy scripts may not execute protected campaign actions
without a verified campaign authorization receipt.

This is defense-in-depth. It is NOT a complete OS-level security boundary.
A same-user malicious process can still modify code. Strong enforcement requires
OS isolation + trusted immutable code + key custody controls.
"""
from __future__ import annotations
import hashlib, json, os, subprocess, sys
from pathlib import Path
from typing import Any, Dict, Optional

from .crypto import canonical_json, pub_from_hex, verify_obj

PROTECTED_ACTION_TYPES = {
    "dev_run",
    "confirmatory_so2_run",
    "compounding_run",
    "replay_verify",
    "publication_package",
    "code_change_governance_binding",
}

# Confirmatory/sensitive actions may NEVER use legacy override.
NO_OVERRIDE_ACTION_TYPES = {
    "confirmatory_so2_run",
    "compounding_run",
    "publication_package",
    "code_change_governance_binding",
}


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _canonical_manifest(repo_root: Path, manifest_paths: list[str]) -> str:
    lines = []
    for rel in sorted(manifest_paths):
        p = (repo_root / rel).resolve()
        rp = p.relative_to(repo_root.resolve())
        lines.append(f"{rp.as_posix()} { _sha256_file(p)}")
    return "\n".join(lines) + ("\n" if lines else "")


def _git_head(repo_root: Path) -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(repo_root), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"git rev-parse HEAD failed: {r.stderr.strip()}")
    return r.stdout.strip()


def _git_is_dirty(repo_root: Path) -> bool:
    r = subprocess.run(["git", "status", "--porcelain"], cwd=str(repo_root), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"git status failed: {r.stderr.strip()}")
    return bool(r.stdout.strip())


def _load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _deny(action: str, reason: str) -> None:
    raise SystemExit(f"BLOCKED [{action}]: {reason}")


def verify_campaign_receipt(
    receipt: Dict[str, Any],
    *,
    action: str,
    action_type: str,
    entrypoint: str,
    repo_root: Path,
    trusted_approver_pubkeys: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Verify a campaign authorization receipt. Fail closed."""
    if not isinstance(receipt, dict):
        raise ValueError("receipt is not an object")
    if receipt.get("schema") != "cain42.campaign_auth_receipt.v1":
        raise ValueError("unknown receipt schema")
    required = ["schema","receipt_id","campaign_id","action_type","repo","commit","protocol_path",
                "protocol_sha256","code_manifest_sha256","parameters","resource_limits",
                "approver_id","approver_pubkey_hex","signature","issued_at","expires_at",
                "single_use_nonce","allowed_entrypoints"]
    missing = [k for k in required if k not in receipt]
    if missing:
        raise ValueError(f"receipt missing fields: {missing}")
    if receipt["action_type"] != action_type:
        raise ValueError(f"action_type mismatch: receipt={receipt['action_type']!r} expected={action_type!r}")
    if action_type not in PROTECTED_ACTION_TYPES:
        raise ValueError(f"unknown action_type {action_type!r}")
    if entrypoint not in (receipt.get("allowed_entrypoints") or []):
        raise ValueError(f"entrypoint {entrypoint!r} not allowed by receipt")

    # signature / trust root
    pub_hex = receipt["approver_pubkey_hex"]
    approver = receipt["approver_id"]
    if trusted_approver_pubkeys is not None:
        trusted = trusted_approver_pubkeys.get(approver)
        if not trusted:
            raise ValueError(f"untrusted approver {approver!r}")
        if trusted != pub_hex:
            raise ValueError("approver pubkey does not match trusted root")
    body = {k: v for k, v in receipt.items() if k != "signature"}
    pub = pub_from_hex(pub_hex)
    if not verify_obj(pub, body, receipt.get("signature", "")):
        raise ValueError("invalid receipt signature")

    # expiry
    import time as _time
    def parse_iso(ts: str) -> float:
        return _time.mktime(_time.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")) - _time.timezone
    now = _time.time()
    issued = parse_iso(receipt["issued_at"])
    expires = parse_iso(receipt["expires_at"])
    if issued > now + 60:
        raise ValueError("receipt issued in the future")
    if now > expires:
        raise ValueError("receipt expired")

    # commit binding
    head = _git_head(repo_root)
    if receipt["commit"] != head:
        raise ValueError(f"commit mismatch: receipt={receipt['commit']} head={head}")
    if receipt.get("worktree_clean_required", True) and _git_is_dirty(repo_root):
        raise ValueError("worktree dirty but receipt requires clean worktree")

    # protocol/manifest binding
    protocol = (repo_root / receipt["protocol_path"]).resolve()
    if not protocol.exists():
        raise ValueError(f"protocol not found: {receipt['protocol_path']}")
    actual_protocol = _sha256_file(protocol)
    if actual_protocol != receipt["protocol_sha256"]:
        raise ValueError("protocol hash mismatch")
    manifest_paths = receipt.get("manifest_paths") or []
    if manifest_paths:
        actual_manifest = hashlib.sha256(_canonical_manifest(repo_root, manifest_paths).encode("utf-8")).hexdigest()
        if actual_manifest != receipt["code_manifest_sha256"]:
            raise ValueError("code manifest hash mismatch")

    return {"ok": True, "reason": "ALLOW", "head": head, "protocol_sha256": actual_protocol}


def require_governance_context(action: str, *, action_type: str = "dev_run", entrypoint: str = "",
                               repo_root: Optional[Path] = None,
                               receipt_path_env: str = "RSIX_AUTH_RECEIPT",
                               allow_legacy_env: str = "RSIX_ALLOW_UNGUARDED_LEGACY",
                               trusted_approver_pubkeys: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
    """Fail-closed campaign guard.

    Default: DENY unless a valid authorization receipt is provided.
    Legacy override is possible ONLY for non-confirmatory action types and ONLY when
    explicitly enabled; it emits a warning and is not a substitute for authorization.
    """
    repo_root = Path(repo_root) if repo_root else Path(__file__).resolve().parents[1]
    receipt_path = os.environ.get(receipt_path_env, "").strip()
    legacy = os.environ.get(allow_legacy_env, "") == "1"

    # Legacy compatibility: old env RSIX_REQUIRE_GOVERNANCE is no longer an allow-gate.
    # It is ignored except that setting it does not grant execution.

    if receipt_path:
        p = Path(receipt_path)
        if not p.is_absolute():
            p = (repo_root / p).resolve()
        if not p.exists():
            _deny(action, f"receipt file not found: {p}")
        try:
            receipt = _load_json(p)
        except Exception as e:
            _deny(action, f"receipt unreadable: {e}")
        try:
            result = verify_campaign_receipt(
                receipt,
                action=action,
                action_type=action_type,
                entrypoint=entrypoint or action,
                repo_root=repo_root,
                trusted_approver_pubkeys=trusted_approver_pubkeys,
            )
            return {"mode": "receipt_verified", "receipt": receipt, "verification": result}
        except Exception as e:
            _deny(action, f"invalid authorization receipt: {e}")

    # No receipt: fail closed by default.
    if legacy and action_type not in NO_OVERRIDE_ACTION_TYPES:
        print(f"WARNING: UNGUARDED LEGACY OVERRIDE USED for {action} (action_type={action_type}). "
              f"This is NOT a CAIN-42 authorized governed execution.", file=sys.stderr)
        return {"mode": "legacy_override_unguarded", "warning": "NOT_AUTHORIZED"}
    if legacy and action_type in NO_OVERRIDE_ACTION_TYPES:
        _deny(action, f"legacy override forbidden for action_type={action_type}")

    _deny(action,
          "NO AUTHORIZATION -> NO EXECUTION. Provide a verified campaign receipt via "
          f"{receipt_path_env}=<path>. (Legacy non-confirmatory dev override requires explicit "
          f"{allow_legacy_env}=1 and is NOT governed authorization.)")
    return None
