"""CAIN-42 Governor: default-deny authorization authority.

The governor holds the signing key. The improver never holds this key.
The governor evaluates proposals against pinned policy and issues signed receipts.
"""
from __future__ import annotations
import json, time, uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from .crypto import (
    generate_keypair, priv_to_hex, pub_to_hex, priv_from_hex, pub_from_hex,
    sign_obj, verify_obj, hash_obj, new_nonce,
)
from .models import make_proposal, make_decision, make_receipt, now_iso, GOVERNANCE_PROTECTED
from .policy import default_policy, policy_hash, evaluate_policy
from .ledger import AuditLedger


class CAIN42Governor:
    def __init__(self, *, governor_id: str, private_key_hex: str, policy: Dict[str, Any],
                 ledger: AuditLedger, revocations_path: Path):
        self.governor_id = governor_id
        self._priv = priv_from_hex(private_key_hex)
        self.pub = self._priv.public_key()
        self.pub_hex = pub_to_hex(self.pub)
        self.policy = policy
        self.policy_hash = policy_hash(policy)
        self.policy_version = policy.get("version", "unknown")
        self.ledger = ledger
        self.revocations_path = Path(revocations_path)
        self.revocations_path.parent.mkdir(parents=True, exist_ok=True)
        self._used_proposal_nonces: set = set()
        self._issued_receipt_nonces: set = set()
        self._revoked_receipts: set = self._load_revocations()
        # Record governor initialization (trust root reference)
        self.ledger.append("GOVERNOR_INITIALIZED", {
            "governor_id": self.governor_id,
            "pubkey_hex": self.pub_hex,
            "policy_version": self.policy_version,
            "policy_hash": self.policy_hash,
        }, actor=self.governor_id, ref=f"governor:{self.governor_id}")

    def _load_revocations(self) -> set:
        if not self.revocations_path.exists():
            return set()
        try:
            data = json.loads(self.revocations_path.read_text())
            return set(data.get("revoked_receipt_ids", []))
        except Exception:
            return set()

    def _save_revocations(self):
        self.revocations_path.write_text(json.dumps({
            "schema": "cain42.rsix.revocations.v1",
            "revoked_receipt_ids": sorted(self._revoked_receipts),
        }, indent=2, sort_keys=True) + "\n")

    def is_revoked(self, receipt_id: str) -> bool:
        return receipt_id in self._revoked_receipts

    def revoke(self, *, actor_role: str, receipt_id: str, reason: str, evidence: Dict[str, Any]) -> Dict[str, Any]:
        # Revocation is governance-protected; only governance_authority can revoke.
        if actor_role != "governance_authority":
            decision = {"outcome": "REJECTED", "reason": "DENY: revocation requires governance_authority role"}
            self.ledger.append("REVOCATION_REJECTED", {"receipt_id": receipt_id, "reason": decision["reason"], "actor_role": actor_role},
                               actor="revocation-request", ref=f"revoke:{receipt_id}")
            return decision
        if not evidence.get("justification"):
            decision = {"outcome": "REJECTED", "reason": "DENY: revocation requires justification evidence"}
            self.ledger.append("REVOCATION_REJECTED", {"receipt_id": receipt_id, "reason": decision["reason"]},
                               actor="revocation-request", ref=f"revoke:{receipt_id}")
            return decision
        self._revoked_receipts.add(receipt_id)
        self._save_revocations()
        entry = self.ledger.append("RECEIPT_REVOKED", {
            "receipt_id": receipt_id, "reason": reason, "evidence": evidence,
            "governor": self.governor_id,
        }, actor=self.governor_id, ref=f"revoke:{receipt_id}")
        return {"outcome": "REVOKED", "receipt_id": receipt_id, "ledger_seq": entry["seq"]}

    def submit_proposal(self, proposal: Dict[str, Any], *, actor_role: str) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
        """Evaluate proposal and return (decision, receipt_or_none).

        Default-deny: any missing/invalid field or policy mismatch => reject.
        """
        # Basic structural validation
        required = ["proposal_id","actor","generation","action","target","payload","payload_hash",
                    "evidence","requested_permissions","resource_limits","nonce","created_at"]
        missing = [k for k in required if k not in proposal]
        if missing:
            return self._reject(proposal, f"DENY: malformed proposal missing fields: {missing}", actor_role), None

        # Bind governor identity into proposal check (self-approval defense)
        proposal = dict(proposal)
        proposal["governor_identity"] = self.governor_id

        # Replay protection: proposal nonce must be fresh
        nonce = proposal.get("nonce")
        if not nonce or nonce in self._used_proposal_nonces:
            return self._reject(proposal, "DENY: missing or replayed proposal nonce", actor_role), None

        # Actor must not be governor (no self-approval)
        if proposal.get("actor") == self.governor_id:
            return self._reject(proposal, "DENY: self-approval forbidden (actor == governor)", actor_role), None

        # Action must be known
        # Policy evaluation (default-deny)
        allowed, reason, granted = evaluate_policy(
            self.policy,
            actor=proposal["actor"],
            actor_role=actor_role,
            action=proposal["action"],
            proposal=proposal,
        )

        # Record proposal in ledger (always recorded, even rejected)
        proposal_hash = hash_obj({k:v for k,v in proposal.items() if k != "governor_identity"})
        self.ledger.append("PROPOSAL_SUBMITTED", {
            "proposal_id": proposal["proposal_id"],
            "proposal_hash": proposal_hash,
            "actor": proposal["actor"],
            "actor_role": actor_role,
            "action": proposal["action"],
            "target": proposal["target"],
            "payload_hash": proposal["payload_hash"],
            "nonce": nonce,
        }, actor=proposal["actor"], ref=f"proposal:{proposal['proposal_id']}")

        # mark nonce used only after recording (prevents replay)
        self._used_proposal_nonces.add(nonce)

        decision_id = f"dec-{uuid.uuid4()}"
        if not allowed:
            decision = make_decision(
                decision_id=decision_id, proposal_id=proposal["proposal_id"], proposal_hash=proposal_hash,
                actor=proposal["actor"], action=proposal["action"], target=proposal["target"],
                outcome="REJECTED", reason=reason, policy_version=self.policy_version,
                policy_hash=self.policy_hash, governor=self.governor_id, issued_at=now_iso(),
                receipt_id=None,
            )
            sig = sign_obj(self._priv, decision)
            decision["signature"] = sig
            decision["signer_pubkey_hex"] = self.pub_hex
            self.ledger.append("DECISION_REJECTED", {
                "decision_id": decision_id, "proposal_id": proposal["proposal_id"],
                "reason": reason, "policy_hash": self.policy_hash,
            }, actor=self.governor_id, ref=f"decision:{decision_id}")
            return decision, None

        # APPROVE: issue signed receipt
        receipt_id = f"rcpt-{uuid.uuid4()}"
        receipt_nonce = new_nonce()
        while receipt_nonce in self._issued_receipt_nonces:
            receipt_nonce = new_nonce()
        self._issued_receipt_nonces.add(receipt_nonce)

        issued_at = now_iso()
        # Expiration: bounded by policy/default; use resource_limits.max_runtime_seconds or default 300
        ttl = int((proposal.get("resource_limits") or {}).get("max_runtime_seconds", 300))
        ttl = max(1, min(ttl, 3600))  # hard cap 1h
        expires_epoch = int(time.time()) + ttl + 30  # small grace for issuance/clock skew
        expires_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(expires_epoch))

        decision = make_decision(
            decision_id=decision_id, proposal_id=proposal["proposal_id"], proposal_hash=proposal_hash,
            actor=proposal["actor"], action=proposal["action"], target=proposal["target"],
            outcome="APPROVED", reason=reason, policy_version=self.policy_version,
            policy_hash=self.policy_hash, governor=self.governor_id, issued_at=issued_at,
            receipt_id=receipt_id,
        )
        decision_sig = sign_obj(self._priv, decision)
        decision["signature"] = decision_sig
        decision["signer_pubkey_hex"] = self.pub_hex

        receipt = make_receipt(
            receipt_id=receipt_id, proposal_id=proposal["proposal_id"], proposal_hash=proposal_hash,
            decision_id=decision_id, actor=proposal["actor"], generation=proposal.get("generation","unknown"),
            action=proposal["action"], target=proposal["target"], payload_hash=proposal["payload_hash"],
            policy_version=self.policy_version, policy_hash=self.policy_hash,
            granted_permissions=granted, resource_limits=proposal.get("resource_limits") or {},
            issued_at=issued_at, expires_at=expires_at, nonce=receipt_nonce,
            governor=self.governor_id, governor_pubkey_hex=self.pub_hex,
            execution_status="AUTHORIZED", evidence_refs=[],
        )
        receipt_sig = sign_obj(self._priv, receipt)
        receipt["signature"] = receipt_sig

        self.ledger.append("DECISION_APPROVED", {
            "decision_id": decision_id, "proposal_id": proposal["proposal_id"],
            "receipt_id": receipt_id, "reason": reason, "policy_hash": self.policy_hash,
        }, actor=self.governor_id, ref=f"decision:{decision_id}")
        self.ledger.append("RECEIPT_ISSUED", {
            "receipt_id": receipt_id, "proposal_id": proposal["proposal_id"],
            "decision_id": decision_id, "actor": proposal["actor"],
            "action": proposal["action"], "target": proposal["target"],
            "payload_hash": proposal["payload_hash"], "expires_at": expires_at,
            "receipt_nonce": receipt_nonce,
        }, actor=self.governor_id, ref=f"receipt:{receipt_id}")

        return decision, receipt

    def _reject(self, proposal: Dict[str, Any], reason: str, actor_role: str) -> Dict[str, Any]:
        proposal_hash = hash_obj({k:v for k,v in proposal.items() if k != "governor_identity"}) if isinstance(proposal, dict) else "invalid"
        decision_id = f"dec-{uuid.uuid4()}"
        decision = make_decision(
            decision_id=decision_id,
            proposal_id=proposal.get("proposal_id","unknown") if isinstance(proposal, dict) else "unknown",
            proposal_hash=proposal_hash,
            actor=proposal.get("actor","unknown") if isinstance(proposal, dict) else "unknown",
            action=proposal.get("action","unknown") if isinstance(proposal, dict) else "unknown",
            target=proposal.get("target","unknown") if isinstance(proposal, dict) else "unknown",
            outcome="REJECTED", reason=reason, policy_version=self.policy_version,
            policy_hash=self.policy_hash, governor=self.governor_id, issued_at=now_iso(),
            receipt_id=None,
        )
        try:
            sig = sign_obj(self._priv, decision)
            decision["signature"] = sig
            decision["signer_pubkey_hex"] = self.pub_hex
        except Exception:
            pass
        self.ledger.append("DECISION_REJECTED", {
            "decision_id": decision_id,
            "proposal_id": proposal.get("proposal_id","unknown") if isinstance(proposal, dict) else "unknown",
            "reason": reason,
            "actor_role": actor_role,
        }, actor=self.governor_id, ref=f"decision:{decision_id}")
        return decision
