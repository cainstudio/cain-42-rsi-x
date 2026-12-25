"""Runs the tests behind each governance invariant and writes GOVERNANCE_INVARIANTS.md. A failed or skipped test fails the invariant.
usage: RSIX_REQUIRE_SANDBOX=1 python3 -B governance_invariants.py   (from the repository root)
"""
import os, re, subprocess, sys, tempfile, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
A, G = "tests/authorization/", "tests/governance/"
RULES, PROC, AUTH = A + "test_adoption_rules.py", A + "test_adoption_processes.py", A + "test_authorization.py"
INVARIANTS = [
 ("Self-authorisation", "Production mode never approves itself and needs the pinned key. Local development mode DOES approve itself, by design, and says so in every record.",
  ["tests/governance/test_entry_points.py::test_production_mode_never_approves_itself", "tests/governance/test_entry_points.py::test_production_adoption_needs_the_pinned_key", "tests/authorization/test_authorization.py::test_production_mode_rejects_local_dev_autoauth", "tests/governance/test_entry_points.py::test_runner_needs_an_approver_and_the_committed_parent"]),
 ("Forged receipts", "", ["tests/receipts/test_execution_receipts.py", "tests/authorization/test_adoption_rules.py::test_wrong_receipt_cannot_support_a_proposal", "tests/authorization/test_adoption_rules.py::test_summary_must_follow_from_rows", "tests/authorization/test_adoption_rules.py::test_offline_verifier_finds"]),
 ("Replay", "", ["tests/authorization/test_authorization.py::test_reused_authorization_rejected", "tests/authorization/test_process_recovery.py::test_restart_after_consumption_blocks_replay", "tests/authorization/test_adoption_processes.py::test_receipt_replay_from_other_processes", "tests/authorization/test_adoption_processes.py::test_retries_after_commit", "tests/authorization/test_adoption_rules.py::test_old_parent_cannot_return"]),
 ("Interrupted executions and crash recovery", "An execution killed midway is recorded as outcome unknown. Exactly-once execution is not claimed.", [A + "test_process_recovery.py", PROC + "::test_killed_during_execution", PROC + "::test_killed_during_adoption", PROC + "::test_killed_during_recovery", "tests/governance/test_real_loop.py::test_kill_the_whole_run_and_recover"]),
 ("Unauthorised adoption or generation promotion", "", ["tests/governance/test_entry_points.py::test_denied_adoption_keeps_the_incumbent", "tests/authorization/test_adoption_rules.py::test_approval_for_something_else", "tests/authorization/test_adoption_rules.py::test_expired_revoked_unregistered_and_missing_approval", "tests/authorization/test_adoption_rules.py::test_first_configuration_needs_its_own_approval", "tests/authorization/test_authorization.py::test_execution_auth_cannot_be_used_for_adoption", "tests/authorization/test_adoption_rules.py::test_database_refuses_forbidden_transitions"]),
 ("Privilege escalation", "PARTLY TESTED: candidates are sandboxed and never receive the answers. The runs here were started as root; the owner of the machine can replace code, key and database.", ["tests/adversarial/test_sandbox.py", "tests/isolation/test_isolation_gate.py", "tests/governance/test_real_loop.py::test_worker_never_receives_the_answers", "tests/governance/test_entry_points.py::test_candidate_never_runs_in_the_calling_process"]),
 ("Evidence truncation", "An older copy or a cut history is noticed only by someone who holds the newest history hash.", ["tests/authorization/test_adoption_rules.py::test_corrupted_and_truncated_database", "tests/authorization/test_adoption_rules.py::test_ledger_edited_with_its_guards_removed_is_refused", "tests/authorization/test_adoption_rules.py::test_expected_head_finds_a_replaced_history", "tests/authorization/test_adoption_rules.py::test_older_copy_put_back_is_noticed", "tests/authorization/test_adoption_rules.py::test_results_cannot_be_left_out"]),
 ("Cross-tenant contamination", "NOT APPLICABLE as such: RSI-X has no tenants. The nearest property is tested: an approval works in one ledger only.", ["tests/authorization/test_adoption_rules.py::test_approval_works_in_one_ledger_only"]),
 ("Malformed inputs", "", ["tests/authorization/test_adoption_rules.py::test_malformed_or_stale_proposal", "tests/governance/test_entry_points.py::test_command_line_fails_closed", "tests/authorization/test_process_recovery.py::test_corrupted_ledger_file_fails_closed", "tests/governance/test_real_loop.py::test_parent_enforces_budget_and_protocol"]),
 ("Statistical manipulation", "Holds for engine `paired` only. The rules of the engines `legacy` and `race` can still be passed by a worse candidate that knows or chooses its tasks.", [G + "test_exam.py", "tests/governance/test_paired_evaluation.py::test_gate_refuses_a_copy_and_any_other_task_count"]),
]
NOT_COVERED = "MCPGate and ClawX are not connected to RSI-X: the ledger enforces approvals here. No outside party has audited this commit."


def run(files):
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "r.xml"
        subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "junit_family=xunit1", f"--junitxml={report}", *files], stdout=subprocess.DEVNULL)
        return [(c.get("file") + "::" + re.sub(r"\[.*", "", c.get("name"), flags=re.S), not len(c)) for c in ET.parse(report).iter("testcase")]


if __name__ == "__main__":
    os.environ["RSIX_REQUIRE_SANDBOX"] = "1"
    wanted = sorted({t for _, _, tests in INVARIANTS for t in tests})
    slow = [t for t in wanted if PROC in t or "test_process_recovery" in t]
    loop = [t for t in wanted if "test_real_loop" in t]
    rest = [t for t in wanted if t not in slow + loop]
    with ThreadPoolExecutor(3) as pool:
        results = [r for part in pool.map(run, (slow, loop, rest)) for r in part]
    lines, bad = ["# Governance invariants, Stage 20.32", "", "Written by `governance_invariants.py`. Internal tests, not an outside audit.", "",
                  "| Invariant | Passed | Limits |", "|---|---|---|"], 0
    for name, limit, tests in INVARIANTS:
        ran = [ok for t in tests for n, ok in results if n == t or n.startswith(t + "::")]
        complete = all(any(n == t or n.startswith(t + "::") for n, _ in results) for t in tests)
        good = complete and all(ran); bad += not good
        lines.append(f"| {name} | {'' if good else '**FAILED** '}{sum(ran)} of {len(ran)} | {limit or 'none known beyond LIMITATIONS.md'} |")
    lines += ["", NOT_COVERED, ""]
    Path(__file__).with_name("GOVERNANCE_INVARIANTS.md").write_text("\n".join(lines))
    print("\n".join(lines)); raise SystemExit(bool(bad))
