# Public evidence release: Stages 20.24, 20.25 and 20.26

**In short:** receipts and a local authorization ledger exist and are tested. They are not a production security boundary: ten gaps are demonstrated, and two of them are regressions that break a default full run. The Stage 20.24 checkpoint is preserved next to them and is **not integrated**.

## Repository state

| | |
|---|---|
| Published code | `304c6e0bbe0bea6692cedfe88f7a54e5c2112a97`, branch `rsix-max-evolution-2026-12-25` |
| Shared base | `4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1`, branch `audit/stage20.14-local-hardening` |
| Checkpoint | `d021ae5093d4d2aaa34885798abf5e8d5661ae46`, never merged |
| First Stage 20.27 package | `4030145e228a1b261d7581205ed30d1918bd6461`, branch `stage20.27-public-evidence-release` |
| This release | branch `stage20.27-verified-evidence-release`, built on that package and correcting it |

No program code differs from `304c6e0`. This release changes documents, evidence, checks, tests and workflows.

## What was checked for this release

Each version ran in a fresh clone. Logs are in [`stage20.27-publication/results/`](stage20.27-publication/results).

| Check | `304c6e0` | Checkpoint `d021ae5` |
|---|---|---|
| Unit tests in `tests/` | 33 passed | not applicable |
| Verification unit tests | 32 passed | 36 passed |
| Offline verifier | passed, 116 checks | passed, 116 checks |
| Registry validation, as shipped in that version | passed, but did not check commits | passed |
| Tamper tests | passed | passed |
| Live isolation and receipt cases | none exist | 33 of 33 passed |
| `quick_verify.sh` | **failed**: outdated manifest digest | not run |
| Default full run, `run_rsix.py run` | **failed**: `bad:scope.commit` | not run |

The first tamper and verification runs failed because the temporary disk was full. Those logs are kept as `failed-first-run-*`; the runs on another disk passed.

## Claim matrix

| Claim | Status | Limit |
|---|---|---|
| Receipts bind candidate, code, task, policy, controls and result by hash | IMPLEMENTED, TESTED, VERIFIED LOCALLY, CLEAN-CHECKOUT VERIFIED, PUBLISHED, CI-CONFIRMED | Unsigned by default; task contents not bound |
| Receipts can be checked by a separate program | IMPLEMENTED, TESTED, CLEAN-CHECKOUT VERIFIED, PUBLISHED, CI-CONFIRMED | Same project wrote both. Receipts of parameter candidates are refused (gap 10) |
| Durable local authorization, single use, expiry, revocation | IMPLEMENTED, TESTED, CLEAN-CHECKOUT VERIFIED, PUBLISHED | Accepts unregistered approvals. Not run by CI at `304c6e0` |
| Execution needs authorization | PARTIAL | Only in `evaluate_mechanism`; an environment variable turns it off |
| Adoption needs authorization in every production path | NOT ESTABLISHED | The hook is off by default and has no test |
| Receipt and adoption in one atomic step | NOT ESTABLISHED | Not completed |
| Several processes using one ledger safely | NOT ESTABLISHED | Not tested |
| Recovery after a crash | NOT ESTABLISHED | Only reopening the ledger is tested |
| CAIN governance, MCPGate, ClawX | NOT INTEGRATED | No code connects them here |
| External trust anchor, independent approver | NOT ESTABLISHED | The runner issues its own approvals |
| Strict seccomp allow-list | NOT ESTABLISHED | Not implemented; a deny-list is used |
| Host and kernel attestation | NOT ESTABLISHED | |
| Stage 20.24 checkpoint | PUBLISHED, NOT INTEGRATED | Its authorizer is a test fixture |
| Independent security audit of this increment | NOT PERFORMED | The December 24 audit covers `main`, not this code |
| Independent scientific replications | 0 | |
| AGI, scientific RSI, Level E | NOT ESTABLISHED | |

CLEAN-CHECKOUT VERIFIED means that this project repeated the check in a fresh clone on one host. It is not independent.

## What is withheld

Nothing was left out of the checkpoint bundle, the patch or the raw results. In the logs from this release, private folder names were replaced by `<clone>` and `<tmp>`. The original logs are kept privately. A search for tokens, keys, private paths and email addresses in the published files found none.

## Outstanding, in order

1. Fix the two regressions and add a test that runs the whole loop.
2. Close the other eight gaps, starting with approvals that nobody registered.
3. Reconcile the checkpoint file by file, and make adoption authorization the default.
4. Bind receipt and adoption in one transaction; test concurrent processes and crashes.
5. Connect a real decision service and an approver outside this project.
6. Independent audit and independent replication.
