# Stage 20.33, second level: the improver improves its own way of searching

**The RSI-X loop now also works on the improver.** A candidate is no longer only a better solver but a better *search policy*: 18 settings that decide how the improver looks for solvers. Such a policy goes through the same path as everything else: proposal, signed approval, exam on 180 new tasks, receipts, adoption, inheritance.

Status: exploratory, 25 December 2026. AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. Level E: NOT ESTABLISHED. Independent external replications: 0. Everything here was run by CAIN on one machine. The Grokbot certificates do not cover it.

## What was found

All numbers are recomputed from the raw rows by `results.py`; its output is [RESULTS.txt](RESULTS.txt). Gains are in solver quality, where 1 is the exact optimum.

| Question | Result, with 95% interval | Reading |
|---|---|---|
| Do learned improvers find better solvers than the original, with the same compute? | seen families +0.0186 [+0.0139, +0.0233], held-out families +0.0146 [+0.0104, +0.0187], harder tasks +0.0290 [+0.0226, +0.0354] | Yes in this campaign, in all 5 of 5 separate lineages |
| Does it grow over generations? | seen families: +0.0041 after generation 1, +0.0178 after generation 5, then flat | It rises, then stops |
| Is it better than simply computing more? | against the original with 2x compute: seen -0.0084 [-0.0131, -0.0037], held-out -0.0051 [-0.0092, -0.0009], harder -0.0007 [-0.0070, +0.0057]; below 4x everywhere | **No.** Learning is worth less than doubling the compute |
| Does the learned structure matter? | the same changes attached to other settings: seen +0.0047 [-0.0065, +0.0159] | It seems so |
| Does it survive a strict check? | corrected for 18 comparisons: seen [+0.0075, +0.0297], held-out [+0.0047, +0.0244], harder [+0.0140, +0.0440]; all 40 generations learned again with identical results ([audit](audit-explore-A.json)) | Yes, against the original with the same compute |
| Are learned improvers also better at finding *improvers*? | value of their finds minus those of the original: +0.0077 [+0.0036, +0.0118] | First sign of second-order improvement, not a confirmation |
| ... better than blind proposals at that? | +0.0027 [-0.0025, +0.0078] | **Not shown.** This is the control that matters most |
| Does recursion help, each adopted improver finding the next? | after 6 generations, against a fixed improver that does all the searching: +0.0040 [+0.0001, +0.0080], 10 lineages | It passed its preset criterion, but only just. In the generations before, and on seen and held-out tasks taken alone, the interval includes 0 |

So: task performance improved. The ability to find better improvers looks improved against the original but not against blind search. That each generation improves this ability further is not shown.

The recursion run was checked for false ancestry, missing or reordered generations and reversion to the first improver: no error. 36 of its 60 recursive searches were steered by a learned improver, the others came before the first adoption, and 4 of 4 repeated lineages were identical ([audit](explore-recursion-audit.json)). It is being repeated with 16 new lineages and all control arms; the rule for that run was committed before it started (`recursion_arms.py`), and its result will be published whatever it is.

## The governed run

`meta-run-ledger.json.gz` holds a complete run of the engine `meta` with signed approvals and a witness process. Generations 1 and 4 each brought a better improver that passed the exam and was adopted; the candidates of generations 2, 3 and 5 were refused. 15 approvals were signed. The offline check passes, and a replay repeats all five generations and all 720 recorded exam searches bit for bit. The approver signed everything it was asked, on the same machine, so this shows the mechanism and is not independent approval.
In the earlier [trial run](trial/README.md) the exam refused one gain and adopted another. Measured again on 900 fresh searches, the refused one was indeed a chance find (-0.0020 [-0.0048, +0.0009]) and the adopted one held (+0.0052 [+0.0025, +0.0080]).

## What is new in the code

- `improver/meta_improver/`: search policies as bounded data, the second-level learner, separate lineages, held-out task families with exact optima.
- `improver/governance/authorization.py`: exam rule `paired_gate.v4`; the ledger itself refuses false parents, altered settings, extra fields and altered knowledge. A policy cannot change its compute, its exam or its permissions.
- `improver/meta_improver/player.c`: compiled player, checked against the Python one play by play. A stored comparison of 6,792 plays found no difference and 24 times less CPU time per search ([player_equivalence.json](player_equivalence.json), older build of the player). `benchmark.py` measures search, task making and whole searches separately.
- [GOVERNANCE_ASSESSMENT.md](GOVERNANCE_ASSESSMENT.md): what is separated and what is not, attacks tested, defects found. [NEXT_RESEARCH.md](NEXT_RESEARCH.md): what to try next, ranked.
- `improver/meta_improver/campaigns.py`, `manager.py`: a campaign runs only with a frozen protocol and an outside approval that holds for exactly one state of the ledger.

## Check it

From the top of the repository:

    python3 -B evidence/rsix/stage20/stage20.33-meta-learning/results.py                  # all numbers from the raw rows
    python3 -B verification/ledger_verifier.py evidence/rsix/stage20/stage20.33-meta-learning/meta-run-ledger.json.gz
    python3 -B verification/replay_meta.py evidence/rsix/stage20/stage20.33-meta-learning/meta-run-ledger.json.gz
    python3 -B -m pytest tests/governance tests/native

`campaign.py`, `self_application.py` and `reexamine_trial.py` produced the raw rows; each states its design at the top. `recursion.py` and `audit_recursion.py` belong to the recursion result.

## Limits

- Exploratory: several designs were tried, nothing was preregistered, and the intervals are not corrected for several comparisons.
- The intervals over lineages do not include that all lineages were scored on the same task variants.
- The improver tunes 18 settings of a fixed set of operators. It does not write new methods, and the learner above it is fixed.
- Synthetic tasks: six small optimisation families, three of them used for learning.
- A confirmatory campaign with nine strategies is prepared but not run. Its [protocol](confirm-nine.draft.json) and [decision rule](decide.py) are complete. It is not frozen: the owner must name a key, and then sign the request for exactly this protocol, code and ledger state.
