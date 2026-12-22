# Stage 20: review evidence (2026-12-22, before the freeze)

**Status: AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. FULL RSI-X LOOP: NOT ESTABLISHED. EXTERNAL REPLICATION: NONE.** Stage 20 is not frozen and has no confirmatory result. This folder contains reviews and attacks, not results.

Reviewer: an AI session of the same model family and owner as the experimenters, not blind (`INDEPENDENCE.md`). The campaign itself is on branch `campaign-governed-rsi-stage20-2026-12-22`.

| Question | Files | Outcome |
|---|---|---|
| Do separately written verdict programs agree? | `verdict2.py`, `compare_v2_*`, `blind_comparison/` | Yes on every overall label of 5 + 3 synthetic campaigns. The program in `blind_comparison/` was written from the protocol text without seeing the verdict code; its differences exposed two unclear rules, since settled |
| 40 random synthetic campaigns | `agree40.txt`, `agree22_*` | 5 disagreements, all in campaign 22 (loud A/A control) and all from an older rule. That campaign was repeated with the verdict code of 541c5a5: 0. The other 39 were not repeated with it |
| Can the compute accounting be cheated? | `attack.py`, `attack.txt`, `mult.py` | Yes at first; see `PEER_REVIEW.md`. The budget-multiple attack works in 7adad7c and fails in fbdf1ac |
| Can the public randomness be forged? | `attack2.py`, `attack4.py`, `bls.py` | Yes at first (3 of 3); refused since b7994b7 |
| Can a run start without a valid grant? | `gov_attack.*`, `shadow*.py` | Ordinary forgeries are refused. **A planted signature module opened the gate in 7adad7c**; refused in fbdf1ac |
| Can the Stage 20 receipt audit be fooled? | `audit_attack.py`, `audit_attack_fbdf1ac.json`; `audit_attack_v2.py`, `audit_attack_v2_3607646.json` | **Yes in fbdf1ac: 5 of 14 manipulations.** After the repair in 3607646 nobody without the governor's key gets a change through. Still possible, 2 of 36 cases: whoever holds that key can delete or reword refusals. Only an early published log hash would show it. 59365a3 gives the same result (`audit_attack_v2_59365a3.json`, `shadow5.py`, `mult5.py`) |
| Does the governor change results? | `gov_identity.py` | With fbdf1ac the first 36 records of one replicate were byte-identical with and without it; I stopped that run because the governor was being replaced. The repeat on 3607646 is running: first 11 records identical (`identity_snapshot/`) |
| How many replicates? | `replicate_count/rcount.py` | A separate program for the fixed rule, written and hashed before any pilot score existed. On synthetic data it matches the campaign's program to rounding error |
| Are the arms treated fairly? | `fairness.py`, `fairness_m20.txt` | One baseline used half its budget; a corrected one was added |
| Are the statistics honest? | `calib.*`, `power2.py` | Mostly. **Unsolved: rare large losses give false passes in 51% of simulations at 10 replicates, 29% at 24** |

`pilot7_snapshot/` holds the unfinished pilot ledgers: development data, no result.
The owner decided on 2026-12-22 to proceed with the signing key on the experiment machine. Authorization is therefore not independent. An outside audit is intended, not arranged.

**Correction.** `shadow.py` is a faulty test: its grant had an empty hash list, so it was refused before the signature was checked, and I first reported the attack as fixed. `shadow2.py` is the correct test, `shadow3.py` the same against fbdf1ac.
`PEER_REVIEW.md` describes the state at the time of the review; several of its findings have been fixed since.
The synthetic campaigns (91 MB) are not included. `blind_comparison/private/gen.py` creates them; hashes are in `shared_rows.SHA256SUMS`. Scripts contain paths of the original machine.
