# Stage 20.32: rule for the comparison, written before it was run

**Question.** With tasks that leave room and an exam that can see small gains, does the loop keep improving after its first generation, and does the exam keep out changes for the worse?

**Tasks.** The existing families REPAIR, MATH and CAUSAL with 32 pulls instead of 16. Measured before any engine run: with 16 pulls a planner that knows the task distribution reaches 0.631 (standard error 0.003) and plain random search reaches about 0.628, so nothing is left to improve. With 32 pulls the planner reaches 0.787 (0.002) keeping two arms in mind, and 24 random programs give a best of about 0.752. The planner's number is a floor for what is possible, not a proven maximum.

**Arms.** All use the same discovery code (`engine.discover`, 600 task runs per generation, paired rewards), the same baseline and the same generation names.
- `exam`: gate version 2, with one exam per candidate, 240 tasks per family, and a stricter bar for each further attempt against the same parent.
- `small gate`: gate version 1, 20 tasks per family with rewards independent per program. This is what `race` uses.
- `frozen`: the state of the `exam` arm after generation 1, never changed again.

The exam arm uses up to 1,440 task runs per generation for acceptance and the small gate 120. Compute is therefore **not equal** between those two; discovery is.

**Size.** 24 lineages of 6 generations. No early stop, no lineage left out, no second try.

**Measure.** Quality of the incumbent on 900 tasks per lineage that no arm uses otherwise, with paired rewards.
1. Primary: `exam` minus `frozen` at generation 6. **Repeated improvement is SHOWN only if the lower end of the 95% interval over lineages (t distribution, 23 degrees of freedom) is above 0.** Otherwise NOT SHOWN. A shown gain below 0.01 is reported as too small to matter.
2. Secondary, no verdict: `exam` minus `small gate` at generation 6.
3. Secondary, no verdict: for each arm, how many adoptions after generation 1 made the measured quality lower.

**Fixed.** Names `stage20.32|0` to `stage20.32|23`; `PYTHONHASHSEED=0`. The exam seeds follow from the lineage name so that the study can be repeated; in a governed run the ledger draws them.

**Limits.** The programs run in one process without the sandbox, which only this study's own grammar programs may do; nothing is adopted in any ledger. Same authors, synthetic tasks. A SHOWN result would not establish recursive self-improvement: the improver itself does not change here except for its search memory.
