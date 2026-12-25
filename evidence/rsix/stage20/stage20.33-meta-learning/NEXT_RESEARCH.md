# What should be tried next, and in what order

The improver tunes 18 settings of nine fixed ways to change a solver. Gains stop after about five generations, doubling the compute still gives more, and blind search for policies comes close. More tuning of the same 18 settings is unlikely to change that. Judged by value for the main question, whether it can clearly fail, cost, and risk:

| Order | Experiment | It fails if | Cost | Security |
|---|---|---|---|---|
| **1** | **Decide whether learning beats blind search** (the prepared nine-strategy campaign) | full minus random includes 0 on held-out families | About 1.6 million searches, 1 to 2 hours here | None new; needs the owner's signature |
| **2** | **New ways of changing a solver, not only new settings.** A small language of safe steps (pick, scale, mix, reflect, reset) from which the improver builds operators | Built operators do not beat the nine fixed ones on held-out families at equal compute | A new space with strict limits; weeks, not hours | Operators stay data that is interpreted. No generated code |
| **3** | **Fewer false discoveries.** Compare exams that stop early, exams of fixed size, and measuring a winner again before adoption, on candidates whose true value is known | No rule adopts more real gains at the same rate of false ones | Low, simulation first | The rule must stay outside the improver |
| 4 | Learning where to spend compute: long or short looks by how certain the ranking is | Same quality is not reached with 25% fewer searches | Low | None |
| 5 | Noticing a plateau and leaving it: restart, widen, or stop | Restarting does not beat going on, at equal compute | Low; the records for a first look exist | None |
| 6 | Transfer: start on new families with knowledge from old ones | Transferred start is not better than an empty and a scrambled one | Medium, needs its own campaign | Knowledge format must stay strict |

**Recommendation:** 1, then 2. Experiment 1 says whether there is anything to build on. Experiment 2 is the first one in which the improver could find something its authors did not list. 3 can run beside them, because everything else depends on exams that are right. The rest waits.
