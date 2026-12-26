#!/usr/bin/env python3
"""One manifest for every governed run, derived from its receipt, and what the run may be used for. Imports nothing from the engine.

    experiment_manifest.py check MANIFEST.json RECEIPT.json --repo CLONE --protocol PROTOCOL.json --files FOLDER
                                 [--trust TRUST.json] [--export LEDGER.json] [--log OUTPUT.txt] [--witness-log LOG.jsonl] [--witness-head HASH] [--commit SHA]
Exit: 0 the manifest is right, 1 it contradicts the evidence, 2 evidence is missing. `decision` says what the run may be used for.

scripts/campaign_run.py writes the manifest after each run. Nobody fills it in by hand: `check` first lets campaign_receipt_verifier.py check the receipt,
then derives the manifest again from receipt, protocol, git and the files of the run, and compares every field.

    source, permission, configuration, limits, outcome   from the receipt, whose hash is in the ledger
    reported     what the program wrote into campaign_result.json under "experiment". The file cannot be changed later; it can be wrong from the start
    measured     processor time and memory, noted by the launcher. Not in the ledger, so nobody can check them later
A value that nobody recorded is {"unavailable": reason}. It is never guessed.

Decisions. This program never says ACCEPT: no adoption with an own signature exists on this line, and comparing with controls needs a frozen analysis plan,
which protocol v2 has no place for. So the best outcome is REQUIRES_REVIEW.
    BLOCKED_AUTHORIZATION   permission or evidence of it is missing
    INVALID_EXPERIMENT      contradiction, rehearsal, not completed, over the limit, nothing counted, or a confirmatory run that leaves out what it must report
    REQUIRES_REVIEW         a valid run; `undecided` lists what people still have to settle
"""
import argparse, hashlib, importlib.util, json, math, subprocess, sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("campaign_receipt_verifier", Path(__file__).resolve().with_name("campaign_receipt_verifier.py")); V = importlib.util.module_from_spec(spec); spec.loader.exec_module(V)
SCHEMA, EVALUATOR = "rsix.experiment_manifest.v1", "improver/evaluation_engine/evaluator.py"
text, count, anything = (lambda x: isinstance(x, str) and 0 < len(x) <= 2000), (lambda x: type(x) is int and x >= 0), (lambda x: isinstance(x, dict))
number = lambda x: type(x) in (int, float) and math.isfinite(x)
REPORTED = {"generation_id": text, "parent_generation": text, "candidate_id": text, "dataset_id": text, "dataset_sha256": lambda x: isinstance(x, str) and bool(V.HEX.fullmatch(x)), "train_evaluation_separation": text, "random_seed": lambda x: text(x) or type(x) is int,
            "hyperparameters": anything, "search_configuration": anything, "candidate_count": count, "retry_count": count, "failure_count": count, "result": number, "confidence_interval": lambda x: isinstance(x, list) and len(x) == 2 and all(map(number, x)) and x[0] <= x[1], "statistical_analysis": text}
CONFIRMATORY = ("generation_id", "candidate_id", "dataset_id", "dataset_sha256", "train_evaluation_separation", "random_seed", "candidate_count", "failure_count", "result", "confidence_interval", "statistical_analysis")
MEASURED = {"cpu_seconds": lambda x: number(x) and x >= 0, "largest_process_bytes": count, "cpu_model": text, "cpu_count": count, "gpu_seconds": lambda x: number(x) and x >= 0}
UNDECIDED = ["G7 equal compute of all arms", "G8 better than every mandatory control", "G9 no protected group loses", "G10 complete lineage", "G12 adoption signed by another person"]


def values(given, kinds, why, name):
    """Every field of `kinds`, checked, or marked as unavailable. An unknown or wrong field is an error, not a gap."""
    V.need(isinstance(given, dict), f"{name}_is_no_object"); V.need(not set(given) - set(kinds), f"{name}_has_unknown_fields:{sorted(set(given) - set(kinds))}")
    out = {}
    for k, right in kinds.items():
        x = given.get(k, {"unavailable": why})
        V.need(x == {"unavailable": why} or right(x), f"{name}_wrong_value:{k}"); out[k] = x
    return out


def git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, timeout=60); V.need(r.returncode == 0, f"git:{args[0]}"); return r.stdout


def derive(receipt, protocol, repo, result, measured):
    """`result`: bytes of campaign_result.json or None. `measured`: what the launcher noted."""
    b, a = receipt["provenance"]["binding"], receipt["execution_accounting"]; V.need(V.sha(protocol) == b["protocol_sha256"], "another_protocol"); commit = b["commit_sha"]; told = {}
    listed = receipt["outputs"]["files"].get("campaign_result.json"); V.need((result is None) == (listed in (None, "deleted")) and (result is None or hashlib.sha256(result).hexdigest() == listed), "campaign_result_is_not_the_one_in_the_receipt")
    if result is not None:
        told = V.parse(result, "campaign_result"); told = told.get("experiment", {}) if isinstance(told, dict) else {}
    used, limit = a["task_runs"], b["compute_ceiling"]
    return {"schema": SCHEMA, "experiment_id": protocol["name"], "campaign_id": receipt["campaign_id"], "run_id": receipt["execution_id"], "kind": protocol["kind"], "question": protocol["question"],
            "source": {"repository": b["repository"], "commit": commit, "tree": git(repo, "rev-parse", f"{commit}^{{tree}}").decode().strip(), "worktree_clean": receipt["provenance"]["git_status_clean"], "source_files_sha256": b["code_manifest_sha256"],
                       "evaluator": {"path": EVALUATOR, "git_blob": git(repo, "rev-parse", f"{commit}:{EVALUATOR}").decode().strip()}},
            "protocol": {"version": protocol["schema"], "sha256": b["protocol_sha256"], "preregistration_sha256": b["protocol_sha256"] if protocol["kind"] == "confirmatory" else {"unavailable": "not a confirmatory run"}},
            "configuration": {"program": b["target"]["entrypoint"], "arguments": b["target"]["arguments"]}, "limits": limit,
            "outcome": {"state": a["terminal_state"], "exit_code": a["exit_code"], "stopped": a["stopped"], "evaluation_count": {"unavailable": "lost with the run"} if used is None else used, "within_limits": a["within_compute_ceiling"], "wall_seconds": a["finished_at_utc"] - a["started_at_utc"]},
            "reported": values(told, REPORTED, "not reported by the program", "reported"), "measured": values(measured, MEASURED, "not measured", "measured"),
            "references": {"authorization_id": receipt["authorization_ref"]["authorization_id"], "authorization_sha256": receipt["authorization_ref"]["payload_sha256"], "receipt_sha256": receipt["receipt_hash"], "written_files_sha256": V.sha(receipt["outputs"]["files"])}}


def decide(m, verdict):
    """(decision, reasons) from a manifest that fits its evidence, and the verdict of the receipt verifier."""
    if verdict == "INDETERMINATE": return "BLOCKED_AUTHORIZATION", ["evidence of the permission is incomplete"]
    gaps = [k for k in CONFIRMATORY if isinstance(m["reported"][k], dict) and "unavailable" in m["reported"][k]] if m["kind"] == "confirmatory" else []
    bad = [why for wrong, why in ((verdict != "PASS", "the receipt does not hold"), (m["kind"] == "rehearsal", "a rehearsal is no evidence"), (m["outcome"]["state"] != "COMPLETED", "not completed"), (m["outcome"]["within_limits"] is not True, "over the limit or not counted"), (m["outcome"]["evaluation_count"] == 0, "no evaluation was counted, so any number in it came from outside the gate")) if wrong] + [f"not reported: {k}" for k in gaps]
    return ("INVALID_EXPERIMENT", bad) if bad else ("REQUIRES_REVIEW", UNDECIDED)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("what", choices=["check"]); ap.add_argument("manifest", type=Path); ap.add_argument("receipt", type=Path)
    for o in ("trust", "repo", "protocol", "export", "files"): ap.add_argument(f"--{o}", type=Path, required=o in ("repo", "protocol", "files"))
    for o in ("log", "witness-log", "witness-head", "commit"): ap.add_argument(f"--{o}")
    a = ap.parse_args(); more = [x for o in ("trust", "repo", "protocol", "export", "files", "log", "witness_log", "witness_head", "commit") if getattr(a, o) is not None for x in (f"--{o.replace('_', '-')}", str(getattr(a, o)))]
    r = subprocess.run([sys.executable, "-I", "-B", V.__spec__.origin, "receipt", str(a.receipt), *more], capture_output=True, text=True); out = {"result": "FAIL", "decision": "INVALID_EXPERIMENT", "reasons": []}
    try:
        told = json.loads(r.stdout) if r.returncode in (0, 1, 2) and r.stdout.strip() else {"result": "FAIL"}; verdict = told["result"]; V.need(verdict in ("PASS", "INDETERMINATE"), f"receipt:{told.get('why') or told.get('reason') or 'FAIL'}")
        m = V.parse(a.manifest.read_bytes(), "manifest"); V.need(isinstance(m, dict) and m.get("schema") == SCHEMA, "unknown_manifest_version"); receipt, protocol = (V.parse(p.read_bytes(), n) for p, n in ((a.receipt, "receipt"), (a.protocol, "protocol")))
        given = m.get("measured"); V.need(isinstance(given, dict), "measured_is_no_object"); f = a.files / "campaign_result.json"
        right = derive(receipt, protocol, a.repo, f.read_bytes() if f.is_file() and not f.is_symlink() else None, {k: v for k, v in given.items() if v != {"unavailable": "not measured"}})
        wrong = sorted(k for k in set(m) | set(right) if k not in m or k not in right or V.canon(m[k]) != V.canon(right[k])); V.need(not wrong, f"differs_from_the_evidence:{wrong}")
        decision, reasons = decide(m, verdict); out = {"result": verdict, "decision": decision, "reasons" if decision != "REQUIRES_REVIEW" else "undecided": reasons, "not_shown": [*told.get("not_shown", []), "that `measured` and `reported` are true"]}
    except (V.Bad, OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        out["reasons"] = [str(exc) if isinstance(exc, V.Bad) else f"{type(exc).__name__}: {exc}"]
    print(json.dumps(out, indent=1)); return {"PASS": 0, "INDETERMINATE": 2}.get(out["result"], 1)


if __name__ == "__main__":
    raise SystemExit(main())
