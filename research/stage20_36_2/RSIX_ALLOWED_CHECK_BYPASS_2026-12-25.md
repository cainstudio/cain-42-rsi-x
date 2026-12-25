# Three ways around the check, found and closed

25 December 2026 · found in `f5ddf51` · closed in `11b44917ea7484025674fdd4457a5188de41e3d4`

**Our earlier reports said that every tested path of the current engine was refused. That was true for the tested paths, but three others were open.** All 114 attack tests had passed. We found the holes by reading the source.

## What was wrong
Two programs may calculate without an approval, because they repeat known results: the replay of the published campaigns and the rename test. The engine recognised them by the hash of the started file. It did not look at how they were started.

| Way | Needed | Before | Now |
|---|---|---|---|
| Start an allowed check interactively, then call the engine | a normal account | **calculated** | refused |
| Plant a module through `PYTHONPATH`, then start an allowed check | a normal account | **calculated** | refused |
| Give the replay a folder with another campaign program | a normal account | **calculated** | refused |

Each start could have done up to about 66,000 task runs. Such a run had no receipt that the verifier accepts. Approved campaigns were not affected. We know of no use of these ways outside our tests, but nothing would have recorded one.

## The fix
- An allowed check must be this repository's own file, started with exactly `python -I -S -B <full path>`, as the kernel recorded it. Relative names and links are not accepted.
- The replay runs only in the copy it belongs to.
- More files the checks depend on are fixed by hash.

## Tests
One new test tries 18 variants. It fails on the old code and passes on the new. Whole suite: **115 of 115**, 239 recorded results: [raw list](evidence/attacks_after_fix_11b4491.jsonl).

| Variant | Result |
|---|---|
| interactive, then the engine is called | refused |
| interactive and isolated | refused |
| interactive by a variable | refused |
| interactive by a variable, isolated | no effect |
| planted module by PYTHONPATH, reexecute.py | refused |
| planted module by PYTHONPATH, isolated, reexecute.py | planted code not loaded |
| planted module by PYTHONPATH, name_invariance.py | refused |
| planted module by PYTHONPATH, isolated, name_invariance.py | planted code not loaded |
| planted module beside the check | refused |
| planted module beside the check, isolated | planted code not loaded |
| the replay is given a folder with another campaign | planted code not loaded |
| the same folder with its own copy of the replay | refused |
| same relative name in another folder, then a change of folder | refused |
| link that points to the check after the start | refused |
| start file in a virtual environment | planted code not loaded |
| file in the repository that hides a standard module | planted code not loaded |
| changed helper program, rename test | refused |
| changed helper program, replay | refused |

## Still open
- Somebody who changes the engine's files, or brings their own Python, system library or engine, can calculate. A check inside a process cannot prevent that.
- The two frozen engine copies have no check.
- Nobody outside has reviewed this. Finding three holes in one day suggests that there may be more.

Stage 20.36.2 stays **PARTIAL**.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.
