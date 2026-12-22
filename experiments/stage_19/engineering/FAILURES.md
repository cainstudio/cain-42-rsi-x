# Engineering findings and failures (kept, not hidden)

| # | What happened | Effect | Resolution |
|---|---|---|---|
| E1 | v1 fidelity check passed (16/16 cells vs `core11`) but cost 120 us/run; `ts` (Beta sampler) took 164 us/run | too slow | sampler replaced (a **declared semantic change**, not an optimisation) |
| E2 | **v3 sampler was wrong**: it used the DSL `sd` slot (0.5 for an untried arm) instead of the Beta posterior sd (0.289), and was unclipped | Thompson baseline 0.03-0.08 too low, z = -4.0 to -9.8 against `core11` | fixed in v4; 20/20 cells then within abs(z) < 1.3 |
| E3 | **v1-v5 compared `Prog` structs with `memcmp`**, which includes 4 implicit padding bytes per `Expr` (indeterminate in C) | potential non-determinism in elite/bank bookkeeping; no wrong output was ever observed | v6: field-wise `prog_eq` (len, op[0..len), val[0..len)); padding made an explicit field |
| E4 | **v0-v6 did not validate input**: e.g. `nbest+nmed > n` indexes out of bounds | undefined behaviour on invalid input only | v7: fail-closed validation of every genome, family, program and job |
| E5 | The author said "six recovered versions". The recovered `v2` is byte-identical to `v1` (a replayed no-op edit) | miscount | five distinct historical sources: v0, v1, v3, v4, v5; v6 archived when v7 was made |
| E6 | Qualification run 1 was aborted: the author edited `rsi19.c` while the suite was compiling from it | run invalid | discarded as evidence; the runner now fails if any source changes during a run |
| E7 | A proposed command would have moved an archived source to `/dev/null`; it was blocked by the harness safety check and never ran | none | archives are add-only |
| E8 | Qualification run 2 hit its 595 s limit: the author ran statistical simulations at the same time, and results were only saved at the end | no result | each test now saves its own record; rerun with nothing else running; the archived v0/v1/v3 harness (record-only) uses 4 genomes instead of 24 |
| S1 | Original analysis (`statistics_audit/analysis19_v0_original.py`) reported a percentile-bootstrap tail count as a p-value | not a null-hypothesis p-value; up to 8.0% false positives at nominal 5%, 91.5% coverage when replicates vary | replaced by `crossed_t`; the original numbers are still computed and printed next to the new ones |
| S2 | Original analysis silently dropped a replicate with a missing cell, while arm means still used it | possible selection bias | missing cells now raise; the contrast becomes NOT EVALUABLE and stays in its Holm family with p = 1 |
| S3 | `cell()` in both implementations could fall back from a missing replicate value to a shared value | possible silent pooling (never triggered) | shared arms are an explicit preregistered list; no fallback either way |
| S4 | SciPy reference check, first run: FAIL. `stats19` tail error 2.1e-8 (limit 1e-8); `recalc19` tail error 8.3e-5 at df = 1 (limit 1e-6) | none on any result (no result existed) | both formulas fixed; tolerances not changed |

Equal output hashes show that two builds behave the same on the tested inputs. They do not prove the shared behaviour is correct; that rests on the independent scorer, the `core11` fidelity check and review.
