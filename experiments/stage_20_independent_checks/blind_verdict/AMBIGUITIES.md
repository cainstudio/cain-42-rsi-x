# What the written protocol does not decide (code-blind reading, texts of 2026-12-22 15:04Z)

Letters mark effect: **V** can change a verdict, **R** blocks an outside reimplementation, **T** text only. "My choice" is what verdict3.py does.

| # | Kind | Gap | My choice |
|---|---|---|---|
| A1 | V | The "ten transitions listed in closure19.py" are not in the text. The verdict table has eleven rows apart from scope and mechanisms, and compounding is not its tenth, so the list cannot be inferred | all eleven rows |
| A2 | V | PARTIALLY CLOSED needs "test, validated improvement, inheritance and second order": which verdict rows are these? | Held-out, Improver improvement, Functional inheritance, Second-order |
| A3 | V | "Recalculation", "re-execution", "integrity" have no pass conditions. How many re-executed lineages, which arms, what equality? `min_rescored: 600` is not explained and seems to conflict with "every row is re-scored" | booleans supplied from outside, false if absent |
| A4 | V | "Significant" (scrambled "at least significant", "a significant gain of any size") : Holm p alone, or also 99% CI above 0? | both |
| A5 | V | "C better than FD": SUPPORTED or only significant? | SUPPORTED |
| A6 | V | Contrasts in no Holm family (G4-G0, C-PLACEBO, T:T1_near, ...): which p decides, and can one be called SUPPORTED? | raw p shown, never usable in a verdict |
| A7 | V | SD of "G0 lineage gains in that problem class": pooled over families or within family, ddof, arm A only? | pooled over families, ddof 1, arm A |
| A8 | V | "Later generation better than its parent": does G1-G0 count? Section I adds "only if something was adopted in its segment": in how many replicates? | G2-G1 to G8-G7; adoption not checked |
| A9 | V | A/A "significant at 99%": two-sided? AA-A has no Holm family. Does a loud or missing A/A cancel every verdict (section J) or only the three that name it (table)? | two-sided 99% CI; cancels all; missing = loud |
| A10 | V | "Edit-group removal": six groups; is library one, and must it be SUPPORTED or significant? Scrambled excluded? | library counts, scrambled does not, SUPPORTED |
| A11 | V | Invention: must the same motif pass both implementations? Does a borderline value (0.94 to 0.95) count? "Half" at odd R? | external count, rounded up |
| A12 | V | A missing lineage "stops the analysis or makes the contrast NOT EVALUABLE": which, when? | missing cell: NOT EVALUABLE; duplicate, mislabelled or wrong family count: no positive verdict |
| A13 | V | 4% of G0's mean gain: point estimate against point estimate, on held-out T1-T3 at 3,296 runs? | yes |
| A14 | V | "Evidence of no effect" for P3 if the 95% CI excludes the smallest effect: 0.0035, or the larger of 0.0035 and 4%? | 0.0035, upper end below it |
| A15 | V | Which snapshot is chosen when two cycles are equally near i*T/8? Can cycle 0 (G0) be S1? | not in this program |
| A16 | V | Labels short of SUPPORTED are not defined per verdict ("there is no partial label" for second order implies others have one). matrix20's VERIFIED/PARTIAL/FAILED/OPEN/NOT TESTABLE has no written rule. The owner asks for PASS/PARTIAL/FAIL/BLOCKED/NOT TESTED/NOT ESTABLISHED: a mapping is needed | supported or not |
| B1 | R | The format of rows.jsonl is in no protocol text (I have it from a message); replicate numbering from 0 or 1 is not stated | from 0 |
| B2 | R | Arms B at deployment, CB, Cx4, Ex4, RANDOM, PLACEBO, C-..., Conly-library are not defined precisely enough to rebuild | |
| B3 | R | Wearing arms: objective 1 is "mean quality of pulled arms / q_best". Is quality q_i or q_i*scale^k (the wear)? The two give 0.68 against 0.43 for the default solver in my example. This is the task all of P1-P3 are measured on | open question, please answer in SPEC.md |
| B4 | R | SPEC.md contains no search specification | needs a SEARCH_SPEC |
| B5 | R | Zero variance in floating point: what counts as exactly zero? | V <= 1e-30 |
| C1 | T | CRITERIA.md: opens with "Written before any pilot score existed", then says pilot 5 gains had been seen. H3, level 2b and training salt are missing from "what was changed when" | |
| C2 | T | STATISTICS.md: left-skew row says "see results/..." instead of a number | |

Not an ambiguity, but worth stating in the protocol: N4 uses SELF's halfway improver as both target and controller, so N4-N0 and N8-N4 share noise with S4; all contrasts inside a replicate are dependent. Holm stays valid under dependence.
