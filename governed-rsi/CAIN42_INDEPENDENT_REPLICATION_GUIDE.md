# Guide for outside reviewers

You need none of our private engines, keys or data. Please publish what you find, above all if it goes against us.

## Security review
1. Run [the verification](CAIN42_GOVERNANCE_VERIFICATION.md) from your own clone.
2. Read `improver/governance/permit.py` and `campaign_gate.py` at `c2414c1`, about 600 lines.
3. Get a calculation out of the engine without approval. We found and closed [three ways](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/research/stage20_36_2/RSIX_ALLOWED_CHECK_BYPASS_2026-12-25.md); look for a fourth.
4. Get PASS from the verifier for evidence that is wrong or incomplete.
5. Write your own verifier from the [specification](CAIN42_EXECUTION_RECEIPT_SPECIFICATION.md) alone, and compare the answers on the fixture.

## Separation, before anyone calls the governance independent
1. An approver outside the project makes a key on their own device.
2. A witness on a machine under another administrator makes its own key.
3. Only the public keys enter the trust list, by a reviewed commit.
4. One rehearsal, one planned revocation, one simulated loss of the ledger.
5. Someone else checks the receipts, with the log taken directly from the witness.

## Scientific replication
1. Write down question, measure, sample size and rule for success before the first run.
2. Build the tasks and the exam yourself. Do not reuse ours.
3. Compare with a fixed improver, with blind search, and with twice the compute.
4. Report every lineage, also the failed ones.

Repeating our program on our tasks is a **reproduction**, not an independent replication.

## What to send
Commit, commands, system, raw output, result, conflicts of interest, and who paid. Open an [issue](https://github.com/cainstudio/cain-42-rsi-x/issues). We count a replication only when it is public and its authors confirm it.
