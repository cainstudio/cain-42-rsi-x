# Attacks on the Stage 20 governor (commit fbdf1ac)

Internal test on throw-away copies with throw-away keys. Run: `python3 -I -B attack_governor.py COPY_OF_STAGE20 OUT.json` (about 10 s; it changes the copy). 9 attacks blocked, 4 not blocked, 1 observation.

**Blocked:** candidate that lost its gate; later inheritance from an unapproved parent; 12 clients racing with one nonce; racing past the compute ceiling; impossible amounts; forged, altered, substituted and expired receipts; replay and budget reset after the governor was killed; new work after revocation; receipts on a full disk without a log entry.

**Not blocked**
1. The first inheritance of a lineage is approved from any parent. Nothing checks that it is G0, or SELF's halfway improver for the NEXT runs.
2. One paid batch of compute allows any number of inheritances: 30 of 30 approved after 100 runs.
3. Receipts are not forced to disk (`fsync`), so a power cut could lose the newest ones. Found by reading; no power was cut.
4. The engine can still be used without a receipt. The experiment asks for permission itself. Skipped requests can be found by the audit only as far as the experiment's own ledger is honest. **"No authorization, no execution" is therefore audited, not technically enforced, for compute.**

**Observation:** after a full disk the governor refuses to restart, because its log is incomplete. That is safe, but the protocol needs a rule for it.

**Both services together:** the real governor in its own unit and a small client inside `isolated.sh` worked. The client got a receipt; a caller with uid 0 was refused; a file planted in the campaign folder stopped the start. The engine itself was not run this way.

# Second round: commit 3607646
Governor (`governor_results_3607646.json`): 15 blocked, 2 not blocked, 1 observation. The unknown starting parent, unlimited inheritance and missing `fsync` are fixed.
Not blocked: (a) after a disk that is full for a moment, the governor goes on issuing receipts although its log can no longer be read; the audit would then reject the run. (b) The engine still runs without a receipt; the protocol now says that this is audited, not prevented.

Gate and checks (`attack_gov.py`, `gov_results_3607646.json`): 17 as expected including the control, 7 not blocked. Planted modules, forged budget multiples and unbound files are now refused. Still open: **a failed candidate with forged gate scores** (found only by re-execution), replacing key and policy together on this machine, and a rewritten attempt log before its hash is published. The other four do not go through the campaign runner, or concern the pilot that was started before the sandbox existed, or are covered by a later check. Three batches of one run each are enough to unlock an inheritance: batches are counted, not their cost.

# Third round: commit 59365a3
Governor (`governor_results_59365a3.json`): 16 blocked, 1 not blocked, 1 observation. After a failed log write the governor now exits and issues nothing more. Not blocked: the engine still runs without a receipt (audited, not prevented; see `../engine_service_trial/`).

Gate and checks (`gov_results_59365a3.json`): 17 as expected including the control, 7 not blocked, the same seven as in round two. A failed candidate with forged gate scores still passes this gate check. The campaign's answer is to re-execute every training replicate before a verdict: that detects forgery, it does not prevent it, and these scripts do not test it.
The scripts were extended between the rounds. In the second round, one case first counted as blocked for the wrong reason (its fake ledger began with an unknown genome); it was corrected and passes the gate again.
