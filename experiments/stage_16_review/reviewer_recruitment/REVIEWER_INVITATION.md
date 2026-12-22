# Invitation to review: CAIN-42 Stage 15 experimental design

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Status words: **VERIFIED** (re-computed by the authoring system, reproducible; not independent) · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED**.

*Template for the project owner to send. Nobody has been invited yet. Fill in the bracketed fields; do not add any reviewer's name to the repository until they have agreed in writing.*

---

Dear [name],

We are asking for a critical, independent review of an experimental design. We are not asking for an endorsement.

**The question.** CAIN-42 is a bounded program-search system. It retains improved programs and also learns a "process state" that steers its own later search. The design asks whether anything learned this way makes *later improvement* more likely, beyond what repeated search and exposure explain. In short: does the system improve its own improvement process, measurably and transferably? Our past results suggest the honest answer may be "no", or "not measurably at this scale". Improvement collapsed after one cycle, and libraries showed no functional inheritance.

**Why we need you.** Everything so far has been designed, implemented, audited and verified by the same AI development system. Its internal audits found eight design-level problems after three revisions, so it plainly misses things. Internal verification shows only that the documents are consistent and the arithmetic reproducible. It cannot show that the design is sound. We need someone with no involvement in the project to find what we missed. You may conclude that the study should not be run.

**What to review** (all public):
- Repository: https://github.com/cainstudio/cain-42-rsi-x
- Branch `campaign-governed-rsi-stage15-rev5-handoff-2026-12-22`, commit `e96baed1957b8867a09781d3c510ecd1bcb1f74b`
- Start with `experiments/stage_15_proposal/rev5_handoff/STAGE15_EXTERNAL_REVIEW_HANDOFF.md`. It is a self-contained brief of about 10 pages, with links to the full protocol.
- Answer `experiments/stage_15_proposal/rev5_handoff/STAGE15_EXTERNAL_REVIEW_QUESTIONS.md` (questions Q1–Q14).

**Known weaknesses, to save you time and so you can go further:**
- **X4:** "SUPPORTED" is undefined. Depending on the rule, a true effect at the minimum meaningful size is declared SUPPORTED 84% or 25% of the time.
- **X6:** The gate's false-retain rate is not demonstrated. Under lineage clustering, our calibration acceptance rule accepts a 5% gate up to 12.4% of the time.
- **X11:** The donor threshold τ = 0.147 depends on a convention: 0.11–0.22 across reasonable choices.
- **X12:** Multi-step mutations get no credit, which may hide learning.
- **X13:** The library-similarity signature mislabels 32.9% of matches on real primitives.
- **X14:** Programme-wide error control is weaker than stated: worst case 0.067 instead of 0.05.
- **X15:** The missing-data rule drops power from 0.80 to 0.47 at 2.5% missingness.
- **X16:** Two confirmatory hypotheses are underpowered (0.649 and 0.569).

**Limits on second-order claims.** The two-hop test of second-order improvement has power 0.321 at the affordable size (blocker X8, NOT TESTABLE). The study cannot establish second-order RSI whatever its results, and we do not claim it can.

**What we ask of you:**
- Written reasoning and evidence for each answer, including your own calculations or alternative analyses where useful.
- Explicit rejection of anything you think is wrong, including the whole design.
- Your disclosure form (`REVIEWER_DISCLOSURE_FORM.md`), returned before or with the review.
- Your report in `REVIEWER_RESPONSE_TEMPLATE.md` format (optional; any written format is acceptable).

**How your review is used:**
- It is published unedited, under your name or a pseudonym you choose.
- Our written response appears beside it, and points of disagreement stay visible.
- Nothing you write will be described as an endorsement unless you say so explicitly in writing.
- An independent operator, not the authors, then makes the design decisions with your review in hand.

**Practicalities:** [expected effort, e.g. 1–2 days] · [deadline] · [honorarium, if any; it must be disclosed in the published record] · contact [project owner's chosen contact].

Thank you for considering it.

[Sender name, role]

---

## Who is eligible
- No authorship, implementation, funding or employment relationship with CAIN-42 or its owner, now or in the past.
- Relevant expertise in at least one of: experimental design and statistics for computational experiments, evolutionary or program search, meta-learning, or reproducibility research.
- Willing to have the review published.

A reviewer who meets only part of this may still review, provided the gap is disclosed and published.

## Status of recruitment

| Date invited | Reviewer | Agreed? | Disclosure received | Review received |
|---|---|---|---|---|
| — | **No reviewer has been invited or identified.** | — | — | — |

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
