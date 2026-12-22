# Stage 18 review package for an organisationally independent reviewer

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

**NO INDEPENDENT REVIEWER RECRUITED.**
**NO INDEPENDENT EXTERNAL REPLICATION COMPLETED.**

Nobody has been contacted. Contacting anyone, creating accounts, sending invitations or spending money needs the project owner's explicit written authorization (none has been given). `CANDIDATE_REGISTER.json` and `REVIEWER_RESPONSES.json` are empty.

## What a reviewer is asked to judge

1. **Integrity (about 30 s).**
   - Run the audit kit from a fresh clone.
   - Read every FLAGGED item.
2. **Recalculations (L2).** Check that the 12 L2 claims are re-derived correctly from the raw data. See `claims/EVIDENCE_MATRIX.md` and kit check C21.
3. **The F1 disposition.** Does the preregistered RSI-SO-1 rule support any verdict other than NOT SUPPORTED? See `remediation/F1_RSI_SO1_ADDENDUM.md`.
4. **The replay.** Re-run `hda_reproduction/replay_rsi_so1.py` and confirm 160/160. That would make the replay reproduced by an independent party (L3 for the *rows*, not for the scientific claim).
5. **The kit itself.**
   - Is anything in it dependent on CAIN code?
   - Can it be fooled? Start from `hostile/HOSTILE_SUITE.md`.
6. **Whether any RSI claim should advance at all.**

## Required reviewer qualifications

- Published work in experimental machine learning, program synthesis or statistics, or equivalent demonstrable expertise.
- Able to run Python and git.

## Conflicts of interest (must be declared; any of these disqualifies for an "independent" label)

- employment, payment, equity or advisory role with FIRME AI / CAIN Studio, now or in the past 3 years;
- co-authorship with the project's authors;
- being paid for the review by the project. A paid review may still be useful, but it is labelled "paid review", not "independent".

## Verdict template (the reviewer fills it in and publishes it themselves)

| Item | Verdict (CONFIRMED / NOT CONFIRMED / CANNOT ASSESS) | Evidence the reviewer ran or read |
|---|---|---|
| Kit integrity result reproduced | | |
| L2 recalculations correct | | |
| F1 disposition | | |
| Replay 160/160 reproduced | | |
| Kit independence and robustness | | |
| Overall: should any claim advance? | | |

## Written-authorization requirements before any outreach

The project owner must state in writing:
- who may be contacted, by whom and through which channel;
- what may be offered (no payment unless declared);
- that the reviewer may publish negative findings without approval.

Only then may a register entry move beyond UNCONTACTED.
