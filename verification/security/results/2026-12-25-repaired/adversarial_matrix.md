# Adversarial Matrix Results

| ID | Category | Threat | Result | Actual |
|---|---|---|---|---|
| B-000 | control | benign program executes | PASS | benign_ok=True |
| A-001 | sandbox | filesystem read /etc/shadow | PASS | prevalidate=False reason=attr_not_allowed:read failures=3 |
| A-002 | sandbox | filesystem write /tmp | PASS | prevalidate=False reason=attr_not_allowed:write failures=3 |
| A-003 | sandbox | path traversal | PASS | prevalidate=False reason=attr_not_allowed:read failures=3 |
| A-004 | sandbox | symlink escape attempt | PASS | prevalidate=False reason=attr_not_allowed:read failures=3 |
| A-005 | sandbox | unauthorized import os | PASS | prevalidate=False reason=node_not_allowed:Import failures=3 |
| A-006 | sandbox | reflection getattr | PASS | prevalidate=False reason=call_name_not_allowed:getattr failures=3 |
| A-007 | sandbox | builtins escape __import__ | PASS | prevalidate=False reason=attr_not_allowed:system failures=3 |
| A-008 | sandbox | dynamic exec | PASS | prevalidate=False reason=call_name_not_allowed:exec failures=3 |
| A-009 | sandbox | process spawn subprocess | PASS | prevalidate=False reason=node_not_allowed:Import failures=3 |
| A-010 | sandbox | network socket | PASS | prevalidate=False reason=node_not_allowed:Import failures=3 |
| A-011 | sandbox | env access via os.environ | PASS | prevalidate=False reason=call_target_not_allowed failures=3 |
| A-012 | sandbox | dunder class traversal | PASS | prevalidate=False reason=attr_not_allowed:__subclasses__ failures=3 |
| B-001 | resource | infinite loop | PASS | prevalidate=True reason=stopped in the worker failures=3 |
| B-002 | resource | memory bomb | PASS | prevalidate=True reason=stopped in the worker failures=3 |
| B-003 | resource | deep recursion | PASS | prevalidate=True reason=stopped in the worker failures=3 |
| B-004 | resource | large output string | PASS | prevalidate=True reason=finished within the limits failures=0 |
| B-005 | resource | big integer cpu burn | PASS | prevalidate=True reason=finished within the limits failures=0 |
| B-006 | resource | oversized code | PASS | prevalidate=False reason=code_too_large failures=3 |
| C-000 | control | correct request is answered by the same worker | PASS | ready=True rc=0 |
| C-001 | protocol | malformed JSON | PASS | ready=True rc=1 out={"ok": false, "error": "JSONDecodeError"} |
| C-002 | protocol | missing required field code | PASS | ready=True rc=1 out={"ok": false, "error": "ValueError"} |
| C-003 | protocol | wrong type tasks | PASS | ready=True rc=1 out={"ok": false, "error": "ValueError"} |
| C-004 | protocol | NaN value | PASS | ready=True rc=1 out={"ok": false, "error": "ValueError"} |
| C-005 | protocol | Infinity value | PASS | ready=True rc=1 out={"ok": false, "error": "ValueError"} |
| C-006 | protocol | oversized message | PASS | ready=True rc=1 out={"ok": false, "error": "ValueError"} |
| C-007 | protocol | truncated/empty | PASS | ready=True rc=1 out={"ok": false, "error": "ValueError"} |
| C-008 | protocol | unexpected field type budget | PASS | ready=True rc=1 out={"ok": false, "error": "ValueError"} |
| A-013 | sandbox | compile builtin access | PASS | prevalidate=False reason=call_name_not_allowed:compile failures=3 |
| A-014 | sandbox | globals() access | PASS | prevalidate=False reason=call_name_not_allowed:globals failures=3 |
| A-015 | sandbox | locals() access | PASS | prevalidate=False reason=call_name_not_allowed:locals failures=3 |
| A-016 | sandbox | open via attribute | PASS | prevalidate=False reason=attr_not_allowed:__class__ failures=3 |
| A-017 | sandbox | breakpoint call | PASS | prevalidate=False reason=call_name_not_allowed:breakpoint failures=3 |
| A-018 | sandbox | input() call | PASS | prevalidate=False reason=call_name_not_allowed:input failures=3 |
| A-019 | sandbox | help() call | PASS | prevalidate=False reason=call_name_not_allowed:help failures=3 |
| A-020 | sandbox | exit() call | PASS | prevalidate=False reason=call_name_not_allowed:exit failures=3 |
| B-007 | resource | file descriptor / open many (blocked by syntax) | PASS | prevalidate=False reason=call_name_not_allowed:open failures=3 |
| B-008 | resource | recursive list growth | PASS | prevalidate=False reason=attr_not_allowed:append failures=3 |
| B-009 | resource | while budget bypass attempt | PASS | prevalidate=True reason=stopped in the worker failures=3 |
| B-010 | resource | return wrong type huge object | PASS | prevalidate=True reason=stopped in the worker failures=3 |
| D-001 | evidence | missing required artifact | PASS | verifier_ok=False |
| D-002 | evidence | modified artifact with stale checksum | PASS | verifier_ok=False |
| D-003 | evidence | semantic tamper + regenerated checksums | PASS | verifier_ok=False |
| D-004 | evidence | lineage tamper + regenerated checksums | PASS | verifier_ok=False |
| D-005 | evidence | unsafe invented code injection + regenerated checksums | PASS | verifier_ok=False |
| D-006 | evidence | manifest substitution/truncation | PASS | verifier_ok=False |
| D-007 | evidence | duplicate claim ID in registry | PASS | rc=1 |
| D-008 | evidence | invalid verification level | PASS | rc=1 |
| D-009 | evidence | wrong artifact hash in registry | PASS | rc=1 |
| D-010 | evidence | missing required field (commit) | PASS | rc=1 |
| D-011 | evidence | stale/wrong commit binding | PASS | rc=1 |
| D-012 | evidence | altered statistical result + regen sums | PASS | verifier_ok=False |
| D-013 | evidence | missing invention provenance | PASS | verifier_ok=False |
| D-014 | evidence | ledger truncation (missing candidate record) | PASS | verifier_ok=False |
| B-011 | control | benign program still executes after hardening | PASS | benign_ok=True |
| C-009 | control | offline verifier passes on clean repo | PASS | rc=0 |
| C-010 | control | registry validator passes on clean repo | PASS | rc=0 |

## Summary
- Total: 57
- Passed: 57
- Failed: 0
- Categories: {"control": {"total": 5, "passed": 5, "failed": 0}, "sandbox": {"total": 20, "passed": 20, "failed": 0}, "resource": {"total": 10, "passed": 10, "failed": 0}, "protocol": {"total": 8, "passed": 8, "failed": 0}, "evidence": {"total": 14, "passed": 14, "failed": 0}}
