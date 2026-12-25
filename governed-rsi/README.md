# Governed recursive improvement: the evidence

**Can recursive AI improvement be made cryptographically governed, fail-closed and independently verifiable? FIRME AI is building and publishing the evidence.**

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · FULL RSI-X LOOP: NOT ESTABLISHED · INDEPENDENT EXTERNAL REPLICATIONS: 0**

State of 25 December 2026. We do not claim to be the first. [What others did before us](CAIN42_PRIOR_ART_AND_NOVELTY_AUDIT.md) explains why.

## Where it stands
| Question | Answer today |
|---|---|
| Is there a written standard? | Yes, a first draft: [FCGRI](CAIN42_GOVERNED_RSI_SPECIFICATION.md), 15 properties |
| Does CAIN-42 meet it? | **No.** 7 properties met in tests, 6 in part, 2 not met |
| Can a run start without approval? | Not in the current engine, as far as we know: 115 attack tests pass. **On 25 December we found and closed three ways around that the tests had missed.** Two frozen old copies have no check: [details](CAIN42_LIMITATIONS_AND_OPEN_RISKS.md) |
| Can an outsider check a receipt? | Yes, with one file and no access to our engines: [how](CAIN42_GOVERNANCE_VERIFICATION.md) |
| Has an outsider done so? | **No** |
| Did the improver get better at improving? | **Not shown** |

## Check it in five seconds
Python 3.10 or newer, git and openssl 3. No account, no network.

```bash
python3 -I -B governed-rsi/verify_package.py
```

It checks every hash, then lets the receipt verifier judge one honest set of evidence and 19 forged or incomplete ones.

## Documents
| | |
|---|---|
| [Specification](CAIN42_GOVERNED_RSI_SPECIFICATION.md) | The standard, and how CAIN-42 scores against it |
| [Prior art and novelty](CAIN42_PRIOR_ART_AND_NOVELTY_AUDIT.md) | Closest earlier work, and what we may claim |
| [Threat model](CAIN42_THREAT_MODEL.md) | Which attackers are stopped, noticed, or neither |
| [Limits and open risks](CAIN42_LIMITATIONS_AND_OPEN_RISKS.md) | Known holes and what closes them |
| [Evidence registry](CAIN42_RSI_EVIDENCE_REGISTRY.md) | Every claim, its evidence and its status |
| [Verification](CAIN42_GOVERNANCE_VERIFICATION.md) | Check the package, the attacks and a receipt |
| [Receipt specification](CAIN42_EXECUTION_RECEIPT_SPECIFICATION.md) | Approval, receipt, ledger, witness |
| [Attack catalogue](CAIN42_ADVERSARIAL_TEST_CATALOG.md) | What was tried, and what was not |
| [Replication guide](CAIN42_INDEPENDENT_REPLICATION_GUIDE.md) | For outside reviewers |
| [conformance.json](conformance.json), [MANIFEST.json](MANIFEST.json), [SHA256SUMS](SHA256SUMS) | For machines |
