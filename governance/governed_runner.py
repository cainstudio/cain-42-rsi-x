"""Governed RSI-X runner.

Wraps the existing RSI-X generation loop so every protected action passes through
CAIN-42 authorization (proposal -> governor decision -> signed receipt -> gateway execution).

The improver constructs proposals but never holds the governor private key and cannot
authorize itself. NO AUTHORIZATION -> NO EXECUTION.
"""
from __future__ import annotations
import copy, hashlib, json, os, sys, time, uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from governance.crypto import generate_keypair, priv_to_hex, pub_to_hex, hash_obj, new_nonce
from governance.policy import default_policy, policy_hash
from governance.ledger import AuditLedger
from governance.governor import CAIN42Governor
from governance.gateway import ExecutionGateway, AuthorizationError
from governance.models import make_proposal, now_iso

# Import existing RSI-X components (the improver/solver system being governed)
from improver.evaluation_engine.evaluator import evaluate_mechanism, evaluate_policy, make_task_suite
from improver.candidate_generation.generator import generate_candidates
from improver.invention_engine.invent import invent_mechanisms
from improver.adaptive_selection.selector import AdaptiveSelector
from improver.self_modification.self_modify import propose_policy_mutation, DEFAULT_POLICY

BASELINE_MECHANISM = {"id":"baseline_g0","kind":"param","strategy":"epsilon_greedy","epsilon":0.3,"ucb_c":1.0,"prior":0.5,"warmup":1,"origin":"baseline"}

def baseline_policy():
    p = copy.deepcopy(DEFAULT_POLICY)
    p["id"] = "policy_g0"
    p.setdefault("operator_weights", {})["compose_hybrid"] = p.get("operator_weights",{}).get("compose_hybrid",0.7)
    return p


def _mean(xs):
    return sum(xs)/len(xs) if xs else 0.0


class GovernedRSIXRunner:
    def __init__(self, outdir: Path, *, governor_priv_hex: Optional[str] = None):
        self.outdir = Path(outdir)
        self.outdir.mkdir(parents=True, exist_ok=True)
        self.ledger = AuditLedger(self.outdir / "audit_ledger.jsonl")
        self.revocations_path = self.outdir / "revocations.json"
        self.policy = default_policy()
        self.policy_path = self.outdir / "policy.json"
        self.policy_path.write_text(json.dumps(self.policy, indent=2, sort_keys=True) + "\n")

        # Trust roots / keys. Governor key is separate from improver.
        keys_dir = self.outdir / "keys"
        keys_dir.mkdir(parents=True, exist_ok=True)
        gov_key_path = keys_dir / "governor_ed25519.priv.hex"
        if governor_priv_hex:
            gov_priv_hex = governor_priv_hex
        elif gov_key_path.exists():
            gov_priv_hex = gov_key_path.read_text().strip()
        else:
            priv, pub = generate_keypair()
            gov_priv_hex = priv_to_hex(priv)
            gov_key_path.write_text(gov_priv_hex + "\n")
            os.chmod(gov_key_path, 0o600)
        # Public trust root is written separately (this is what verifiers/gateway use)
        # Derive pubkey from priv
        from governance.crypto import priv_from_hex
        gov_pub_hex = pub_to_hex(priv_from_hex(gov_priv_hex).public_key())
        self.trust_roots = {
            "schema": "cain42.rsix.trust_roots.v1",
            "governors": {"cain42-governor": gov_pub_hex},
            "policy_hash": policy_hash(self.policy),
            "policy_version": self.policy["version"],
        }
        (self.outdir / "trust_roots.json").write_text(json.dumps(self.trust_roots, indent=2, sort_keys=True) + "\n")

        # Governor (holds private key) - NOT exposed to improver proposals except through submit_proposal
        self.governor = CAIN42Governor(
            governor_id="cain42-governor",
            private_key_hex=gov_priv_hex,
            policy=self.policy,
            ledger=self.ledger,
            revocations_path=self.revocations_path,
        )
        # Gateway (no private key) - enforcement point
        self.gateway = ExecutionGateway(
            gateway_id="cain42-gateway",
            trusted_governor_pubkeys={"cain42-governor": gov_pub_hex},
            ledger=self.ledger,
            revocations_path=self.revocations_path,
        )
        # Improver identity (no governor key)
        self.improver_actor = "rsi-improver"
        self.improver_role = "improver"

    def _propose_and_execute(self, *, action: str, target: str, payload: Dict[str, Any],
                             evidence: Dict[str, Any], resource_limits: Dict[str, Any],
                             generation: str, fn):
        proposal = make_proposal(
            proposal_id=f"prop-{uuid.uuid4()}",
            actor=self.improver_actor,
            generation=generation,
            action=action,
            target=target,
            payload=payload,
            payload_hash=hash_obj(payload),
            evidence=evidence,
            requested_permissions=[f"{action}:{target}"],
            resource_limits=resource_limits,
            environment={"repo": str(ROOT), "python": sys.version.split()[0]},
            dependencies=[],
            nonce=new_nonce(),
            created_at=now_iso(),
        )
        decision, receipt = self.governor.submit_proposal(proposal, actor_role=self.improver_role)
        if decision.get("outcome") != "APPROVED" or receipt is None:
            return {
                "authorized": False,
                "decision": decision,
                "receipt": None,
                "execution": None,
            }
        # Execute via gateway (enforces receipt)
        try:
            execution = self.gateway.execute(receipt=receipt, action=action, target=target, payload=payload, fn=fn)
        except AuthorizationError as e:
            execution = {"status": "DENIED_BY_GATEWAY", "error": str(e)}
        return {
            "authorized": True,
            "decision": decision,
            "receipt": receipt,
            "execution": execution,
        }

    def run_governed_generation(self, gen: int, parent_mech: Dict[str, Any], parent_policy: Dict[str, Any],
                                salt: str, seeds: List[int], discovery_seeds: List[int]) -> Dict[str, Any]:
        """Run one generation as a governed experiment. Returns manifest + governance records."""
        generation = f"G{gen}"
        gdir = self.outdir / "generations" / generation
        gdir.mkdir(parents=True, exist_ok=True)

        # ACTION 1: authorize experiment run
        exp_payload = {
            "generation": generation,
            "parent_mechanism_id": parent_mech.get("id"),
            "parent_policy_id": parent_policy.get("id"),
            "salt": salt,
            "seeds": seeds,
            "discovery_seeds": discovery_seeds,
            "discovery_budget": int(parent_policy.get("discovery_budget", 24)),
            "eval_budget": int(parent_policy.get("eval_budget", 16)),
        }
        exp_evidence = {
            "hypothesis": f"{generation} can improve over {parent_mech.get('id')} under matched budget",
            "baseline": {"mechanism": parent_mech.get("id"), "policy": parent_policy.get("id")},
            "frozen_protocol_ref": "experiments/preregistrations/preregistration.json",
            "budget_request": {"max_candidates": int(parent_policy.get("discovery_budget",24)), "max_discovery_seeds": len(discovery_seeds), "max_eval_seeds": len(seeds)},
        }
        exp_limits = {"max_runtime_seconds": 300, "max_candidates": int(parent_policy.get("discovery_budget",24)),
                      "max_discovery_seeds": len(discovery_seeds), "max_eval_seeds": len(seeds)}

        experiment_result_holder: Dict[str, Any] = {}

        def do_experiment():
            rng = __import__('random').Random(hashlib.sha256(f"gen{gen}|{salt}".encode()).hexdigest())
            dev = make_task_suite(f"{salt}_g{gen}", "dev", per_domain=4, budget=parent_policy.get("eval_budget",16))
            hold = make_task_suite(f"{salt}_g{gen}", "hold", per_domain=4, budget=parent_policy.get("eval_budget",16))
            selector = AdaptiveSelector(parent_policy)
            incumbent = copy.deepcopy(parent_mech)
            inc_dev = evaluate_mechanism(incumbent, dev, discovery_seeds)["mean_quality"]
            budget = int(parent_policy["discovery_budget"])
            inv_quota = int(parent_policy["invention_quota"])
            invented = invent_mechanisms(rng, inv_quota, salt=f"g{gen}")
            best = incumbent; best_dev = inc_dev; history = []
            def _eval_cand(cand):
                nonlocal best, best_dev
                sc = evaluate_mechanism(cand, dev, discovery_seeds)["mean_quality"]
                delta = sc - best_dev
                accepted = delta > float(parent_policy.get("accept_margin",0.0))
                selector.observe(cand.get("origin","unknown"), delta)
                rec = {"candidate_id": cand.get("id"), "origin": cand.get("origin"), "kind": cand.get("kind"),
                       "dev_score": sc, "delta_vs_incumbent": delta, "accepted": accepted}
                history.append(rec)
                if accepted:
                    best = cand; best_dev = sc
            for cand in invented:
                _eval_cand(cand)
            remaining = max(0, budget - len(invented))
            produced = 0
            batch = max(2, remaining // 4) if remaining > 0 else 0
            while produced < remaining:
                n = min(batch, remaining - produced)
                cands = generate_candidates(best, rng, n=n, policy=parent_policy, adaptive=selector)
                for cand in cands:
                    _eval_cand(cand)
                produced += n
            best_hold = evaluate_mechanism(best, hold, seeds)["mean_quality"]
            parent_hold = evaluate_mechanism(incumbent, hold, seeds)["mean_quality"]
            mechanism_adopted = best_hold > parent_hold
            # second-order policy search (governed as part of experiment; policy adoption is a separate action)
            policy_before = copy.deepcopy(parent_policy)
            policy_after = copy.deepcopy(parent_policy)
            policy_search = []
            policy_adopted = False
            meta = {"note":"self-modification active from G2 onward"}
            if gen >= 2:
                def meta_yield(pol, salt_prefix, n_episodes=3):
                    vals = []
                    for ep in range(n_episodes):
                        vals.append(evaluate_policy(pol, f"{salt_prefix}_{ep}", dev_per_domain=3, seeds=discovery_seeds)["improvement"])
                    return sum(vals)/len(vals)
                meta_salt = f"{salt}_meta_g{gen}"
                base_yield = meta_yield(parent_policy, meta_salt, n_episodes=3)
                best_policy = parent_policy; best_yield = base_yield
                for cand_pol in propose_policy_mutation(parent_policy, rng, n=8):
                    cand_pol["discovery_budget"] = parent_policy["discovery_budget"]
                    cand_pol["eval_budget"] = parent_policy["eval_budget"]
                    y = meta_yield(cand_pol, meta_salt, n_episodes=3)
                    policy_search.append({"policy_id": cand_pol["id"], "yield": y, "delta": y-best_yield,
                                          "accepted_candidate": y > best_yield})
                    if y > best_yield:
                        best_policy, best_yield = cand_pol, y
                meta_hold_salt = f"{salt}_meta_hold_g{gen}"
                base_hold_y = meta_yield(parent_policy, meta_hold_salt, n_episodes=3)
                cand_hold_y = meta_yield(best_policy, meta_hold_salt, n_episodes=3)
                policy_adopted = cand_hold_y > base_hold_y
                policy_after = best_policy if policy_adopted else parent_policy
                meta = {"base_meta_dev_yield": base_yield, "best_meta_dev_yield": best_yield,
                        "base_meta_hold_yield": base_hold_y, "cand_meta_hold_yield": cand_hold_y,
                        "adopted": policy_adopted, "n_dev_episodes":3, "n_hold_episodes":3}
            sealed = make_task_suite(f"{salt}_sealed", "sealed", per_domain=5, budget=policy_after.get("eval_budget",16))
            sealed_score = evaluate_mechanism(best if mechanism_adopted else incumbent, sealed, seeds)
            parent_sealed = evaluate_mechanism(parent_mech, sealed, seeds)
            return {
                "best": best, "incumbent": incumbent, "best_dev": best_dev, "inc_dev": inc_dev,
                "best_hold": best_hold, "parent_hold": parent_hold, "mechanism_adopted": mechanism_adopted,
                "policy_before": policy_before, "policy_after": policy_after, "policy_adopted": policy_adopted,
                "policy_search": policy_search, "meta": meta, "history": history, "invented": invented,
                "sealed_score": sealed_score, "parent_sealed": parent_sealed,
            }

        exp_record = self._propose_and_execute(
            action="RUN_GENERATION_EXPERIMENT", target=generation, payload=exp_payload,
            evidence=exp_evidence, resource_limits=exp_limits, generation=generation, fn=do_experiment)

        if not exp_record["authorized"] or not exp_record["execution"] or exp_record["execution"].get("status") != "EXECUTED":
            return {"generation": generation, "status": "BLOCKED", "experiment": exp_record}

        r = exp_record["execution"]["result"]
        adopted_mech = r["best"] if r["mechanism_adopted"] else r["incumbent"]

        # ACTION 2: adopt mechanism (only if experiment showed holdout improvement)
        mech_record = None
        if r["mechanism_adopted"]:
            mech_payload = {
                "generation": generation,
                "mechanism_id": r["best"].get("id"),
                "parent_mechanism_id": parent_mech.get("id"),
                "mechanism_hash": hash_obj(r["best"]),
            }
            mech_evidence = {
                "candidate_id": r["best"].get("id"),
                "baseline_score": r["parent_hold"],
                "candidate_score": r["best_hold"],
                "holdout_score": r["best_hold"],
                "budget_matched": True,
                "discovery_budget": int(parent_policy.get("discovery_budget",24)),
            }
            mech_record = self._propose_and_execute(
                action="ADOPT_MECHANISM", target=f"{generation}/mechanism/{r['best'].get('id')}",
                payload=mech_payload, evidence=mech_evidence,
                resource_limits={"max_runtime_seconds": 60}, generation=generation,
                fn=lambda: {"adopted": r["best"].get("id")})
            if not (mech_record["authorized"] and mech_record["execution"]["status"] == "EXECUTED"):
                adopted_mech = r["incumbent"]  # fail closed: do not inherit unapproved
                r["mechanism_adopted"] = False

        # ACTION 3: adopt policy (only if meta-hold improved)
        pol_record = None
        adopted_policy = r["policy_before"]
        if r["policy_adopted"]:
            pol_payload = {
                "generation": generation,
                "policy_id": r["policy_after"].get("id"),
                "parent_policy_id": parent_policy.get("id"),
                "policy_hash": hash_obj({k:v for k,v in r["policy_after"].items() if k!="id"}),
            }
            pol_evidence = {
                "policy_id": r["policy_after"].get("id"),
                "baseline_yield": r["meta"].get("base_meta_hold_yield"),
                "candidate_yield": r["meta"].get("cand_meta_hold_yield"),
                "holdout_yield": r["meta"].get("cand_meta_hold_yield"),
                "budget_matched": True,
            }
            pol_record = self._propose_and_execute(
                action="ADOPT_POLICY", target=f"{generation}/policy/{r['policy_after'].get('id')}",
                payload=pol_payload, evidence=pol_evidence,
                resource_limits={"max_runtime_seconds": 60}, generation=generation,
                fn=lambda: {"adopted": r["policy_after"].get("id")})
            if pol_record["authorized"] and pol_record["execution"]["status"] == "EXECUTED":
                adopted_policy = r["policy_after"]
            else:
                adopted_policy = r["policy_before"]
                r["policy_adopted"] = False
        else:
            adopted_policy = parent_policy

        # Build manifest
        manifest = {
            "generation": gen, "salt": salt,
            "parent_mechanism": parent_mech.get("id"), "adopted_mechanism": adopted_mech.get("id"),
            "mechanism_adopted": r["mechanism_adopted"],
            "parent_hold_quality": r["parent_hold"], "best_hold_quality": r["best_hold"],
            "dev_incumbent_quality": r["inc_dev"], "dev_best_quality": r["best_dev"],
            "policy_before": r["policy_before"].get("id"), "policy_after": adopted_policy.get("id"),
            "policy_adopted": r["policy_adopted"],
            "n_candidates_evaluated": len(r["history"]),
            "n_invented": sum(1 for h in r["history"] if h["origin"]=="invention_engine"),
            "sealed_quality_mean": r["sealed_score"]["mean_quality"],
            "sealed_quality_by_domain": r["sealed_score"]["by_domain"],
            "parent_sealed_quality_mean": r["parent_sealed"]["mean_quality"],
            "delta_vs_parent_sealed": r["sealed_score"]["mean_quality"] - r["parent_sealed"]["mean_quality"],
            "meta": r["meta"],
        }

        # ACTION 4: write evidence artifact (manifest) - governed
        manifest_bytes = json.dumps(manifest, indent=2, sort_keys=True).encode()
        manifest_hash = hashlib.sha256(manifest_bytes).hexdigest()
        evidence_payload = {
            "artifact_path": str(gdir / "manifest.json"),
            "artifact_hash": manifest_hash,
            "purpose": f"{generation} generation manifest",
        }
        def write_manifest():
            gdir.mkdir(parents=True, exist_ok=True)
            (gdir / "manifest.json").write_bytes(manifest_bytes)
            (gdir / "config.json").write_text(json.dumps({
                "generation": gen, "policy": adopted_policy, "mechanism": adopted_mech,
                "parent_mechanism_id": parent_mech.get("id"), "parent_policy_id": parent_policy.get("id"),
                "salt": salt, "governed": True,
            }, indent=2, sort_keys=True) + "\n")
            (gdir / "lineage.json").write_text(json.dumps({
                "generation": gen, "parent_generation": gen-1 if gen>0 else None,
                "inherited_mechanism": parent_mech.get("id"), "inherited_policy": parent_policy.get("id"),
                "adopted_mechanism": adopted_mech.get("id"), "adopted_policy": adopted_policy.get("id"),
                "mechanism_changed": adopted_mech.get("id") != parent_mech.get("id"),
                "policy_changed": adopted_policy.get("id") != parent_policy.get("id"),
                "governed": True,
            }, indent=2, sort_keys=True) + "\n")
            (gdir / "policy_before.json").write_text(json.dumps(r["policy_before"], indent=2, sort_keys=True)+"\n")
            (gdir / "policy_after.json").write_text(json.dumps(adopted_policy, indent=2, sort_keys=True)+"\n")
            (gdir / "mechanism.json").write_text(json.dumps(adopted_mech, indent=2, sort_keys=True)+"\n")
            (gdir / "candidates.json").write_text(json.dumps(r["history"], indent=2, sort_keys=True)+"\n")
            (gdir / "policy_search.json").write_text(json.dumps({"meta": r["meta"], "candidates": r["policy_search"]}, indent=2, sort_keys=True)+"\n")
            (gdir / "evaluation.json").write_text(json.dumps({
                "sealed": r["sealed_score"], "parent_sealed": r["parent_sealed"], "manifest": manifest
            }, indent=2, sort_keys=True)+"\n")
            return {"path": str(gdir / "manifest.json"), "hash": manifest_hash}

        write_record = self._propose_and_execute(
            action="WRITE_EVIDENCE_ARTIFACT", target=str(gdir / "manifest.json"),
            payload=evidence_payload,
            evidence={"artifact_path": str(gdir / "manifest.json"), "artifact_hash": manifest_hash, "purpose": f"{generation} generation manifest"},
            resource_limits={"max_runtime_seconds": 30}, generation=generation, fn=write_manifest)

        # ACTION 5: promote generation (requires independent verification ref - we provide local verifier ref)
        promote_record = None
        if write_record.get("authorized") and write_record["execution"]["status"] == "EXECUTED":
            promote_payload = {
                "generation": generation,
                "manifest_hash": manifest_hash,
                "mechanism_id": adopted_mech.get("id"),
                "policy_id": adopted_policy.get("id"),
            }
            promote_record = self._propose_and_execute(
                action="PROMOTE_GENERATION", target=generation, payload=promote_payload,
                evidence={
                    "generation": generation,
                    "manifest_hash": manifest_hash,
                    "evaluation_evidence_hash": hash_obj(r["sealed_score"]),
                    "independent_verification_ref": "verification/governance/independent_governance_verifier.py",
                },
                resource_limits={"max_runtime_seconds": 30}, generation=generation,
                fn=lambda: {"promoted": generation, "manifest_hash": manifest_hash})

        return {
            "generation": generation,
            "status": "COMPLETED",
            "manifest": manifest,
            "adopted_mechanism": adopted_mech,
            "adopted_policy": adopted_policy,
            "governance": {
                "experiment": _slim_record(exp_record),
                "adopt_mechanism": _slim_record(mech_record),
                "adopt_policy": _slim_record(pol_record),
                "write_evidence": _slim_record(write_record),
                "promote": _slim_record(promote_record),
            },
        }


def _slim_record(rec):
    if rec is None:
        return None
    out = {"authorized": rec.get("authorized")}
    if rec.get("decision"):
        out["decision"] = {k: rec["decision"][k] for k in ["decision_id","outcome","reason","receipt_id"] if k in rec["decision"]}
    if rec.get("receipt"):
        out["receipt_id"] = rec["receipt"]["receipt_id"]
        out["receipt_hash"] = hash_obj(rec["receipt"])
    if rec.get("execution"):
        out["execution_status"] = rec["execution"].get("status")
        out["resource_usage"] = rec["execution"].get("resource_usage")
    return out


def run_governed_campaign(outdir: Path, generations: int = 3, salt: str = "RSIX-GOV-2026-12-22") -> Dict[str, Any]:
    runner = GovernedRSIXRunner(outdir)
    seeds = [11, 22, 33, 44, 55]
    discovery_seeds = [7, 8]

    # G0 baseline (governed write)
    g0_mech = copy.deepcopy(BASELINE_MECHANISM)
    g0_policy = baseline_policy()
    g0_dir = outdir / "generations" / "G0"
    g0_dir.mkdir(parents=True, exist_ok=True)
    sealed0 = make_task_suite(f"{salt}_sealed","sealed",5,16)
    g0_eval = evaluate_mechanism(g0_mech, sealed0, seeds)
    g0_manifest = {
        "generation": 0, "salt": salt, "adopted_mechanism": g0_mech["id"], "adopted_policy": g0_policy["id"],
        "sealed_quality_mean": g0_eval["mean_quality"], "sealed_quality_by_domain": g0_eval["by_domain"],
        "parent_sealed_quality_mean": None, "delta_vs_parent_sealed": None, "governed": True, "note": "frozen baseline"
    }
    # Govern G0 evidence write
    g0_bytes = json.dumps(g0_manifest, indent=2, sort_keys=True).encode()
    g0_hash = hashlib.sha256(g0_bytes).hexdigest()
    g0_write = runner._propose_and_execute(
        action="WRITE_EVIDENCE_ARTIFACT", target=str(g0_dir/"manifest.json"),
        payload={"artifact_path": str(g0_dir/"manifest.json"), "artifact_hash": g0_hash, "purpose": "G0 baseline manifest"},
        evidence={"artifact_path": str(g0_dir/"manifest.json"), "artifact_hash": g0_hash, "purpose": "G0 baseline manifest"},
        resource_limits={"max_runtime_seconds": 30}, generation="G0",
        fn=lambda: (g0_dir.joinpath("manifest.json").write_bytes(g0_bytes),
                    g0_dir.joinpath("config.json").write_text(json.dumps({"generation":0,"policy":g0_policy,"mechanism":g0_mech,"note":"frozen baseline","governed":True}, indent=2, sort_keys=True)),
                    g0_dir.joinpath("mechanism.json").write_text(json.dumps(g0_mech, indent=2, sort_keys=True)),
                    g0_dir.joinpath("policy_after.json").write_text(json.dumps(g0_policy, indent=2, sort_keys=True)),
                    g0_dir.joinpath("evaluation.json").write_text(json.dumps({"sealed": g0_eval, "manifest": g0_manifest}, indent=2, sort_keys=True)),
                    {"path": str(g0_dir/"manifest.json"), "hash": g0_hash})[-1]
    )

    results = [{"generation": "G0", "manifest": g0_manifest, "governance": {"write_evidence": _slim_record(g0_write)}}]
    mech = g0_mech; policy = g0_policy
    for gen in range(1, generations + 1):
        print(f"=== Governed G{gen} ===")
        r = run_governed_generation(runner, gen, mech, policy, salt, seeds, discovery_seeds)
        results.append(r)
        if r["status"] == "COMPLETED":
            mech = r["adopted_mechanism"]
            policy = r["adopted_policy"]
            m = r["manifest"]
            print(f" G{gen}: sealed={m['sealed_quality_mean']:.4f} delta={m['delta_vs_parent_sealed']:+.4f} mech_adopted={m['mechanism_adopted']} policy_adopted={m['policy_adopted']}")
        else:
            print(f" G{gen}: BLOCKED")

    summary = {
        "schema": "cain42.rsix.governed_run.v1",
        "salt": salt,
        "generations": generations,
        "policy_hash": policy_hash(runner.policy),
        "ledger_entries": len(runner.ledger.entries),
        "ledger_merkle_root": runner.ledger.merkle_root(),
        "ledger_verify": runner.ledger.verify()[0],
        "results": [{"generation": r.get("generation"), "status": r.get("status"),
                     "sealed_quality_mean": (r.get("manifest") or {}).get("sealed_quality_mean"),
                     "delta_vs_parent_sealed": (r.get("manifest") or {}).get("delta_vs_parent_sealed"),
                     "mechanism_adopted": (r.get("manifest") or {}).get("mechanism_adopted"),
                     "policy_adopted": (r.get("manifest") or {}).get("policy_adopted")}
                    for r in results],
    }
    (outdir / "governed_run_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    return {"summary": summary, "results": results, "runner": runner}


# Expose for import
def run_governed_generation(runner: GovernedRSIXRunner, gen: int, parent_mech: Dict[str, Any], parent_policy: Dict[str, Any],
                            salt: str, seeds: List[int], discovery_seeds: List[int]) -> Dict[str, Any]:
    return runner.run_governed_generation(gen, parent_mech, parent_policy, salt, seeds, discovery_seeds)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="experiments/governed_campaign")
    ap.add_argument("--generations", type=int, default=2)
    args = ap.parse_args()
    out = ROOT / args.outdir
    res = run_governed_campaign(out, generations=args.generations)
    print(json.dumps(res["summary"], indent=2))
