# Stage 20.33 report

**The governed loop runs closed from end to end, with signed approvals and an outside witness. The improver itself was not shown to get better.**

AGI: NOT ESTABLISHED
SCIENTIFIC RSI: NOT ESTABLISHED
FULL RSI: NOT ESTABLISHED
LEVEL E: NOT ESTABLISHED
INDEPENDENT EXTERNAL SCIENTIFIC REPLICATIONS: 0

## The closed loop
One recorded run of five generations at commit `018b838`, through the existing `run_rsix.py`:

proposal → signed approval → exam drawn afterwards → receipts → check → signed adoption approval → witness certificate → atomic adoption → the next generation starts from the adopted solver and search knowledge.

| Generation | Exam gain, lower bound | Decision | Score on the sealed set |
|---|---|---|---|
| G0 | | start | 0.692 |
| G1 | +0.195, +0.177 | adopted | 0.871 |
| G2 | +0.017, +0.013 | adopted | 0.890 |
| G3 | +0.021, +0.013 | adopted | 0.915 |
| G4 | -0.004, -0.009 | **refused** | 0.915 |
| G5 | +0.000, -0.002 | **refused** | 0.915 |

16 approvals were signed, 5 exams numbered and 8 adoptions certified: 3 solvers and 5 states of search knowledge. [Lineage](IMPROVEMENT_LINEAGE.json) · [ledger](adaptive-run-ledger.json.gz) · [witness log](witness-log.jsonl)

Approver and witness had their own keys and processes, but ran on the same machine, and the approver signed everything it was asked. **This is not independent approval.**

## Claims
Local checks ran at `018b838` or later on this branch. CI results belong to a commit and are listed in the pull request, since a file cannot name its own commit.

| Claim | Level | Source and check |
|---|---|---|
| The loop runs closed with approvals, exam, receipts, adoption and inheritance | IMPLEMENTED, TESTED, LOCALLY VERIFIED | `ledger_verifier.py`, `replay_adaptive.py` on the recorded ledger |
| An older, cut, replaced or forked ledger is refused when a witness is used | IMPLEMENTED, TESTED, LOCALLY VERIFIED | [results](ADVERSARIAL_TEST_RESULTS.json) |
| All 32 requested attack cases behave as expected, 47 of 47 tests | TESTED, LOCALLY VERIFIED | `adversarial_results.py` |
| No confidential material found in this folder | LOCALLY VERIFIED | `check_public_evidence.py`, plus a private comparison with protected source |
| Learned search knowledge makes the improver better | **NOT ESTABLISHED** | [results](M3_EXPLORATORY_RESULTS.md) |
| Independently verified or replicated | **NOT ESTABLISHED** | Nobody outside the project has checked this commit |

SHA-256 of every file: [EVIDENCE_MANIFEST.json](EVIDENCE_MANIFEST.json), [SHA256SUMS.txt](SHA256SUMS.txt).

## Read next
[Security review](GOVERNANCE_SECURITY_AUDIT.md) · [threat model](THREAT_MODEL.md) · [architecture](M3_IMPROVER_ARCHITECTURE.md) · [owner decisions](M2_OWNER_DECISION_RECORD.md) · [disclosure policy](IP_DISCLOSURE_POLICY.md) · [reproduce](REPRODUCIBILITY.md) · [limits](LIMITATIONS.md) · [baseline](BASELINE.json) · [roadmap](../STAGE_42_ROADMAP.md)

## Milestones
| | Status after this stage |
|---|---|
| M1 | Engineering done; no outside review |
| M2 | Recorded, **not complete**: effect size, outside approver, witness, reviewer and owner's signature are missing |
| M3 | Built and tested, **criterion not met** |
| M4, M5, M6 | Not started. They need M2, and M5 also needs a working M3 |
| M7 | Not started. No CAIN, MCPGate or ClawX in the loop |
| M8 | Open. The auditor decides |
| M9 | Open. 0 replications |

**Stage 42 is not reached.**
