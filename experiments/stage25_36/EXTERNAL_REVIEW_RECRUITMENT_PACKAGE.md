# External review: recruitment package

**REVIEWERS NOT APPOINTED.** Nobody has been contacted, and nobody has agreed to anything. Sending an invitation is the owner's decision.

## Roles

| | Holdout custodian | Witness operator | SESOI reviewers (two) | Security reviewer |
|---|---|---|---|---|
| **Does** | Creates, seals and holds the test tasks on their own machines; publishes commitments; releases data afterwards | Keeps a copy of the custodian's log head and publishes it | Each decides alone what effect would matter, or that none can be justified | Attacks governance and evaluator code; reports findings |
| **Needs** | Experience holding private test data; own infrastructure | Ability to run a small service for months | One statistician; one person who knows the application | Applied cryptography and Linux isolation |
| **Receives** | Code, scoring rules, candidate hashes | Log heads only | The brief below | Full source, tests, known limits |
| **Never receives** | Pressure to share labels | Task data or labels | Sample-size tables, budgets or pilot effects before answering | Live keys or holdout data |
| **Never gives us** | Labels before the signed analysis | Advance warning of what it will publish | A shared answer before both are filed | — |

All follow `INDEPENDENCE_AND_CONFLICTS_POLICY.md`. Security findings stay private until fixed or for 90 days, then are published. Everything else is public once filed.

## Questions, to be answered in writing

**Custodian.** Who can read the labels? Where are they stored? Did any project member help create the tasks? How would you detect a leak? Will you publish refused and interrupted sessions?

**Witness operator.** Who administers your machine? How would you notice a log head that goes backwards? How do you publish it so that we cannot change it?

**SESOI reviewers.** What decision would a better improver change? What is one unit of improvement worth there, and how do you know? What does it cost? Would spending the same compute on random search do as well? What is the smallest effect worth having, or why can none be given?

**Security reviewer.** Can a receipt be replayed or forged? Can the ledger be shortened unnoticed? What must an attacker control in each case? Can a candidate read labels or earn credit without observations? Which statement in our reports is stronger than the evidence?

## Keeping the SESOI review unbiased

**Do not tell reviewers which threshold makes the experiment easier or cheaper.** This has a practical problem: `experiments/stage25_35/SESOI_REVIEW_PROTOCOL.md` is public and contains a table of sample sizes for each threshold. Send only the questions above, ask reviewers not to look at the repository before filing, and have them declare anything they have already seen.

## When a contribution counts

| Accept | Reject |
|---|---|
| Identity checked through an independent channel | Identity unclear or conflict undisclosed |
| All questions answered, reasons given | Agreement without reasons |
| "Cannot justify" and negative findings count in full | Answer changed after seeing results or our preferences |

## Where to look

Found by a web search on 2026-12-22. Only the search results were read. These are places to ask, not recommendations, and none has agreed to take part.

| Role | Starting point | Check first |
|---|---|---|
| Security | [OSTIF](https://ostif.org/), a nonprofit that arranges security audits for open-source projects | Whether a small research project qualifies; funding |
| SESOI, statistics | [American Statistical Association list of accredited members](https://ww2.amstat.org/accreditation/roster.cfm) | Experience with smallest effects of interest |
| Study design | [Peer Community In Registered Reports](https://rr.peercommunityin.org/about), which reviews study plans before data collection | Whether the topic is in scope |
| Custodian | [Vals AI](https://www.vals.ai/content/ai-evaluation), which says it keeps private test sets | Whether it holds data for others; fees |
| Witness; SESOI, application | No candidate found | — |

## Draft invitation

> We are looking for an independent [role] for a study of whether an automated improver can build better improvers. So far there is no evidence that it can, and a negative finding is as useful to us as a positive one. The work is [scope]. You would work from your own systems, publish your conclusion whatever it is, and declare any conflicts. May we send you the written questions?

## Outreach record

| Date | Role | Contacted | Channel | Response | Confirmed in writing |
|---|---|---|---|---|---|
| — | — | Nobody | — | — | — |
