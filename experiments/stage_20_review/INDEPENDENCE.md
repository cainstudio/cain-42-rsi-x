# Independence statement of the second-check session (written by that session, 2026-12-22)

**Status: NOT BLIND.** This session is the same AI model family as the campaign session and works for the same user on the same machine. Agreement between the two is internal evidence. It is not external replication, and both could share the same misreading of the protocol.

**Read before writing `verdict2.py`** (between about 14:46 and 14:50 UTC): PREREGISTRATION.md, STATISTICS.md, SPEC.md, REPLICATE_RULE.md, NOVELTY_SPEC.md, prereg.json, and the code of registry.py, analysis19.py, stats19.py, closure19.py, matrix20.py, checks19.py, recalc19.py, run19.py, meta19.py, eval19.py, control19.py, power.py, pilot.py, reproduce19.py and second_validation/score_rows.py. Session notes from Stages 19 and 20 were also read. The campaign session asked for a blind version; its message arrived after this reading.

**Seen of outcomes:** see "Exposure to pilot outcomes" below. No held-out result exists.

**Code**
| File | Imports from the campaign | Purpose |
|---|---|---|
| verdict2.py | none; reads prereg.json and rows only. numpy, scipy | contrasts, Holm, verdicts |
| calib.py | none. numpy, scipy | type I error, coverage, winner's curse, selection |
| snapshot_probe.py | none; a hand copy of the snapshot bookkeeping | shows the lost-last-adoption defect |
| probe.py | closure19 | tests that code |
| agree.py | analysis19, closure19 | compares them with verdict2.py |
| fairness.py | the engine and eval19 | budget use per arm |

**Influence on the design:** this session proposed pre-freeze changes to the verdict rules, so it is a co-designer of them, not an outside reviewer.

**Not covered:** the search engine has no second implementation. The blind scorer used for rescoring (`scorer.c`) was written by an earlier Claude session, not by this one.

## Exposure to pilot outcomes (addition to the list above)
* About 14:47: adoption entries of the first SELF cycles, pilot 7, all four replicates; also adoption counts for all arms of the short T = 2,700 run.
* About 14:54: **pilot 7 SELF development gains per cycle**, all four replicates, 6 to 8 cycles: from about 0.112 to 0.169, 0.169, 0.186 and 0.185, with most of the rise in the first four or five cycles. No FROZEN, transplant or held-out-style score was seen.
* Proposals made before those gains were seen: the nine review points and A to G (including TM-T0, compounding as a condition, P2). They came after the adoption entries.
* Proposals made after: everything in PEER_REVIEW.md. The flattening after cycle 5 suggests that later quarters may fail. That expectation existed when the review was written. The review proposes no change to the quarter rule, the bar or alpha.
