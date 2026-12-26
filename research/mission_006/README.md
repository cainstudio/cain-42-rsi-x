# Mission 006: what was repaired and what the data say

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · SECOND-ORDER RSI: NOT ESTABLISHED · INDEPENDENT SCIENTIFIC REPLICATIONS: 0**

26 December 2026. Builds on Stage 20.36.2 (PR 13). Local results of the project, not checked by anyone outside.

## Repaired

- **Forged witness logs no longer pass.** The receipt verifier now checks number, chain, signature and order of the whole log. Before, 5 of 5 altered logs passed; now none does, and 4 of 4 honest logs still pass.
- **A log cut at its end** is noticed only with `--witness-head`. Without it, a PASS now says so.
- **On the PR 12 line, a person could approve their own script** with a key they had just made. That is closed on a [separate branch](https://github.com/cainstudio/cain-42-rsi-x/tree/mission-006/pin-script-approver).

## What stored data show about the engine

New analysis of 16 lineages, exploratory:

| Question | Answer |
|---|---|
| Do learned improvers beat the original, equal compute per task? | Yes, +0.0182 [+0.0157, +0.0207] |
| Do they beat blind search at finding improvers? | **Not shown,** +0.0012 [-0.0019, +0.0042] |
| Does recursion beat a fixed improver? | **Not shown,** three runs together +0.0012 [-0.0022, +0.0045] |
| Does learning replace compute? | **No.** The original with twice the compute is still 0.0029 better |
| Why does it stall? | Candidates get worse: mean exam gain 0.0081 in generation 1, 0.0018 in generation 6. The exam is not the main cause |

**Next idea:** let the improver build its own search moves. The program exists and has not been run. It needs the owner's signature.

## Check it

```bash
python3 -B -m pytest -q tests/authorization_v2          # 120 passed, about 7 minutes
python3 -B scripts/check_execution_paths.py             # 142 program files, all listed
bash quick_verify.sh --commit "$(git rev-parse HEAD)"   # 4 of 4
```

## Still open

- Two frozen engine copies, code inside the process and the user of the machine get past the start gate.
- Nobody is listed as approver or witness, so no campaign can start here.
- The engine of PR 12 and the gate of PR 13 are not one program. Nine files conflict.

## In this folder

[Experimental protocols](EXPERIMENTAL_PROTOCOLS.md) · [Generational inheritance](GENERATIONAL_INHERITANCE.md) · [Lineage format, a proposal](lineage.schema.json)

## The full evidence

Architecture, red-team output, statistics, negative results, acceptance gate, 42 stages and claim registry are in the [public evidence package](https://github.com/cainstudio/CAIN-42-INVESTOR-AND-TECHNOLOGY-OVERVIEW/tree/mission-006/grsi-evidence-package/evidence/mission-006-grsi-evolution).
