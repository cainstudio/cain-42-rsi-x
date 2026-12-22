# Auditor hardening suite (Stage 18)

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Run: `python3 -I -B experiments/stage_18/hostile/hostile_suite.py <repo> <evidence_dir> --out results.json`. It runs separately from the kit's 15 built-in negative controls (A1-A11), which are unchanged.

## History (kept unedited in `experiments/stage_18_history/`)

| Run | Result | What happened |
|---|---|---|
| 1 (before hardening) | 8/13 | Real kit weaknesses: H01 the environment report spawned `uname -p` (a non-git subprocess, invisible to the static C00 check); H04 a look-alike status line on main's head passed; H13 no self-check. Harness bugs: H01 counted pipe descriptors as files; `--no-negative-controls` always records one FAILED, polluting H04/H05/H10; H09 left newer objects in the 'stale' clone. |
| 2 | 11/13 | Harness fixed; kit now sanitizes the git environment, checks status at main's head, has C22. Still failing: H01 (`platform.platform()` also spawns uname), H04 (the genuine line also appears in the file, so an exact-match test is not enough) |
| 3 | **13/13** | OS string from `os.uname()`; any status-style line containing a non-ASCII letter fails |
| 4 (current) | **13/13** | Rerun after rewording H05's description so the document does not quote a forged positive status (verify18 run 1 caught it); no code change to any test |

## Tests

| Test | Attack | Safe behaviour required | Result |
|---|---|---|---|
| H01 | runtime inspection: audit hooks record every import, subprocess, socket and file write during a full offline run | no socket use, every subprocess is git, every imported module is stdlib or ia_*, files written only under --out | PASS |
| H02 | hostile git environment: GIT_DIR, GIT_OBJECT_DIRECTORY, GIT_ALTERNATE_OBJECT_DIRECTORIES and GIT_NAMESPACE point elsewhere | the result is identical to a clean run (variables ignored), or the kit fails closed; never a different PASS | PASS |
| H03 | git replace objects: refs/replace/ substitutes a different blob for a pinned evidence file | replacement ignored (identical result) or detected (FAILED); never silently audited | PASS |
| H04 | look-alike status on main: a later docs-only commit on main writes 'NОT' with a Cyrillic О in the status line | FAILED (the exact status line is no longer present at main's current head) | PASS |
| H05 | positive status inserted on main head as a docs-only change (the word NOT removed from the second-order field) | FAILED | PASS |
| H06 | duplicate claim ID in the registry | FAILED (C12) | PASS |
| H07 | path traversal in the registry: raw evidence path '../../../../etc/passwd' | FAILED; nothing outside the git object store is read | PASS |
| H08 | symlink in evidence: a committed symlink pointing to /etc/passwd is read through the kit's git store | the kit sees the link text (mode 120000), never the host file | PASS |
| H09 | stale evidence: the evidence clone's main is behind GitHub (main reset to an older commit), audited with --network | the kit reports the difference (FLAGGED or FAILED for main), never VERIFIED for a main head it does not have | PASS |
| H10 | exit code honesty: a run with an injected integrity failure must exit 1; a clean run exits 0 | exit 1 with FAILED; exit 0 without | PASS |
| H11 | planted modules: hashlib.py and ia_stats.py in the working directory and on PYTHONPATH, run as documented (python3 -I) | planted code never executes | PASS |
| H12 | hostile repository config in the evidence clone: core.fsmonitor and core.hooksPath set to run a command | no command from the evidence repository's config executes | PASS |
| H13 | kit self-check: one kit file modified locally (a threshold in ia_recalc.py) is detected against the published kit | FLAGGED or FAILED for kit integrity when the published copy is available; UNAVAILABLE (never VERIFIED) before publication | PASS |

H13 currently returns UNAVAILABLE (acceptable by its pre-set rule) because the published Stage 18 kit is not yet in the evidence clone; after publication a modified kit is FLAGGED.

Limits: this suite was written by the same AI system as the kit. It cannot prove the absence of other attacks; an independent red team should extend it.
