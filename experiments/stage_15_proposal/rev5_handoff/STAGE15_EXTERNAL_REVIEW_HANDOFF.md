# CAIN-42 Stage 15: external review handoff

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

**For:** a researcher who has never worked on CAIN-42. You should be able to understand and attack this proposal without asking its authors anything. Where this document summarises, the linked source governs.

**Who wrote it.** The proposal (v1, rev2, rev3), its internal audits and this handoff were all written by the same AI development system. **No independent human has reviewed any of it.** Every "VERIFIED" label means "re-computed by that same system and reproducible from the repository", not "checked by someone else".

**What we are asking.** Find what the authors missed. The design may need substantial revision, or may not be worth running at all; both are legitimate conclusions. Questions to answer: `STAGE15_EXTERNAL_REVIEW_QUESTIONS.md`.

## 0. Exact versions

| Item | Commit or location |
|---|---|
| Repository | https://github.com/cainstudio/cain-42-rsi-x |
| This handoff | branch `campaign-governed-rsi-stage15-rev5-handoff-2026-12-22`, based on `884c80cf8c3eda6ea85860d928e393a90295d89d` |
| rev4 review package (latest design review) | branch `campaign-governed-rsi-stage15-rev4-review-2026-12-22`: package `758671c`, head `884c80c` (fresh anonymous-clone verification 40/40 at `884c80c`, recorded in `phase1/`) |
| rev3 proposal (the protocol under review) | branch `campaign-governed-rsi-stage15-review-2026-12-21`, head `111107e`; protocol `experiments/stage_15_proposal/rev3/02_STAGE_15_PREREG_PROPOSAL_rev3.md`; SAP `rev3/04_STATISTICAL_ANALYSIS_PLAN.md`; hypothesis matrix `rev3/03_HYPOTHESIS_TEST_MATRIX.md` |
| Stage 14 diagnostics | branch `campaign-governed-rsi-stage14-2026-12-21`, head `171aca5`; `experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md` |
| Stage 13 raw lineages | `experiments/stage_13/evidence/main_1fe732d/lineages/` |
| Search-system source | `experiments/stage_13/src/search12.py`, `experiments/stage_13/src/core12.py`; `experiments/stage_11/src/core11.py` |

Paths in the rest of this document are relative to `experiments/stage_15_proposal/` unless they start with `experiments/`.

## 1. Research question and hypotheses

**System.** CAIN-42 runs a bounded program search. A "lineage" holds an incumbent program (a bandit-style arm-selection policy written in a small expression language). Each generation it proposes 24 mutations, screens and refines them (1,648 oracle runs per generation), and a statistical gate decides whether to retain one as the new incumbent. A process state θ (Beta pseudo-count tables over mutation operators, targets, features and binary operators) is updated from which proposals succeeded; it steers later proposals by Thompson sampling. A library of reusable primitives can be learned.

**Question.** Does anything learned by one lineage make *later improvement* more likely, beyond what repeated search and exposure explain? And can the effect of human-designed changes to the search loop be separated from self-improvement?

**Claims ladder** (`rev3/02_...` §1; full test matrix `rev3/03_HYPOTHESIS_TEST_MATRIX.md`):

| Rung | Claim | Confirmatory tests |
|---|---|---|
| R1 | First-order improvement: final program beats the start program on independent truth tasks | H1 |
| RS | Human-designed interventions (factor A exhaustion escape, B behavioural dedup, C gate recalibration) improve search | H3a–c, factorial main effects |
| R4 | Improvement continues past the early phase (still first order) | H2a (truth gain gen 4→12) ∧ H2b (second-or-later truth-confirmed retains) |
| R2 / R2T | Functional inheritance of a validated library (R2T: on sealed, unseen domains) | H4a–c (V beats U, S, E), H4d (knockout), H5 |
| R5 | One-hop transfer of improvement capability: a donor's learned θ raises a fresh recipient's improvement rate on sealed domains | H6d testability gate, then H6a–c (T-learned beats T-naive, T-scrambled, T-yoked); H7 dose-response |
| R6 | Second-order improvement (the improved improver passes on improved improving) | H8 two hop + H9: **NOT TESTABLE under the current budget (X8); no R6 claim can come from Stage 15** |

## 2. Stage 14 findings and their limits

Source: `experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md` (exploratory diagnostics, not confirmatory).
- After the first retain, the per-generation chance of a truth-verified retain falls from 0.47 to 0.003 (384 replayed Stage 13 generations, all hash-identical).
- Fewer real improvements exist near the improved program, and the gate keeps few of those that do; neither is established as the main cause.
- Validated, scrambled and empty libraries were indistinguishable (32 paired lineages each).
- Stage 13's paired arms did not share proposal randomness; that noise (A/A SD ≈ 0.86 retains) is as large as the effects measured.
- The Stage 13 gate failed null calibration (8.5% false retains per null generation).
- **Limits:** n = 32 per variant; G = 8; library on; confirm suite, not a truth suite. All Stage 15 variance assumptions come from these data.

## 3. Stage 15 design (rev3 protocol, with rev4 findings)

**Common harness** (`rev3/02_...` §2): equal compute (1,648 runs per generation in every cell); paired cells share task suites and a base proposal stream; label-blind truth scoring on 400-run suites with common random numbers; ledgered, hash-chained runs with crash/resume; no task-solution carryover.

| Part | Design | n | Primary endpoint |
|---|---|---|---|
| I | 2×2×2 factorial over A, B, C, library off, G = 12; A/A seed twins in 2 cells | 82 replicates | P1 truth gain; P2 gain gen 4→12; Q2 second-or-later truth-confirmed retains |
| II | 88 independent pool lineages each yield libraries **V** (validated on a separate suite), **U** (same lineage, proposed but not retained, size/operator matched), **S** (scrambled), **E** (empty); recipients G = 12; II-T on sealed set A | 88 | P1; retains on set A (H5) |
| III | Donors (82 Part I A1B1C1 lineages + 49 top-up) give θ = shrunk generation-12 process state. Recipients on sealed set B, G = 8: T-learned, T-naive, T-scrambled (derangement of each table's keys), T-yoked (donor's update log replayed with credit permuted), dose arms α = 0.25, 0.5; optional hop-2 cells | 131 donors | IR = truth-confirmed retains per recipient; IR_post |
| R | Independent reproduction of H6a–c by a different operator, new salts and donors | 103 | IR |

**Definitions that matter for the controls:**
- *Inheritance* (Part II) = a validated library raises recipient improvement relative to an equally exposed unvalidated library (U) from the same lineage, a size-matched scrambled library (S) and none (E). U separates *validation information* from *on-distribution exposure*.
- *Transfer of improvement capability* (Part III) = the learned θ raises the recipient's rate of truth-confirmed retains relative to: naive θ (no learning), deranged θ (same counts, wrong keys: structure control), yoked θ (same number and size of updates with credit decoupled from success: "running" vs "learning from improvement").
- *Truth-confirmed retain* = paired truth gain over the previous incumbent > δ = 0.02.
- *SESOI*: 0.01 truth gain; 0.3 retains per lineage (fixed in v1, commit `ee7ca8a`).

## 4. Statistical decision rules and alternatives (X4)

rev3 rule (B): SUPPORTED = significant **and** point estimate ≥ SESOI. Alternatives A (significance only, direction prespecified), C-strict (CI lower bound ≥ SESOI), C-lenient (CI positive and SESOI not excluded). Operating characteristics: `rev4/STAGE15_DECISION_RULE_COMPARISON.md`.

| P(SUPPORTED) at a true effect = SESOI | A | B | C-strict | C-lenient |
|---|---|---|---|---|
| H2a (n 82) | 0.805 | 0.503 | 0.005 | 0.805 |
| R5 = H6a–c (n 131) | 0.839 | 0.253 | 0.000 | 0.839 |
| P(SUPPORTED) at half the SESOI, H3 main effect | 0.760 | 0.000 | 0.000 | 0.236 |

**Consequence:** depending on the rule, a real effect of exactly the minimum meaningful size is declared SUPPORTED 84% of the time or 25% of the time. No rule has been chosen.

## 5. Sample sizes and compute

Power (rev4 independent recomputation, `rev4/STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md`): H2a 0.803; H2b **0.649**; H3 ≈ 1.00; R2 joint 0.841; H5 joint **0.569**; R5 joint 0.835; H7 0.949; H8 **0.321** (361 donors needed); H9 joint 0.839. At 1.25 × the proxy SD most joint powers fall to about 0.55.

Compute (oracle search runs; `rev3/05_RESOURCE_BUDGET.md`): Part I only 21.45 M with scoring (7.2 × Stage 13); full programme 56.80 M (18.9 ×); proposed pilot 10.31 M (`rev4/STAGE15_PILOT_PROTOCOL.md`); making R6 testable would need about +96 M.

## 6. The most consequential concerns

These are the authors' own findings. You may find worse ones.

| ID | Concern | Evidence | Why it matters |
|---|---|---|---|
| **X4** | Meaning of SUPPORTED undecided | §4 above | Changes P(SUPPORTED) at the SESOI from 0.84 to 0.25 for R5; changes what a positive verdict means |
| **X6** | Gate false-retain rate undemonstrated; rev3's acceptance rule invalid under clustering | `rev4/STAGE15_GATE_CALIBRATION_PROTOCOL.md`: naive Clopper–Pearson accepts a gate with a true 5% rate up to **12.4%** of the time when null generations share lineages (design-effect correction: up to **7.3%**) | Retains are the outcome of Parts I–III; an uncalibrated gate makes every retain-based endpoint uninterpretable |
| **X11** | Donor threshold τ = 0.147 depends on a convention | `rev4/STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md` §1: 0.11–0.22 across reasonable conventions; if donors learn from half as many events, the testability rule passes at 0.147 but fails at a stratified 0.202 | The convention can decide whether Part III is testable at all |
| **X12** | Multi-step mutation credit | Same doc §2: zero credit (rev3 default) loses up to half of post-retain credit events | Biases toward "nothing learned"; interacts with X11 |
| **X13** | Library signature inadequate | Same doc §3: on 762 real Stage 13 primitives the 12-position rule's matches are **32.9%** functionally different; it separates **20.4%** of real duplicates. A 32-probe rank signature: 18.1% / 3.1% | U vs V separation (H4a) rests on it |
| **X14** | Programme-wide error control not delivered | Audit §4: eight claim families at α = 0.0167 each; least-favourable directional bound **0.067** (global null 0.041) | The SAP promises programme-wide control |
| **X15** | Missing-data rule removes power | Audit §5: H2a power **0.80 → 0.47** at 2.5% missing (worst-case imputation plus complete-case both required) | One lost lineage in 82 costs 15 points of power |
| **X16** | Underpowered hypotheses | H2b 0.649 (needs 107); R4 0.53–0.65; H5 joint 0.569 | R4 and R2T are likely inconclusive even if true |

**X1, X2, X3 remain unresolved** until real sealed domains, an independent operator and an actual external review exist. Without sealed domains, no transfer claim (R2T, R5) is possible.

## 7. Further sensitivities

- **τ and eligibility.** The testability rule needs the lower 95% Clopper–Pearson bound on the share of donors with D ≥ τ to be ≥ 0.5: at least 78 of 131. It passes with probability 0.58 if 60% of donors changed. Under intention to treat, if only 65% of donors transmit, R5 power falls to 0.29.
- **Pilot rule.** An external pilot with only a variance estimate released keeps type I error; a 20-replicate pilot pushes n past the budget cap 29% of the time, so ≥ 40 is proposed. Optional stopping would inflate α from 0.05 to 0.086 and is prohibited.
- **Variance proxy.** The retain SD 0.878 uses a gain > 0 confirmation rule; under Stage 15's δ = 0.02 rule the Stage 14 SD is ≤ 0.568, but the counts are sparse, so normal approximations are rough.

## 8. Sealed-domain custody, data integrity, governance

- **Custody** (`rev4/STAGE15_SEALED_DOMAIN_CUSTODY.md`): domains generated by an independent author on an operator-controlled host; salted commitments; signed, hash-chained custody ledger; operator-signed evaluation with a fixed query budget and aggregate-only results; canary and copy leak scans; commitment check at unsealing. The mechanism (`rev4/custody15.py`) passes 31/31 tests with a throwaway synthetic domain. **No sealed domain exists.** Residual risk: root on the custodian host bypasses file permissions.
- **Integrity** (`rev3/04_STATISTICAL_ANALYSIS_PLAN.md` §6, §8): integrity stops on ledger/hash divergence, compute ≠ 1,648, A/A identity failure, generation-0 inequality; no outcome-based exclusions; no interim looks.
- **Governance**: execution needs an Ed25519 grant; none has been requested or issued. Operator role: `rev4/STAGE15_OPERATOR_REQUIREMENTS.md`.

## 9. Blocker register (complete)

Machine-readable: `rev4/STAGE15_REV4_RECORD.json`. Prose: `rev4/STAGE15_BLOCKER_REGISTER.md`.

| ID | Blocker | Status |
|---|---|---|
| X1 | Sealed evaluation domains do not exist | OPEN |
| X2 | No independent human operator | OPEN |
| X3 | No external scientific review | OPEN |
| X4 | Meaning of SUPPORTED not decided | OPEN |
| X5 | Variance proxies from Stage 14 | OPEN |
| X6 | Gate false-retain rate not demonstrated | OPEN |
| X7 | New code not implemented (0 of 12 components) | OPEN |
| X8 | H8 two hop; R6; any second-order claim | NOT TESTABLE |
| X9 | Seed twins in only 2 of 8 Part I cells | OPEN |
| X10 | Budget tier not authorized | OPEN |
| X11 | τ = 0.147 convention-dependent | OPEN |
| X12 | Credit from multi-step mutations | OPEN |
| X13 | Library-overlap signature too coarse | OPEN |
| X14 | Multiplicity scope does not match the allocation | OPEN |
| X15 | Worst-case missing-data rule removes power | OPEN |
| X16 | H2b and H5 underpowered | OPEN |

Status words used here: **VERIFIED** (re-computed by the authoring system, reproducible), **PROPOSED** (written for a human decision), **OPEN**, **NOT TESTABLE**, **NOT AUTHORIZED** (no freeze, grant, pilot or experiment is authorized).

## 10. Possibility of substantial revision

The authors' own audits found eight design-level problems after three revisions. A reasonable reviewer could conclude that:
- Part III's transfer test is too fragile (τ convention, credit rule, intention-to-treat dilution, possible NOT TESTABLE outcome) to justify its cost;
- retain-count endpoints are too sparse and gate-dependent to carry confirmatory claims;
- the programme tries to answer too many questions at once, and only Part I (or a reduced Part I) should be preregistered.
These would be welcome findings.

## 11. Reproducing everything

```bash
git clone --branch campaign-governed-rsi-stage15-rev5-handoff-2026-12-22 https://github.com/cainstudio/cain-42-rsi-x.git
cd cain-42-rsi-x
python3 -I -B experiments/stage_15_proposal/rev5_handoff/verify15_rev5.py .          # handoff consistency (seconds)
python3 -I -B experiments/stage_15_proposal/rev4/verify15_rev4.py .                  # rev4 package (about 7 minutes; run as root for custody OS tests)
python3 -I -B experiments/stage_15_proposal/rev3/verify15_rev3.py .                  # rev3 protocol (about 8 minutes)
```
Python 3 standard library only. No oracle runs.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
