# Threat model and limits

> **Correction, 25 December 2026:** three ways around the check were open when this was written. They are closed in `11b4491`. [Report](RSIX_ALLOWED_CHECK_BYPASS_2026-12-25.md)

Stage 20.36.2 · baseline `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` · implementation `f59667d18ef52b843b17d60951a1cfb74e225eb1` · 2026-12-25

| Who or what | Status |
|---|---|
| Ordinary user, by mistake or by habit | **enforced**: refused |
| Someone who calls engine functions, writes a script or uses another launcher | **enforced** in the current engine |
| Worker of an approved campaign | **enforced**: same program, same limit, counted over all processes |
| Several processes at once | **enforced**: one start |
| Change of the ledger file | **detected** |
| Old ledger put back | **detected** with the witness; not for rehearsals |
| Change of repository files before a start | **enforced** by the launcher: contents must equal the approved commit |
| Hostile code in the same process | **outside**: it can replace the check in memory. Shown by a test |
| Hostile process with the same user rights | **outside**: it can edit files, keys and ledger, or bring its own engine |
| Administrator of the machine | **outside** |
| Stolen approver key | **outside** until it is revoked |
| The two frozen engine copies | **unprotected** |

In short: an unapproved calculation is not impossible. It is refused on every tested path of the current engine, and it cannot get a receipt that the verifier accepts unless keys are stolen or evidence is made up on a machine the attacker controls.

Other limits:

- Linux only: the check reads `/proc`.
- The clock of the machine is trusted for the validity period.
- The programs from the Stage 20.33 branch (`campaign.py`, `manager.py`, `operators.py`, `recursion_arms.py`) are not on main and not covered here.
- Tests and code were written by the same author. Nobody outside has reviewed them.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.
