# Stage 14 independent verification

The verification was run from a **fresh anonymous clone**: no credentials, an empty HOME, and `env -i`. It checked out branch `campaign-governed-rsi-stage14-2026-12-21` at commit `2c383345b1787469dffc4b1677f43745bb53d1cd`.

```bash
git clone --branch campaign-governed-rsi-stage14-2026-12-21 https://github.com/cainstudio/cain-42-rsi-x repo && cd repo
sha256sum -c experiments/stage_14/EVIDENCE_SHA256SUMS.txt
python3 -I -B experiments/stage_14/verifier/verify14_diag.py . --reexec 6 --with-transfer --with-tests
```

| Item | Result |
|---|---|
| Clean tree before and after | 0 modified files both times |
| `sha256sum -c` (900 files) | OK |
| `verify14_diag.py` | **PASS 19/19** (`verification_logs/VERIFY14_fresh_clone_2c38334.json`) |
| Included checks | replay coverage and hashes; agreement with Stage 13 records; recomputation of replay, records, counterfactual (including transfer), E1–E6 verdicts with bootstrap CIs, verdict audit, L verdicts; accounting and quarantine; validation suite 39/39 on the published data; re-execution of 6 generations (hash and per-candidate truth gains) |
| Runtime | 21:25:34 → 21:39:25 UTC (about 14 minutes) |

These logs were added after the verified commit, so the 900-file manifest does not cover them. Their own hashes are in `verification_logs/SHA256SUMS.txt`.

**Limitation.** This verification was run by the same operator on the same host, using a fresh anonymous clone. It is not an external replication.

## Post-publication manifest failure (preserved)

A remote check at commit `afbfd58` found `sha256sum -c experiments/stage_14/EVIDENCE_SHA256SUMS.txt` **FAILED** for one file, `STAGE_14_STATUS.md`. Gate rows 8 and 9 had been edited after the manifest was built.

- The manifest entry for that file was corrected in the next commit.
- The full fresh-clone verification was **re-run at the corrected head** (second run below).
- The first run, at 2c38334, is kept.

## Final acceptance gate

| # | Requirement | Status |
|---|---|---|
| 1–7 | see `STAGE_14_STATUS.md` | PASS (item 7 as a proposal awaiting review) |
| 8 | All evidence published and independently verifiable | PASS: branch pushed and confirmed with `ls-remote`. The main README, evidence index and investor portal are updated in a separate commit on main, which was then verified on the remote. |
| 9 | Fresh anonymous clone reproduces offline verification | PASS: 19/19 |

**STAGE 14: COMPLETE** (diagnostic stage).

This verdict means only that the Stage 14 work is finished. It is **not** a positive scientific result: recursive improvement collapses, no inheritance effect was resolved, and second-order RSI is NOT SUPPORTED.

- AGI: NOT ESTABLISHED.
- RSI: EXPERIMENTAL.
- LEVEL E: NOT ESTABLISHED.
- Stage 15: PROPOSED, AWAITING HUMAN REVIEW. NO AUTHORIZATION → NO EXECUTION.
