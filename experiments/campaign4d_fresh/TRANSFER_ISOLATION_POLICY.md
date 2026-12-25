# Transfer Isolation Policy (C4D-FRESH)

- Transfer families: SCHED, ROUTE (existing transfer task families).
- Status: PROTECTED / NOT EXECUTED.
- Development tuning must not inspect transfer outcomes.
- Transfer evaluation is one-time, auditable, after dev freeze and dev-gate decision inputs are fixed.
- Any exposure during tuning => transfer gate invalidated; must create a new untouched transfer gate before any transfer claim.
- Transfer results labeled EXPLORATORY if isolation cannot be guaranteed.
