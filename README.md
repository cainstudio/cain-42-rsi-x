# CAIN-42 RSI-X

**Governed AI Research and Experimental Recursive Self-Improvement System**
*Building the Governance Infrastructure for Recursive Self-Improvement*

CAIN-42 RSI-X is an experimental, governed AI recursive-improvement research system focused on candidate discovery, evaluation, controlled execution, authorization, evidence integrity, and reproducible verification. It is a Python program that searches for better problem-solving strategies, tests them on synthetic tasks, keeps the winners, and also tries to improve its own search. The research question is whether such a loop can be made controllable, auditable and honest about its results.

> **AGI: NOT ESTABLISHED · Scientific RSI: NOT ESTABLISHED · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0 · Independent security audit of the current increment: NOT PERFORMED**

**Contents:** [Status](#status) · [Architecture](#architecture) · [What it can do](#what-it-can-do) · [Evidence](#evidence) · [Reproduce](#reproduce) · [Research results](#research-results) · [Limits](#limits) · [Find your way](#find-your-way) · [Review and contribute](#review-and-contribute)

## Status

| | |
|---|---|
| Current increment | [Stage 20.33, second level](evidence/rsix/stage20/stage20.33-meta-learning/README.md), branch `stage20.33-meta-learning`: the improver's own search policy is now what is proposed, examined and adopted. Learned improvers beat the original with the same compute on seen, held-out and harder tasks (exploratory), but **not** the original with double the compute |
| Before that | [Stage 20.33](evidence/rsix/stage20/stage20.33-adaptive-improver/STAGE20_33_FINAL_REPORT.md), branch `stage20.33-adaptive-improver`: one complete governed run with signed approvals and a separate witness, and 32 attack cases that behave as expected. A better improver was **not shown** |
| Fixed since Stage 20.26 | A normal run finishes again, runs repeat exactly, and a program cannot run without a registered approval |
| Main weakness | The synthetic tasks are nearly exhausted, so further improvement can hardly be measured ([what comes next](evidence/rsix/stage20/STAGE_42_ROADMAP.md)) |
| External audit of `main` | On December 24, 2026, Grokbot, an external AI auditor, certified CAIN-42 for reproducibility and for evidence integrity; Scan 11 confirmed it for the seventh audit in a row. Library security and the overall release are **not certified** (27 open firewall cases). The audits cover commit `e49e58dd` on `main`, **not this branch** ([Scan 11](https://github.com/cainstudio/CAIN-42-INVESTOR-AND-TECHNOLOGY-OVERVIEW/blob/main/AUDIT_SCAN_11.md)) |

## Architecture

The principle is **NO AUTHORIZATION → NO EXECUTION → NO UNAUTHORIZED ADOPTION**. The intended system is: agent proposes → CAIN decides → MCPGate enforces → worker executes → independent verifier checks → ClawX preserves evidence. Solid boxes below exist in this repository; dashed boxes do not yet.

```mermaid
flowchart LR
  P[Generate candidates] --> A[Local authorization ledger]
  A --> W[Isolated worker]
  W --> S[Score and holdout check]
  S --> R[Hashed receipt]
  R --> K[Separate receipt check]
  K --> D[Approve adoption, then commit or reject]
  D -->|next generation| P
  C[CAIN decides]:::todo -.-> A
  M[MCPGate enforces]:::todo -.-> W
  R -.-> V[Independent verifier]:::todo
  R -.-> X[ClawX preserves]:::todo
  classDef todo stroke-dasharray: 5 5
```

| Step | Source | State |
|---|---|---|
| Discovery and candidate generation | [`generator.py`](improver/candidate_generation/generator.py), [`invent.py`](improver/invention_engine/invent.py) | Implemented |
| Evaluation | [`evaluator.py`](improver/evaluation_engine/evaluator.py) | Implemented, synthetic tasks |
| Selection | [`selector.py`](improver/adaptive_selection/selector.py) | Implemented |
| Authorization | [`authorization.py`](improver/governance/authorization.py) | Implemented: one local ledger. In development the program approves itself; production needs a signature by a pinned key |
| Isolated execution | [`sandbox.py`](improver/invention_engine/sandbox.py), [`worker.py`](improver/invention_engine/worker.py) | Implemented on Linux, with a system-call deny-list |
| Receipts and their verifier | [`security_profile.py`](improver/evaluation_engine/security_profile.py), [`receipt_verifier.py`](verification/receipt_verifier.py) | Implemented, unsigned by default. [`ledger_verifier.py`](verification/ledger_verifier.py) checks a whole run |
| Adoption | [`run_rsix.py`](run_rsix.py) | Implemented: own approval, one transaction, [crash-tested](evidence/rsix/stage20/STAGE20_31_PROCESS_AND_CRASH_MATRIX.md) |
| Improving the search policy | [`self_modify.py`](improver/self_modification/self_modify.py) | Implemented; no evidence that it improves the search |
| CAIN decision service, MCPGate, ClawX | none | **Not integrated** |

## What it can do

- **Invent and vary strategies.** Six operators change parameters, and a grammar composes new small programs.
- **Run untrusted candidates in isolation.** A syntax allow-list, then a separate process under Bubblewrap with no network, an unprivileged user, resource limits and a seccomp deny-list. If Bubblewrap is missing, the run is refused.
- **Approve one execution at a time.** A durable SQLite ledger binds an approval to the candidate, tasks, policy, repository, commit, generation and ledger, and accepts it once.
- **Adopt only with verified evidence.** An adoption needs two checked receipts that show a gain, plus its own approval. All of it is committed together or not at all.
- **Leave checkable evidence.** Every evaluation makes a receipt with hashes that a separate program recalculates.

## Evidence

Start at the **[Public Evidence Center](evidence/rsix/README.md)**.

| Stage | What is there | State |
|---|---|---|
| [20.33](evidence/rsix/stage20/stage20.33-adaptive-improver/STAGE20_33_FINAL_REPORT.md) | Outside witness, opt-in adaptive engine, attack suite, disclosure check, threat model | Branch `stage20.33-adaptive-improver` |
| [20.33, second level](evidence/rsix/stage20/stage20.33-meta-learning/README.md) | Search policies as governed candidates, exam rule v4, separate lineages, held-out families, compiled player, campaign gate | This branch |
| [20.32](evidence/rsix/stage20/STAGE20_32_FINAL_REPORT.md) | Paired rewards, exam drawn after the candidate is fixed, comparison with raw data, one complete run ledger | `stage20.32-measurable-improvement` |
| [20.31](evidence/rsix/stage20/STAGE20_31_FINAL_REPORT.md) | Adoption transaction, crash matrix, two complete run ledgers, engine comparison | Published in `f705ae6` |
| [20.26](evidence/rsix/stage20/stage20.26-authorization-ledger/README.md) | Authorization ledger, execution gate, replay protection, and ten demonstrated gaps | Published in `304c6e0` |
| [20.25](evidence/rsix/stage20/stage20.25-receipt-provenance/README.md) | Receipt provenance, verifier, sandbox and governance tests, threat model | Published in `a7b7138` |
| [20.24](evidence/rsix/stage20/stage20.24-checkpoint/README.md) | Original governance checkpoint `d021ae5`: bundle, patch, raw results | **Preserved historical checkpoint, not merged**; [decision for each file](evidence/rsix/stage20/STAGE20_31_CHECKPOINT_RECONCILIATION.md) |

[Release document](evidence/rsix/stage20/PUBLIC_EVIDENCE_RELEASE.md) · [Inventory with SHA-256 and commit for every file](evidence/rsix/stage20/evidence_inventory.json) · [Corrections](evidence/rsix/stage20/ERRATA.md) · [Claim registry](evidence/claim_registry.json)

## Reproduce

**Check this release** (Linux, Python 3.12 or newer, Git, about three minutes; the sandbox tests also need root and Bubblewrap, and are skipped without them):

```bash
git clone -b stage20.33-meta-learning https://github.com/cainstudio/cain-42-rsi-x
cd cain-42-rsi-x
python3 -m pip install pytest==9.1.1
python3 -B evidence/validate_registry.py
python3 -B -m pytest -q -p no:cacheprovider tests
bash quick_verify.sh --commit "$(git rev-parse HEAD)"
```

**Run the loop yourself** (as root, about four minutes, in a new folder):

```bash
python3 -B run_rsix.py run --approver local-dev --out /tmp/rsix-run
python3 -B verification/ledger_verifier.py /tmp/rsix-run/governance/ledger_export.json
```

**Rerun the published experiments** (from `main`, the audited commit; about 30 seconds). It deletes the outputs from a working copy, runs both campaigns again and compares every file byte for byte:

```bash
git checkout e49e58dd679c0f1297c8a4c00f3d167e4bae0f54
python3 -B verification/reexecute.py
```

Use a full clone, because pins are checked against their commits. Passing shows that the evidence is intact and the numbers follow from the code. It does not show that recursive self-improvement works.

## Research results

| Question | Result |
|---|---|
| Did the loop find a better strategy? | On the synthetic sealed suite the score rose from 0.4584 (G0) to 0.5648 (G5), difference +0.1064 [0.0296, 0.1833], then reached a plateau |
| Can that gain be trusted? | Not yet. [A later analysis](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage11-2026-12-21/experiments/stage_11) found that scores depend on a candidate's name, so it must be measured again |
| Did the improver get better at improving? | **Not supported.** +0.00525 [-0.0206, 0.0309] over 30 episodes, and [the earlier results do not support it either](experiments/second_order_correction_2026-12-23/README.md) |
| Did a larger preregistered test show it? | **No.** Stage 13 met [3 of 9 criteria](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage13-2026-12-21/experiments/stage_13/evidence/main_1fe732d/REPORT.md); inheritance did not raise the rate of improvement |
| Does the new search engine end better? | **Not shown.** +0.0089 [-0.0017, 0.0195] over 24 lineages. It is faster at first: +0.0725 [0.0380, 0.1070] after one generation ([comparison](evidence/rsix/stage20/stage20.31-adoption-transaction/engine-comparison/README.md)) |
| Does the loop keep improving after its first generation? | **Not shown.** +0.0134 [-0.0007, 0.0274] over 24 lineages with the stricter test ([report](evidence/rsix/stage20/STAGE20_32_FINAL_REPORT.md)) |
| Does learned search knowledge help a fresh search? | No sign of it: -0.0073 [-0.0233, 0.0088] over 40 pairs (exploratory). Later generations gained from the inherited solution |
| Does learning improve the improver itself? | **First exploratory signs, not established.** Same compute: +0.0186 [+0.0139, +0.0233] on seen and +0.0146 [+0.0104, +0.0187] on held-out families, 5 of 5 lineages. Below the original with 2x compute. As searchers for better improvers, learned policies beat the original, but not clearly blind proposals ([results](evidence/rsix/stage20/stage20.33-meta-learning/README.md)) |
| Does an adaptive improver learn to search better? (first design) | **Not established.** Learned knowledge beat none by +0.0119 [0.0028, 0.0210], but scrambled knowledge did as well, and on an unseen task family it did harm ([results](evidence/rsix/stage20/stage20.33-adaptive-improver/M3_EXPLORATORY_RESULTS.md)) |
| Is there room left on these tasks? | Hardly. A hand-written planner reaches 0.641, the engines 0.609 and 0.618 (exploratory) |
| Why does improvement stop? | [Stage 14](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md): after the first gain, a genuine improvement per generation fell from 0.47 to 0.003 (exploratory) |

These are different things, and only the first two have any support here: a working loop, a measured gain, a reproducible advantage, an improver that improves, gains that carry over generations, governed adoption, and independently replicated scientific RSI.

## Limits

- **Synthetic tasks only.** Nothing here shows a gain on real problems.
- **Governance is local.** In the published runs the program approved itself. Production mode needs an outside signature, but no complete run with an outside approver exists.
- **Not exactly-once.** A worker killed before its receipt leaves an unknown outcome, and the ledger says so. A stopped run is not resumed.
- **The ledger file is not protected from its owner.** Whoever can write it can replace it or put back an older copy.
- **No trust anchor.** Receipts are unsigned by default. A hash shows that something changed, not who made it.
- **The sandbox is one layer.** Its system-call filter is a deny-list, nothing attests the host or kernel.

More: [limitations](LIMITATIONS.md) · [threat model](SECURITY_THREAT_MODEL.md) · [controls](SECURITY_CONTROLS.md) · [governance](GOVERNANCE_MODEL.md)

## Find your way

| Folder | Contents |
|---|---|
| [`improver/`](improver/) | The program: generation, invention, evaluation, selection, governance |
| [`tests/`](tests/) | Receipt, sandbox, isolation, governance, authorization and evidence tests |
| [`verification/`](verification/) | Offline verifiers and tamper tests |
| [`evidence/`](evidence/) | Claim registry, schemas, Stage 20 evidence |
| [`generations/`](generations/), [`experiments/`](experiments/), [`results/`](results/) | Frozen research records. Do not write a new run into them |
| [`TIMELINE.md`](TIMELINE.md), [`EVOLUTION_ROADMAP.md`](EVOLUTION_ROADMAP.md) | History and plans |

## Review and contribute

The most useful contribution is a failed check. Follow the [independent review guide](evidence/rsix/stage20/INDEPENDENT_REVIEW_GUIDE.md), then [open an issue](https://github.com/cainstudio/cain-42-rsi-x/issues) with the commit, the command and its output. The repository has no license file yet, so ask before reusing the code.
