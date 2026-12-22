# What was known before the freeze

Reconstructed on 2026-12-22 from the transcripts of the three Claude sessions that worked on the design, by searching their displayed output. Times are UTC. "Development gain" is the gain on the 24 development families, as written in training ledgers. No arm has been scored on held-out-style families yet; when pilot 7 is, it is listed below.

| Time | Seen by | What was visible | Families |
|---|---|---|---|
| 12:35 to 14:15 | campaign session | pilots 1 to 3 and short test runs: adoptions and development gains, SELF and FROZEN | old set, superseded |
| 13:21 to 14:15 | first review session | the same pilots | old set |
| 14:10 to 14:23 | first review session, then campaign session | headroom screen, G0 only, 11 problem types | screen families |
| 14:31 | first review session | **pilot 5, partial, SELF only**: replicate 0 from 0.112 to 0.184 in 8 cycles, adoptions in cycles 1, 3, 5, 6; replicate 2 with 3 adoptions by then | current set |
| 14:38 to 14:41 | the session that now runs the campaign | **pilot 5 partial ledgers**: SELF replicates 0 and 2 (gains 0.11 to 0.18, adoptions). No FROZEN data existed. Also a short test run (T = 2,700, one replicate): SELF 2 adoptions, FROZEN 1, other arms 0 to 3 | current set |
| after 14:41 | that session | pilot 7: number of ledger records only, no gains | current set |
| 14:47 | peer session | adoption entries of the first SELF cycles of pilot 7 | current set |
| 14:54 | peer session | **pilot 7 SELF gains per cycle, all four replicates**: about 0.112 rising to 0.169 to 0.186, flat after cycle 4 or 5 | current set |
| 15:01 | the campaign session | the same two facts, in the peer's message | current set |
| 15:14 | the campaign session | H3 tuning result: H3 +0.0303 ± 0.0020 over G0 on development families, H2 +0.0233 ± 0.0019 (`development/H3_TUNING.json`) | current set |

More in `independent/peer_review/INDEPENDENCE.md`.

## Decisions made after pilot 5 had been seen
| Decision | Direction | Could pilot 5 have influenced it? |
|---|---|---|
| Sustained compounding measured by four quarters | new hurdle | yes in principle: the definition was written minutes after SELF's trajectory was visible |
| Halfway transplant, mechanism arms | new measurements, new hurdles | same |
| Novelty rule v3; both implementations must accept a motif | stricter | the reason was a 150-case synthetic comparison |
| H3, a baseline tuned with the same task exposure | stricter | the reason was a fairness check of H, asked for by the owner |
| H2, P2, compounding and external replication required in the verdicts | stricter | the reason was a cost calculation and a logic review |
| Next-improver test (N8, N4, N0), required | new hurdle | proposed by the peer and asked for by the owner after the flattening was known. It adds a condition and removes none |
| Ablated genomes keep the nearest whole number of generations | either | the reason was the same fault as in H; no ablation has been scored |
| Training salt from a public random value | neutral | removes a freedom of the authors |
| Quarter rule, after the flattening after cycle 5 was known | **not changed**, although it now looks hard to pass | |
| "Later generation better than its parent" needs the smallest effect | stricter | contradiction found by the code-blind reader |
| Revocation, isolation, gate and file checks | governance only | asked for by the owner; seeds and results are not touched |
| Smallest effect 0.0035, 4% rule, alpha, 99% interval, families, strata, T, replicate rule | **not changed** after pilot 5 | fixed earlier |

What follows from it: P1 (SELF beats G0) was already likely to pass when the protocol was finished, because development gains rose clearly. **P1 is therefore weak evidence of surprise.** The tests that nothing seen so far predicts are SELF against FROZEN (P3), `TM-T0`, `TS-TM`, C − H2, P2 and transfer. The confirmatory training uses a new salt and the final families come from a later public random value, so none of the pilot numbers can re-enter as evidence.

An earlier version of `CRITERIA.md` said that the pilot ledgers "were not used for these changes". Nobody can prove that about their own thinking, so the sentence was replaced by this record.
