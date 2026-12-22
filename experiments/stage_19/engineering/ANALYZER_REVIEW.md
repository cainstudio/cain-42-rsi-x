# gcc -fanalyzer: review of all 10 warnings (engine v7)

Full log: `results/logs/gcc_analyzer.log`. Reviewed by the engine's author, not by an outside reviewer.

| Lines | Warning | Why it cannot happen for accepted input | Disposition |
|---|---|---|---|
| 89, 92, 102, 111 (7) | stack-based buffer under-read of `p`, `un`, `st` | The analyzer does not know the arity invariant. `ok_expr` accepts an expression only if the running operand count never drops below 1 and ends at exactly 0. For such a prefix expression read right to left, every operator finds its operands on the stack | false positive |
| 89, 115 (2) | uninitialised `un[...]` | Same invariant. Accepted length is at least 1, so one value is left in slot 0 | false positive |
| 204 (1) | uninitialised `fill[b]` | The loop reads only b < nb, and `fill[nb] = 0` is set before nb grows | false positive |

What the review relies on: `ok_expr` runs on every expression that crosses the library boundary. Search-made expressions are not re-validated; for them the evidence is the ASan, UBSan and uninitialised-pattern runs (no report, same output hash). That is testing, not proof.
