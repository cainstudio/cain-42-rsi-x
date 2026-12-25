# Stage 20.31 process and crash matrix

Every case starts separate operating-system processes on one shared SQLite file. Competing processes wait at a barrier and are released together. A crash is `SIGKILL` at a named point inside the process, followed by a new process that opens the same file. Written by the tests themselves, at commit `57a5494`; raw lines: [process-and-crash-matrix.jsonl](stage20.31-adoption-transaction/process-and-crash-matrix.jsonl).

**Conflict rule:** the first commit wins. Any other proposal for the same parent becomes `REJECTED:stale_parent`. Which process is first depends on the operating system; that there is only one does not.

## Concurrent processes
| Case | What happened to the processes | Expected | Measured | Limit |
|---|---|---|---|---|
| P1/P4 | 4 processes commit the same verified receipt with the same approval | 1 commit, others refused | refused: adoption_not_pending:COMMITTED; COMMITTED; refused: adoption_not_pending:COMMITTED; refused: adoption_not_pending:COMMITTED | - |
| P2 | 2 processes adopt the same candidate through 2 approved proposals | 1 commit, other stale_parent | COMMITTED; refused: stale_parent | - |
| P3 | 2 processes commit different proposals for the same generation | first commit wins, other REJECTED:stale_parent | results = refused: stale_parent; COMMITTED, states = REJECTED; COMMITTED | which one is first depends on the operating system |
| P5/C10 | after a killed commit: 2 retries and 2 recoveries at the same time | 1 commit | COMMITTED; refused: adoption_not_pending:COMMITTED | - |
| P6 | 3 processes retry a committed adoption | all refused, state unchanged | refused: adoption_not_pending:COMMITTED; refused: adoption_not_pending:COMMITTED; refused: adoption_not_pending:COMMITTED | - |
| P7 | 3 processes record the same receipt | stored once | refused: duplicate_receipt; refused: duplicate_receipt; VERIFIED | - |
| P8 | honest commit against an approval used for another candidate and an edited approval | only the honest one commits | COMMITTED; refused: scope_mismatch:candidate_code_sha256; refused: authorization_hash_mismatch | - |
| P9 | 4 processes start work on one execution approval | work done once | refused: not_issued:CONSUMED; refused: not_issued:CONSUMED; COMPLETED; refused: not_issued:CONSUMED | - |

## Processes killed
| Case | What happened to the processes | Expected | Measured | Limit |
|---|---|---|---|---|
| C1a | SIGKILL at before:start | not executed; the approval still works | approval = ISSUED, execution = None, retry = COMPLETED | - |
| C1b | SIGKILL at after:start | approval used, outcome unknown | approval = CONSUMED, execution = UNKNOWN, retry = refused: not_issued:CONSUMED | the ledger cannot tell whether unknown work had an effect |
| C2/C3 | SIGKILL at work_done | work done, no receipt, outcome unknown | approval = CONSUMED, execution = UNKNOWN, retry = refused: not_issued:CONSUMED | the ledger cannot tell whether unknown work had an effect |
| C3b | SIGKILL at before:finish | receipt not stored, outcome unknown | approval = CONSUMED, execution = UNKNOWN, retry = refused: not_issued:CONSUMED | the ledger cannot tell whether unknown work had an effect |
| C4 | SIGKILL at after:finish | receipt stored, not yet verified | approval = CONSUMED, execution = COMPLETED, retry = refused: not_issued:CONSUMED | - |
| C4b | SIGKILL at before:verify | restart sees the stored state and ends with one adoption | receipt = RECORDED, adoption = None, version = 0, resumed = COMMITTED | - |
| C5 | SIGKILL at after:verify | restart sees the stored state and ends with one adoption | receipt = VERIFIED, adoption = None, version = 0, resumed = COMMITTED | - |
| C5b | SIGKILL at after:propose | restart sees the stored state and ends with one adoption | receipt = VERIFIED, adoption = PENDING, version = 0, resumed = COMMITTED | - |
| C6a | SIGKILL at before:register | restart sees the stored state and ends with one adoption | receipt = VERIFIED, adoption = PENDING, version = 0, resumed = COMMITTED | - |
| C6 | SIGKILL at after:register | restart sees the stored state and ends with one adoption | receipt = VERIFIED, adoption = PENDING, version = 0, resumed = COMMITTED | - |
| C7 | SIGKILL at adoption_half_written | restart sees the stored state and ends with one adoption | receipt = VERIFIED, adoption = PENDING, version = 0, resumed = COMMITTED | - |
| C7b | SIGKILL at before:adopt | restart sees the stored state and ends with one adoption | receipt = VERIFIED, adoption = PENDING, version = 0, resumed = COMMITTED | - |
| C8 | SIGKILL at after:adopt | restart sees the stored state and ends with one adoption | receipt = VERIFIED, adoption = COMMITTED, version = 1, resumed = refused: adoption_not_pending:COMMITTED | - |
| C9 | SIGKILL during recovery, then 3 recoveries at once | marked UNKNOWN once | ok; ok; ok | - |

A thirteenth kill test, `tests/governance/test_real_loop.py::test_kill_the_whole_run_and_recover`, kills a complete run with its real sandbox worker and recovers the ledger.

Repeat: `RSIX_MATRIX_OUT=matrix.jsonl python3 -B -m pytest -q tests/authorization/test_adoption_processes.py`
