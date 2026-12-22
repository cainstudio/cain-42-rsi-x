# Stage 25.30 Governance Exit Decision

Decision: **CONDITIONAL_GO** (bounded scope only)

## Permitted scope (evidence-backed)
- Representative governed execution path: `scripts/generate_status.py` via launcher + gateway consume + durable execution-state + parent-side output verification.
- Campaign entrypoints with demonstrated authorized execution/blocking evidence: run_campaign2.py, run_campaign3.py, run_campaign4b_dev.py (completed authorized); run_campaign4c.py interrupted fail-closed; unauthorized blocking for all 5.
- Receipt single-use atomic consumption (local SQLite WAL/FULL) demonstrated.

## Mandatory controls for any permitted run
- Signed receipt bound to exact op/target/payload/actor/policy; gateway validate + atomic consume.
- Durable execution-state record (CONSUMED->STARTED->COMPLETED/FAILED); no COMPLETED without parent verification.
- Fresh authorization for any retry after ambiguity/failure; never reuse consumed receipt.
- UNKNOWN recovery states require manual inspection; no auto-rerun.
- Disposable/isolated working copy for campaign runs; preserve evidence hashes.

## Unresolved / NOT GO
- Full A–M crash window matrix not completed.
- DB/WAL fault injection and cross-process recovery coordination incomplete.
- OS resource isolation not fully enforced (nproc/memory/disk/network/API gaps).
- Universal protected-path coverage not proven (static inventory partial).
- Independent offline execution-record verifier incomplete.
- No external security review / independent external replication.

## Consequence
Governance-only expansion may continue only for bounded, instrumented paths. No universal execution claim. No scientific RSI closure claim.
