# Attack catalogue

Re-run on 25 December 2026 from a clean copy of `c2414c1`: **115 of 115 tests pass.** They record 239 attack results, some of which are controls or known limits: [raw list](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/research/stage20_36_2/evidence/attacks_after_fix_11b4491.jsonl). Tests and code have the same author.

| Area | Examples | Tests | Source |
|---|---|---|---|
| Approvals | forged, expired, revoked, other commit, other protocol, more compute, changed files | 35 | [test_tokens.py](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/tests/authorization_v2/test_tokens.py) |
| Ways around | direct calls, other programs, shell, threads, workers, imports, forged ledger rows, misuse of the allowed checks | 33 | [test_bypass.py](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/tests/authorization_v2/test_bypass.py) |
| Ledger | reuse, 40 simultaneous uses, damaged pages, old copies, witness missing | 9 | [test_ledger.py](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/tests/authorization_v2/test_ledger.py) |
| Crashes | killed at seven chosen and twelve arbitrary moments | 16 | [test_crash.py](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/tests/authorization_v2/test_crash.py) |
| Evidence | every receipt field changed, 365 variants; missing evidence | 12 | [test_evidence.py](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/tests/authorization_v2/test_evidence.py) |
| Names | does a score depend on a candidate's name | 9 | [test_rename.py](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/tests/authorization_v2/test_rename.py) |
| Inventory | new programs without a check | 1 | [test_paths.py](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/tests/authorization_v2/test_paths.py) |

## Missed at first
Until 25 December, 114 tests passed while three ways around were open. Reading the source found them. They are closed, and one new test tries 18 variants.

| Attack | Before | Now |
|---|---|---|
| Allowed check started interactively, engine called from the prompt | succeeded | refused |
| Allowed check started with a planted module on `PYTHONPATH` | succeeded | refused |
| Replay given a folder with another campaign program | succeeded | refused |

[Report](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/research/stage20_36_2/RSIX_ALLOWED_CHECK_BYPASS_2026-12-25.md)

## Known limits, shown by tests
A process can replace the check in its own memory. The two frozen engine copies have no check. An old ledger can be put back for a rehearsal, which has no witness.

## Never tested
Power loss, network file systems, a hostile administrator, real separation of machines, stolen keys in practice, faults in openssl or git, side channels, and any attack by an outsider.
