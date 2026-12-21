# Stage 10.12 failure evidence (preserved, not reinterpreted)

Captured 2026-12-21 ~11:0xZ from the LA node before any Stage 10.13 change.
Unredacted originals are kept on the node; this published copy redacts environment
variable *values* (except RSIX_/CAIN42_/PYTHON*) and trims the host process list to
the Stage 10.12 processes. Nothing else was altered.

- `results/stage10_12.json` — the completed 10.12 run: `all_ok: false`; all 3 restarts
  rejected with `already_consumed_for_target` at `preregistration_write`.
- `results/stage10_12b.json`, `results/stage10_12c.json` — 0 bytes: 10.12b/c never finished.
- `process_snapshot/pid_1624950`, `pid_1640024` — the 10.12b/c parents, blocked in
  `wait_for_partner` (FIFO open) for ~10 h; children `pid_1624953`, `pid_1640027` are
  zombies with exit status 1.
- `process_snapshot/pid_*/recovered_child_stderr.txt` — the dead children's stderr,
  recovered from the parents' still-open pipe buffers: `SyntaxError` in run_rsix.py line 369.
- `repo_state/` — branch `campaign-governed-rsi-stage10-12-2026-12-21` at 106f5ea (never
  pushed) plus the uncommitted run_rsix.py edit (mtime 00:54:20Z, 8 s before 10.12b started)
  that contains the SyntaxError.
- `scripts/` — the original harness and both versions of the auto-publisher.
- `exec_dirs/` — the per-run directories (ledgers, auth stubs, partial outputs); FIFOs omitted.
- No Stage 10.12 success publication exists (remote has no stage10-12 branch; README row
  on main still reads "PARTIAL (in progress)").
