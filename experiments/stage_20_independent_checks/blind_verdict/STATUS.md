# Status of verdict3.py

**CODE-BLIND, NOT OUTCOME-BLIND.** Same AI model family, same user, same machine: internal evidence, not external replication.

Read before writing it: the six files in `text/` (hashes in TEXT_HASHES, copied 2026-12-22 15:04Z), an earlier version of PREREGISTRATION.md, REPLICATE names only in directory listings, TASKS.md, docs/INHERITED_DISCLOSURES.md, docs/EXPOSURE.md, README.md, session memory notes, and the reviewer's PEER_REVIEW.md and INDEPENDENCE.md. PEER_REVIEW.md describes some behaviour of the campaign code (accounting attacks, `revert`, transplant seeds) and says verdict2.py agrees with it.
Outcomes seen: pilot 5 and pilot 7 SELF development gains as quoted in EXPOSURE.md and PEER_REVIEW.md (about 0.11 rising to 0.17-0.19, flattening after cycle 5), and the adoption counts in work/m20.out (short throw-away run). No held-out result exists.
Not read: any verdict, statistics, engine or controller source, statistics_audit/, independent/, verdict2.py.
Self-test history: first run 12/13. The failing case was a wrong plant in the test (last quarter +0.012 instead of +0.002); the test was corrected, verdict3.py was not changed.
Loader fixed after the first run on shared_rows crashed (rows are one JSON list per line; the format is in no protocol text). Statistics and verdict rules unchanged; old version in out/. No expected answers had been seen.
