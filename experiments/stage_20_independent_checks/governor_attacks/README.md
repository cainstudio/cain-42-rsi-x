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
