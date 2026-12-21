# CAIN-42 / RSI-X: Investor evidence portal

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E / BOUNDED RSI: NOT ESTABLISHED · Independent external replications: 0**

This portal collects everything CAIN-42 has measured about governed recursive self-improvement (RSI): what worked, what
failed, and what is still open. Each result links to raw artifacts in this repository and states how strong it is.
Nothing here is a proof of RSI. Local passes are the project's own checks, not independent replication.

**Contact the project lead:** [LinkedIn](https://www.linkedin.com/in/vicentenoriega)

| Page | Contents |
|---|---|
| [Evidence catalog](EVIDENCE_CATALOG.md) | Every stage and campaign, its verdict, commit and evidence branch |
| [Key findings](KEY_FINDINGS.md) | The results that matter most, positive and negative |
| [Verify it yourself](VERIFY.md) | Commands that anyone can run on a fresh clone, with the expected output |
| [Claims and limits](CLAIMS_AND_LIMITS.md) | What is and is not claimed, plus known open problems |

## Where the project stands (2026-12-21)

| Area | Best evidence | Verdict |
|---|---|---|
| First-order improvement (RSI-X G0 to G5, synthetic suite) | +0.106 sealed quality, 95% CI [0.030, 0.183], 5 seeds | Supported in a narrow synthetic scope, **but under re-examination** (finding E0) |
| Compounding across generations | G0 to G1 jump, then 0.0 from G1 to G5 | **Not supported** (plateau) |
| Second-order ("the improver improves the improver") | Published run inconclusive (p=0.314). Preregistered rerun positive (+0.042) but deterministic and contradicting the published run | **Not established** |
| Governance: crash-safe, budget-bounded generational execution | Stage 10.13: 3/3 real SIGKILL runs. Stage 10.14: privilege-separated broker, adversarial 22/22, crash/restart 3/3, tamper 20/20 | **Engineering PASS within scope; programme status PARTIAL** |
| Scientific validity of the legacy evaluator | Finding E0: legacy parameter-mechanism scores depend only on the mechanism id | **Problem found and disclosed.** Stage 11 replaces the evaluator |
| Stage 11 (statistically gated, library-learning search) | Code plus pilot: the gate rejected all 6 candidates | **Work in progress.** No improvement claimed |
| Independent external replication | None | **Not established** |

## Fastest check (under a minute, read-only)

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
python3 verification/offline_verifier.py --root .      # expect "ok": true, 65 checks
git checkout campaign-governed-rsi-stage11-2026-12-21
python3 -I experiments/stage_11/E0_legacy_degeneracy.py /tmp/e0.json   # expect DEGENERATE_ON_ORIGINAL_DOMAINS
```
