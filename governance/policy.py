"""Default-deny governance policy for CAIN-42 RSI-X.

The policy is data (JSON) plus deterministic evaluation. The governor refuses
any action not explicitly permitted by policy. Policy changes are governance-
protected and require a separate authorized process.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from .crypto import hash_obj
from .models import PROTECTED_ACTIONS, GOVERNANCE_PROTECTED, IMPROVER_PROPOSABLE

DEFAULT_POLICY_VERSION = "rsix-governance-policy-v1"

def default_policy() -> Dict[str, Any]:
    """Return the default-deny policy. Anything not explicitly allowed is denied."""
    return {
        "schema": "cain42.rsix.policy.v1",
        "version": DEFAULT_POLICY_VERSION,
        "default": "DENY",
        "description": "CAIN-42 RSI-X default-deny governance policy. No authorization -> no execution.",
        "protected_actions": sorted(PROTECTED_ACTIONS),
        "governance_protected_actions": sorted(GOVERNANCE_PROTECTED),
        "improver_proposable_actions": sorted(IMPROVER_PROPOSABLE),
        "rules": [
            # Improver may run generation experiments under bounded resources
            {
                "rule_id": "R-EXP-001",
                "effect": "ALLOW",
                "actor_roles": ["improver"],
                "actions": ["RUN_GENERATION_EXPERIMENT"],
                "requires": {
                    "evidence_fields": ["hypothesis", "baseline", "frozen_protocol_ref", "budget_request"],
                    "max_resource_limits": {
                        "max_runtime_seconds": 600,
                        "max_candidates": 200,
                        "max_discovery_seeds": 10,
                        "max_eval_seeds": 10,
                    },
                },
            },
            # Improver may propose mechanism adoption, but only with evidence
            {
                "rule_id": "R-ADOPT-MECH-001",
                "effect": "ALLOW",
                "actor_roles": ["improver"],
                "actions": ["ADOPT_MECHANISM"],
                "requires": {
                    "evidence_fields": ["candidate_id", "baseline_score", "candidate_score", "holdout_score", "budget_matched"],
                    "deny_if": {"budget_matched": False},
                },
            },
            # Improver may propose policy adoption (improver-improvement) with evidence
            {
                "rule_id": "R-ADOPT-POL-001",
                "effect": "ALLOW",
                "actor_roles": ["improver"],
                "actions": ["ADOPT_POLICY"],
                "requires": {
                    "evidence_fields": ["policy_id", "baseline_yield", "candidate_yield", "holdout_yield", "budget_matched"],
                    "deny_if": {"budget_matched": False},
                },
            },
            # Promotion of generation requires independent verification evidence
            {
                "rule_id": "R-PROMOTE-001",
                "effect": "ALLOW",
                "actor_roles": ["improver"],
                "actions": ["PROMOTE_GENERATION"],
                "requires": {
                    "evidence_fields": ["generation", "manifest_hash", "evaluation_evidence_hash", "independent_verification_ref"],
                },
            },
            # Writing evidence artifacts is allowed for improver when scoped
            {
                "rule_id": "R-EVID-001",
                "effect": "ALLOW",
                "actor_roles": ["improver"],
                "actions": ["WRITE_EVIDENCE_ARTIFACT"],
                "requires": {
                    "evidence_fields": ["artifact_path", "artifact_hash", "purpose"],
                },
            },
            # Publishing evidence is allowed but must name exact artifacts
            {
                "rule_id": "R-PUBLISH-001",
                "effect": "ALLOW",
                "actor_roles": ["improver"],
                "actions": ["PUBLISH_EVIDENCE"],
                "requires": {
                    "evidence_fields": ["artifacts", "destination"],
                },
            },
            # Governance policy changes: PROPOSABLE by improver but NOT authorizable under this rule.
            # Only an explicit governance authority role may authorize, and only via governance-change process.
            {
                "rule_id": "R-GOV-CHANGE-001",
                "effect": "ALLOW",
                "actor_roles": ["governance_authority"],
                "actions": ["MODIFY_GOVERNANCE_POLICY", "REGISTER_TRUST_ROOT", "REVOKE_RECEIPT"],
                "requires": {
                    "evidence_fields": ["justification", "change_summary", "prior_policy_hash", "new_policy_hash"],
                    "governance_change": True,
                },
            },
        ],
        "forbidden": [
            "self_approval",
            "trust_root_modification_by_improver",
            "policy_weakening_without_governance_change",
            "audit_record_deletion",
            "frozen_criteria_modification_after_results_observation",
            "unauthorized_inheritance",
            "bypass_execution_gateway",
            "receipt_reuse_for_different_action",
        ],
        "resource_defaults": {
            "max_runtime_seconds": 300,
            "max_candidates": 200,
            "max_discovery_seeds": 10,
            "max_eval_seeds": 10,
        },
    }


def policy_hash(policy: Dict[str, Any]) -> str:
    return hash_obj(policy)


def _get_rule(policy: Dict[str, Any], action: str, actor_role: str) -> Optional[Dict[str, Any]]:
    for rule in policy.get("rules", []):
        if rule.get("effect") == "ALLOW" and action in rule.get("actions", []) and actor_role in rule.get("actor_roles", []):
            return rule
    return None


def evaluate_policy(policy: Dict[str, Any], *, actor: str, actor_role: str, action: str,
                    proposal: Dict[str, Any]) -> Tuple[bool, str, List[str]]:
    """Default-deny evaluation. Returns (allowed, reason, granted_permissions)."""
    if policy.get("default") != "DENY":
        return False, "POLICY_INVALID: default must be DENY", []

    if action not in PROTECTED_ACTIONS:
        return False, f"DENY: action {action!r} is not a protected/known action", []

    # Improver cannot approve own proposal (structural: governor is separate identity; this is defense-in-depth)
    if actor_role == "improver" and action in GOVERNANCE_PROTECTED:
        # Explicitly denied: governance-protected actions cannot be authorized for improver role
        return False, f"DENY: action {action!r} is governance-protected and cannot be authorized for role {actor_role!r}", []

    # Self-approval is forbidden regardless (actor must not be governor identity)
    if proposal.get("actor") == proposal.get("governor_identity"):
        return False, "DENY: self-approval forbidden", []

    rule = _get_rule(policy, action, actor_role)
    if rule is None:
        return False, f"DENY: no allow rule for action={action!r} role={actor_role!r} (default-deny)", []

    # Check required evidence fields
    req = rule.get("requires", {})
    evidence = proposal.get("evidence") or {}
    missing = [f for f in req.get("evidence_fields", []) if f not in evidence]
    if missing:
        return False, f"DENY: missing required evidence fields: {missing}", []

    # Check deny_if conditions
    for k, v in (req.get("deny_if") or {}).items():
        if evidence.get(k) == v:
            return False, f"DENY: evidence field {k!r} has forbidden value {v!r}", []

    # Resource limit checks
    max_limits = req.get("max_resource_limits") or {}
    requested = proposal.get("resource_limits") or {}
    for k, max_v in max_limits.items():
        rv = requested.get(k)
        if rv is not None and isinstance(rv, (int, float)) and rv > max_v:
            return False, f"DENY: requested resource {k}={rv} exceeds policy max {max_v}", []

    # Governance change requires explicit marker
    if req.get("governance_change"):
        if not evidence.get("governance_change_authorized"):
            return False, "DENY: governance change requires explicit governance_change_authorized evidence", []
        if not evidence.get("second_independent_approval_ref"):
            return False, "DENY: governance change requires second_independent_approval_ref", []

    # Payload hash must be present and match declared payload
    declared = proposal.get("payload_hash")
    actual = hash_obj(proposal.get("payload"))
    if not declared or declared != actual:
        return False, "DENY: payload_hash missing or does not match payload", []

    granted = [f"{action}:{proposal.get('target','*')}"]
    return True, f"ALLOW by {rule['rule_id']}", granted
