# Loop Integrity

## Lifecycle (intended)
PROPOSE -> VALIDATE -> EVALUATE -> SELECT -> AUTHORIZE/ADOPT-GATE -> ADOPT -> VERIFY -> RECORD

## Enforced in code (current)
- Candidate generation/validation: invented programs validated by sandbox before acceptance (`invent.py`).
- Evaluation: program mechanisms prevalidated then executed in isolated worker; invalid worker results fail closed (`evaluator.py`).
- Adoption: `run_rsix.py` asserts adopted mechanism/policy identity matches selected candidate or incumbent/parent; equal-budget invariant for policy adoption; sandbox revalidates adopted program code; suite hashes and adopted code hash recorded.
- Lineage: per-generation lineage/config/evaluation/selector stats recorded.
- Verification: offline verifier reconstructs/checks key semantic bindings (lineage, manifest/config, summary-vs-generation evals, invention hashes/sandbox validity, checksum coverage).

## Gaps / not fully enforced
- No cryptographic authorization receipts signed by an independent authority.
- No append-only external transparency log.
- No full state-machine enum/transition engine with persisted transition ledger (integrity is asserted procedurally + verified offline).
- Selector inheritance is policy-controlled (default off) for legacy compatibility; not an externally authorized state transition.
