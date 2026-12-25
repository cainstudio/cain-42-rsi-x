# RSI-X improvement ledger, after Stage 20.31

The loop was not rebuilt. This is what changed in it, what is still weak, and what comes next.

## Completed

| Improvement | Before | Now | Evidence |
|---|---|---|---|
| A normal run finishes | Stopped with `adoption_denied` at `63d315d`, `ca33329`, `ef13f17` and `037232c` | Both engines complete six generations | [two recorded ledgers](stage20.31-adoption-transaction/) |
| Adoption is one transaction | Approval, record and configuration written separately | One transaction, tested with processes killed inside it | [matrix](STAGE20_31_PROCESS_AND_CRASH_MATRIX.md) |
| Production cannot approve itself | At `ca33329` it could | Ed25519 signature by a pinned key, checked at registration and again at use | `test_production_adoption_needs_the_pinned_key` |
| The answers stay hidden | The worker process received the true task values | It receives sizes and a seed; the parent serves each pull | `test_worker_never_receives_the_answers` |
| Runs repeat exactly | Policy mutation depended on Python's hash seed since Stage 20.14 | Two full runs of each engine gave the same summary apart from its timestamp | `test_reproducible_search.py` |
| Results cannot be left out | A receipt with 3 of 12 results was accepted | Every task and seed must be present | `test_results_cannot_be_left_out` |
| Fewer false adoptions | In a null test, the old rule accepted 46% of candidates that were not better | The paired gate accepted 5%. It is used only with `--engine race` | [gate](../../../improver/improvement_engine/gate.py), exploratory test |
| Wasted search found | 200 random parameter candidates behaved identically | The race engine skips them | `param_space_inert` in [engine.py](../../../improver/improvement_engine/engine.py) |

Two adversarial review rounds by a second session of the same project found twelve defects. All are fixed and have tests. This is not an independent audit.

## Remaining weaknesses

| Weakness | State | Next action |
|---|---|---|
| **The tasks are nearly exhausted.** A hand-written planner reaches 0.641; the engines reach 0.609 and 0.618 | OPEN, highest value | A task family with more room, its ceiling measured before any run |
| **The gate misses small gains.** With 60 tasks it notices gains of about 0.12; about 0.03 is left | OPEN, highest value | Same reward for candidate and parent on the same pull; gate size chosen from the smallest gain worth keeping |
| The default engine still uses the weak rule (higher mean) | OPEN | Decide the default after the new gate is measured. The race engine did not end better |
| Policy search decides on 3 episodes | OPEN | Same power analysis for policies |
| Second-order improvement | NOT SUPPORTED by any result | Test it only on tasks with room, preregistered |
| Transfer to other kinds of tasks | NOT SHOWN beyond the synthetic families | After the new task family |
| A stopped run is recovered but not resumed | OPEN | Continue from the committed generation |
| Mechanism, policy and memory are three transactions | OPEN | Decide whether a generation should be one |

## Unresolved risks

| Risk | State |
|---|---|
| Whoever can write the ledger file can replace it, or put back an older copy | Needs a history head kept elsewhere. Putting back an older copy was not tested |
| Code in the same Python process can call the launcher directly | Accepted limit; the ledger refuses the result |
| Receipts of parameter and policy evaluations are the program's own statements | Only invented programs have attested worker runs |
| `holdout` is declared by the caller | The approver sees it; nothing proves the tasks were never seen |
| Seccomp is a deny-list; host and kernel are not attested | OPEN |
| No CAIN decision service, MCPGate, ClawX or external trust anchor | NOT INTEGRATED |

## Next highest-value action

**Stage 20.32: make improvement measurable again.** Shared noise in the holdout gate, a gate size derived from the gain worth keeping, and tasks with measured room. Without them, neither a better engine nor second-order improvement could be detected. More security work alone would not change that.

AGI: NOT ESTABLISHED · Scientific RSI: NOT ESTABLISHED · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0 · Independent security audit of this increment: NOT PERFORMED
