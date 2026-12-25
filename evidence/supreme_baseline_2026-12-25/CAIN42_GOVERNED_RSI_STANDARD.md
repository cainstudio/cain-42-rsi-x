# CAIN-42 Governed Recursive Improvement Standard (GRIS)

**Version:** 0.1-DRAFT (planning artifact)  
**Date:** 2026-12-25  
**Status:** ARCHITECTURE DEFINED (spec draft). **NOT** an implemented/verified release claim.  
**Scope:** Specification for governing experimental recursive self-improvement actions in CAIN-42 RSI-X. This does not certify any existing deployment.

## 1. Purpose

Define the minimum mechanically enforceable, cryptographically verifiable, and independently auditable controls required before a CAIN-42 recursive-improvement action may be proposed, executed, evaluated, adopted, or publicly claimed.

## 2. Normative principles

1. NO AUTHORIZATION -> NO EXECUTION.
2. NO VERIFIED EVIDENCE -> NO CLAIM.
3. NO INDEPENDENT VERIFICATION -> NO INDEPENDENCE CLAIM.
4. NO CAUSAL EVIDENCE -> NO RECURSIVE IMPROVEMENT CLAIM.
5. NO STATISTICAL SUPPORT -> NO PERFORMANCE SUPERIORITY CLAIM.
6. NO VERIFIED NOVELTY -> NO HISTORICAL FIRST CLAIM.
7. NO EXPLICIT IP AUTHORIZATION -> NO PROPRIETARY SOURCE DISCLOSURE.
8. NO EXPLICIT RELEASE AUTHORIZATION -> NO PUSH, MERGE, RELEASE, OR PUBLICATION.

Default state is DENY / UNKNOWN / NOT ESTABLISHED.

## 3. System roles (separated)

| Role | May do | Must not do |
|---|---|---|
| Agent/Proposer | Propose candidate changes, produce proposal manifest | Self-authorize, self-adopt, sign own receipt as approver, modify governance/evidence |
| CAIN authorization service | Validate proposal schema/policy/scope, construct canonical proposal | Execute candidate, hold approver private key if separated |
| External Approver (human or independent key holder) | Sign/deny specific receipt | Modify candidate after approval; share key with worker/agent |
| MCPGate / Execution Gateway | Verify receipt+scope+policy+ledger+anchor; consume receipt atomically | Execute without valid receipt; mint receipts |
| Isolated Worker | Execute only authorized payload in bounded environment | Access signing keys, modify ledger authority, broaden scope |
| Independent Evaluator | Score result against frozen protocol/data | Use mutable/ad-hoc metrics post hoc; self-approve adoption |
| Adoption Authority | Approve/reject adoption by explicit rule | Adopt on missing/UNKNOWN evidence; bypass evaluator |
| ClawX / Evidence Store | Append/preserve evidence artifacts and manifests | Rewrite history; convert UNKNOWN to PASS |
| External Witness/Auditor | Independently verify signatures, receipts, lineage, claims | Depend on mutable worker-local state only |

A single process/user/host MAY NOT be represented as satisfying separated-role requirements.

## 4. Lifecycle (mandatory)

```text
Agent proposes
  -> CAIN validates proposal (schema/policy/scope/budget/manifest)
  -> External approver signs receipt (exact scope)
  -> MCPGate verifies (signature, trust, policy, expiry, revocation, target, payload hash,
                       actor/generation, execution_id, ledger_id, anchor/checkpoint)
  -> MCPGate atomically consumes receipt + opens execution record
  -> Isolated worker executes bounded job
  -> Worker emits result + artifacts + hashes
  -> Independent evaluator assesses against frozen preregistration/protocol
  -> Adoption authority decides (adopt/reject/hold) with separate authorization
  -> ClawX/evidence store appends verifiable evidence record
  -> Next generation inherits only verified adopted artifacts
```

Any missing/invalid step => FAIL CLOSED. No skip path.

## 5. Required artifacts

- Proposal (canonical JSON)
- Signed receipt (Ed25519, versioned, scoped)
- Trust store (public keys only, outside repo)
- Revocation list (outside repo; missing/corrupt => deny)
- Emergency stop control
- Policy object/hash
- Payload manifest (SHA-256)
- Ledger (append-only, hash-chained, anchored)
- Execution record (state machine)
- Evaluation report (frozen protocol binding)
- Adoption decision record
- Evidence manifest (SHA-256)
- Claim registry entry

## 6. Property matrix (normative)

Status values: `PROPOSED` (spec only), `OBSERVED_CODE` (code seen, not executed/audited), `VERIFIED_LOCAL` (locally tested), `INDEPENDENTLY_VERIFIED`, `FAIL`, `UNKNOWN`.

### A. Authorization integrity

| # | Property | Threat addressed | Enforcement location | Invariant | Verification method | Adversarial test | Required evidence | Known limitations | Status (this audit) |
|---|---|---|---|---|---|---|---|---|---|
| A1 | Default-deny authorization | Unauthorized execution | Gateway/guard entrypoint | No protected op executes without valid consumed receipt | Code review + negative tests | Call without receipt/env | Deny log + test | Guard must wrap every entrypoint | OBSERVED_CODE in 4f4; NOT PRESENT at e49e58dd |
| A2 | Cryptographically authenticated approver identity | Forged approval | signing/receipt verify + trust store | Receipt accepted only for trusted active key/principal/role | Unit/adversarial tests | Wrong key, unknown key, forged sig | Signature verify logs | Trust store custody is external assumption | OBSERVED_CODE |
| A3 | Explicit action-level permissions | Privilege broadening | receipt/grant check | Granted permissions subset of requested and allowed by policy | Unit tests | Grant unrequested permission | Deny evidence | Policy scope quality matters | OBSERVED_CODE |
| A4 | Exact repository and commit binding | Approval reuse on different code | proposal/receipt fields + verifier | Execution allowed only for bound repo/commit/tree | Verify manifest/commit hash | Change commit after approval | Mismatch deny | Must bind working tree, not just HEAD name | PROPOSED/partial (target/payload hash present; repo/tree binding needs explicit field enforcement) |
| A5 | Complete source/dependency manifest binding | Payload substitution | payload hash + manifest | Payload hash matches approved bytes/manifest | Hash verification | Modify payload after signing | Hash mismatch deny | Manifest completeness must be defined | OBSERVED_CODE for payload hash; manifest completeness UNKNOWN |
| A6 | Protocol/preregistration hash binding | Metric/protocol swap | proposal/evidence fields | Evaluation valid only for preregistered protocol hash | Verify hash | Swap protocol file | Mismatch deny | Not observed in 4f4 gateway | PROPOSED |
| A7 | Candidate/target identity binding | Wrong target execution | receipt target check | receipt.target == requested target | Unit test | Target mismatch | Deny evidence | Target canonicalization required | OBSERVED_CODE |
| A8 | Budget/resource-limit binding | Resource abuse | receipt limits + launcher/worker | Limits present and enforced at runtime | Runtime tests | Exceed CPU/mem/time | Kill/deny record | Launcher limits observed; full containment UNKNOWN | PARTIAL |
| A9 | Expiration/freshness enforcement | Stale receipt reuse | verify_receipt | now within [issued-skew, expires] | Time-based tests | Expired/not-yet-valid | Deny evidence | Clock skew allowance (300s) is trust tradeoff | OBSERVED_CODE |
| A10 | Single-use authorization tokens | Replay | ledger consume + unique execution_id | Receipt transitions ISSUED->CONSUMED once | Concurrency tests | Replay same receipt | Second attempt denied | Requires ledger+anchor | OBSERVED_CODE |
| A11 | Replay prevention | Cross-ledger/cross-run replay | ledger_id/execution_id/anchor checks | Receipt valid only for intended ledger/execution | Tests | Reuse on other ledger | Deny evidence | Depends on unique ledger identity | OBSERVED_CODE |
| A12 | Revocation/emergency-stop behavior | Compromised key/incident | revocation list + stop file checks | Revoked/stopped => deny | Tests/ops drill | Revoked receipt, stop file present | Deny evidence | Missing/corrupt revocation list fails closed (good) | OBSERVED_CODE |
| A13 | Separation of proposal/approval/execution/evaluation/adoption privileges | Self-approval/collusion | role separation + distinct keys/accounts | No role signs/executes/adopts its own unauthorized action | Process review + tests | Same actor as approver | Deny evidence | Same-host admin can collapse separation | PARTIAL (self-approval denied in code; operational separation UNKNOWN) |

### B. Execution integrity

| # | Property | Threat addressed | Enforcement location | Invariant | Verification method | Adversarial test | Required evidence | Known limitations | Status |
|---|---|---|---|---|---|---|---|---|---|
| B14 | Mandatory auth at actual execution boundary | Guard bypass | runner/operation/gateway guard used by every runner | Protected execution path calls gateway before action | Static+dynamic coverage | Call runner directly | Deny or no-op | Coverage unproven | PARTIAL |
| B15 | No unguarded alternate entrypoints | Side-channel execution | inventory + CI | Every executable protected or explicitly non-protected | Entrypoint scan + tests | Invoke alternate script/module | CI failure / deny | Scanner can miss dynamic paths | UNKNOWN |
| B16 | No direct-call bypass around gateway | Internal function abuse | internal APIs require auth context/consumed execution | Direct call without context fails | Unit tests | Call guarded function directly | Deny evidence | Python process-local context can be misused if imported unwisely | PARTIAL |
| B17 | Worker identity/execution-session binding | Confused deputy | execution_id + receipt binding | Result linked to one execution_id/receipt | Audit records | Reuse execution_id | Deny/inconsistent | Needs worker attestation for stronger guarantee | PARTIAL |
| B18 | Process/filesystem isolation | Escape/tampering | launcher/sandbox/container | Worker cannot read keys or write unauthorized paths | Sandbox tests | Read trust store/key; write outside workspace | Deny/log | 4f4 launcher shows rlimits only; no full sandbox proof | UNKNOWN/PARTIAL |
| B19 | Network/subprocess restrictions | Exfiltration/uncontrolled side effects | sandbox policy | No unauthorized network/subprocess | Policy tests | Attempt outbound/socket/subprocess | Blocked | Not evidenced in inspected code | UNKNOWN |
| B20 | Resource/time/budget enforcement | DoS/cost blowup | launcher + evaluator budgets | Exceeding limit terminates/fails closed | Fault tests | Infinite loop/memory bomb | Termination record | rlimits present; end-to-end budget enforcement unproven | PARTIAL |
| B21 | Safe crash recovery | Ambiguous duplicate execution | execution_state/recovery + ledger | Crash yields recoverable UNKNOWN/failed state, never silent success | Fault injection | Kill mid-run | Recovery record | Needs real crash tests | OBSERVED_CODE, UNVERIFIED |
| B22 | Explicit handling of UNKNOWN execution states | False success | execution state machine | UNKNOWN is not PASS/adopted | State tests | Interrupted write | UNKNOWN state | Requires discipline in all callers | PARTIAL |
| B23 | Prevention of duplicate/unauthorized adoption | Double-adopt/race | adoption guard + ledger + execution state | One authorized adoption per candidate/execution | Concurrency tests | Concurrent adopt | One success/others deny | Adoption path not fully inspected | UNKNOWN |
| B24 | Complete recording of execution outcomes | Evidence gaps | ledger + evidence manifest | Every attempt has start/end/UNKNOWN record | Audit completeness checks | Crash/deny paths | Complete chain | Needs enforced emission | PARTIAL |

### C. Evidence integrity

| # | Property | Threat addressed | Enforcement location | Invariant | Verification method | Adversarial test | Required evidence | Known limitations | Status |
|---|---|---|---|---|---|---|---|---|---|
| C25 | Cryptographically verifiable execution receipts | Forgery | Ed25519 signatures | Verify fails on altered receipt | Unit tests | Tamper field/signature | Verify output | Key custody external | OBSERVED_CODE |
| C26 | Complete input/output provenance | Unverifiable claims | manifests/hashes | Inputs/outputs hashed and linked | Manifest verify | Missing artifact | Verification failure | Completeness definition required | PARTIAL |
| C27 | Tamper-evident append-only evidence | Silent edit | hash-chained ledger + manifests | Any mutation detectable | Tamper tests | Alter log row | Detection | Anchor required for truncation detection | OBSERVED_CODE |
| C28 | Checkpoint/truncation detection | Log rollback | checkpoint anchor | Truncated/diverged log detected | Tests | Remove tail entries | Deny/inconsistent | Anchor trust/availability critical | OBSERVED_CODE |
| C29 | Replay/forgery resistance | Reused/fake records | nonce/ids/signature/ledger consume | Replays/forgeries rejected | Adversarial tests | Replay/forge | Deny evidence | Needs broad coverage | OBSERVED_CODE |
| C30 | Independent offline verification | Trust-me claims | offline verifier | Third party verifies without privileged access | Reproduction run | Verify on clean machine | Verifier output | Public verifier package incomplete | PARTIAL |
| C31 | Reproducible manifests/checksums | Hidden drift | SHA-256 manifests | Recomputed hashes match | checksum verification | Alter file | Hash mismatch | Must include all relevant artifacts | PARTIAL |
| C32 | Explicit evidence completeness checks | Missing evidence treated as pass | verifier/claim registry | Missing artifact => NOT VERIFIED | Negative tests | Remove required artifact | Fail closed | Must define required set | PROPOSED |
| C33 | Preservation of negative results | Survivorship bias | evidence policy/registry | Negative/inconclusive results remain published | Repo review | Attempt removal/suppression | Historical diff | Social/process control also needed | PARTIAL (policy stated) |
| C34 | Verifiable linkage auth->exec->eval->adoption | Broken provenance | IDs/hashes across records | Each edge references previous artifact IDs/hashes | Lineage verifier | Missing link | Verification failure | Not fully implemented | PROPOSED |

### D. Recursive improvement integrity

| # | Property | Threat addressed | Enforcement location | Invariant | Verification method | Adversarial test | Required evidence | Known limitations | Status |
|---|---|---|---|---|---|---|---|---|---|
| D35 | Candidate generation provenance | Unattributed changes | candidate manifests/code hashes | Candidate origin recorded | Manifest review | Missing provenance | Incomplete -> fail | Present partially in experiments | PARTIAL |
| D36 | Frozen parent-generation identity | Moving baseline | generation snapshots/manifests | Parent hash fixed before child run | Hash verify | Mutate parent | Mismatch | Observed in G0-G10 snapshots | PARTIAL |
| D37 | Independent candidate evaluation | Evaluator capture | separate evaluator authority/data | Evaluator independent of proposer/candidate | Process/test | Self-eval path | Separation evidence | Not established as independent service | UNKNOWN |
| D38 | Explicit adoption/rejection criteria | Ad hoc promotion | preregistered policy | Decision follows declared rule | Audit replay | Adopt failing candidate | Rule violation | Rules exist in harness but governance binding limited | PARTIAL |
| D39 | Causal inheritance verification | Spurious improvement | lineage+ablation/replay | Child gain attributable to adopted change | Controlled experiments | Swap parent/change only metadata | Causal report | Not established | NOT ESTABLISHED |
| D40 | Second-order improvement measurement | Confusing 1st/2nd order | preregistered meta-metric | Claim only from preregistered second-order design | Statistical analysis | Metric swap | CI/effect size | Existing result inconclusive | INCONCLUSIVE |
| D41 | Generational transfer measurement | Overfitting to dev suite | held-out/fresh tasks | Transfer measured on declared held-out families | Transfer tests | Leak holdout | Transfer report | Synthetic only so far | PARTIAL (synthetic) |
| D42 | Compounding improvement measurement | One-step gain marketed as compounding | multi-generation trend analysis | Compounding requires sustained repeated gains | Trend/stat tests | Single jump | Compounding report | Not observed | NOT ESTABLISHED |
| D43 | Regression/degradation detection | Silent regressions | eval gates/monitoring | Regressions detected and block adoption | Regression tests | Degraded candidate | Reject record | Limited domains | PARTIAL |
| D44 | Rollback and lineage preservation | Irreversible bad adoption | versioned snapshots + rollback auth | Prior generations recoverable; lineage intact | Rollback drill | Bad adopt | Rollback evidence | Governance-controlled rollback not proven | PARTIAL |
| D45 | Protection against self-authorized policy modification | Agent rewrites own rules | separate governance key/policy approval | Policy/guard changes require external approval and cannot be self-authorized | Adversarial tests | Agent edits policy/checker | Deny | Critical gap to prove | PROPOSED/UNKNOWN |

## 7. Compliance rule

A property is PASS only when: (1) enforcement location exists, (2) test/adversarial evidence exists, (3) evidence is reproducible, (4) independent review or independent reproduction exists where the claim requires it. Otherwise it is PARTIAL/OBSERVED_CODE/UNVERIFIED/NOT ESTABLISHED.

## 8. Current overall status (this audit)

- Governance spec: DRAFT.
- e49e58dd baseline enforcement: NOT PRESENT.
- 4f4 local worktree governance code: OBSERVED_CODE (static), UNVERIFIED by execution in this session.
- Operational separation / independent audit / scientific RSI compounding: NOT ESTABLISHED.
