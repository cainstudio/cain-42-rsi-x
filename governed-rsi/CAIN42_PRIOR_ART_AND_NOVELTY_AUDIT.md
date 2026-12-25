# Prior art and novelty

25 December 2026. Web, arXiv, GitHub and patent searches in English, done by an AI assistant in one day. Not a legal opinion, and not a complete search.

## Result
**A claim to be first cannot be defended today.** Two reasons:

1. **Every building block existed before.** Signed single-use approvals, fail-closed checks, hash-chained receipts, gated self-improvement and lineage authorization were all published by others in 2025 and 2026.
2. **CAIN-42 has not shown the full combination itself.** The loop that improved (Stage 20.33) used an older approval system. The stricter gate (Stage 20.36.2) has only run tests, has no approver key, and leaves two frozen engine copies unchecked.

We did not find one public system that shows the whole combination below. **Not finding one is not proof that none exists.**

> A system that improves in measured experiments, whose own engine refuses to generate, evaluate or adopt without a signed single-use approval bound to commit, code, protocol and work limit, and whose receipts an outsider can check without the engine.

## Closest earlier work
"Read" says how closely we looked: full text, abstract, or project page. We ran none of this code.

| Work | Date | What it shows | Missing or not verified, against the combination above | Compared with CAIN-42 | Read |
|---|---|---|---|---|---|
| [Authorization for Self-Modifying AI Agent Populations](https://arxiv.org/abs/2610.00347), Zhu and Wang | 29 Sep 2026 | Formal rules for authority across replacement, forking and rollback of self-modifying agents; ledger, crash cuts, trace checker; 32 decisions around descendants of two self-improving systems | States that it does not implement public-key signatures; no improvement experiment of its own | **Ahead of us** on formal theory of lineage. We have signatures and a verifier | full text, searched |
| [Armil](https://arxiv.org/abs/2612.11567), Yi and others | 7 Dec 2026 | An optimizer improves the software it runs on over 11 promoted versions, each only after a separate check; certificate hash covers code, configuration, weights and hardware | We found no signed, single-use approval before execution | **Ahead of us** on real recursive improvement and on covering the environment | full text, searched |
| [SEA](https://arxiv.org/abs/2607.00871), Sengupta | 1 Jul 2026 | Each self-change passes a statistical gate that emits a certificate against a fixed error budget; tested on SWE-bench tasks | We found no signed approval by a person or key | **Ahead of us** on statistics of adoption | full text, searched |
| [L3M](https://arxiv.org/abs/2610.19591), Eisenach and others | 14 Oct 2026 | Agents extend their own tools inside machine-checked permission rules; state in Git; approval tied to a content hash | No signed single-use approvals or outside receipts found | **Ahead of us** on proofs about the running code | full text, searched |
| [Audited Skill-Graph Self-Improvement](https://arxiv.org/abs/2512.23760), Huang and Huang | 28 Dec 2025 | Improvements promoted only after replay and contract checks, with audit log and runnable reference | Signatures not mentioned in the abstract | Earlier than our work | abstract |
| [Darwin Gödel Machine](https://arxiv.org/abs/2505.22954), Zhang and others | 29 May 2025 | Agents rewrite their own code; SWE-bench 20% to 50%; archive of descendants; sandbox and human oversight | No cryptographic approval mentioned | **Far ahead of us** on improvement | abstract |
| [Execution-Bound Authorization](https://arxiv.org/abs/2612.00103), Akarma and others | 30 Nov 2026 | Single-use permit for the hash of one exact call; signed, hash-chained receipts; proofs under stated assumptions | For agents' tool calls, not for improvement | Same core idea as our approval, with proofs we do not have | abstract |
| [Last-Point, Single-Use Execution Authorization](https://www.tdcommons.org/dpubs_series/12819/), Das | 5 Nov 2026; cites patent filings from April 2026 | Single-use token bound to an action's digest, atomic consumption, fail-closed; tests for replay, rollback and crash | General AI actions, not improvement loops | Very close to our gate | abstract |
| [US 12,640,933 B1](https://patents.google.com/patent/US12640933B1/en), Gate Of Remembrance LLC | priority 3 Feb 2026, granted 26 May 2026 | Claims a fail-closed gate with signed, time-limited permits bound to an action's digest; the description includes self-modification operations | No improvement experiment | **Overlaps in subject. See the note below** | claims, and description searched |
| [US 2026/0332424 A1](https://patents.google.com/patent/US20260332424A1/en), Quiet Signal Technologies LLC | published 22 Oct 2026 | Control plane and cryptographic authentication of AI processes | Application, not a grant we could confirm | Related | in part |
| [Microsoft Agent Governance Toolkit, ADR 0030](https://github.com/microsoft/agent-governance-toolkit/blob/main/docs/adr/0030-action-bound-approval-protocol.md) | 11 Jun 2026 | Accepted design for approvals bound to one action, checked again before execution, fail-closed | For agent actions; we did not check the implementation | Same principle, much wider use | design document, in part |
| [self-improving-agent-gate](https://github.com/Yoh5/self-improving-agent-gate) | repository from 4 Dec 2026 | Self-changes pass a separate gate; rules frozen before measuring; hash-chained log; named human approval for changes to the base | No signature mentioned | Closest small open project; also publishes negative results | project page |
| [self-improvement-gate](https://github.com/KiwiMaddog2020/self-improvement-gate) | repository from 13 Jun 2026 | A change to the gate is judged by the old gate; fail-closed ratings; human approval list | Signatures not mentioned | Good rule for protecting the gate itself | project page |
| [AuthProof](https://github.com/Commonguy25/authproof-sdk) | repository from 5 Apr 2026 | Signed delegation receipts with program hash, expiry and revocation | Says itself that it cannot stop an operator who does not call it | Same limit as ours | project page |
| [Receipts for self-improving agents](https://github.com/NousResearch/hermes-agent/issues/11692) | 17 Apr 2026 | Proposal: a signed receipt for every self-made skill, chained to its parent | Proposal, not an implementation | The idea predates ours | text |

Also relevant: [in-toto and SLSA](https://slsa.dev/attestation-model) for signed build steps, [Atlas](https://arxiv.org/abs/2502.19567) for machine-learning pipelines, [Auditing Harness Tampering](https://arxiv.org/abs/2609.00069) on self-improving agents that damage their own controls, and a [survey of trustworthy recursive self-improvement](https://arxiv.org/abs/2610.35193).

## Capability by capability
| Capability | Shown earlier by others? | CAIN-42 |
|---|---|---|
| Signed authorization of AI operations | yes | in tests |
| Default-deny execution | yes | in part: two frozen copies have no check |
| Bound to an exact commit | content hashes: yes; exactly a commit for an improvement campaign: not found | in tests |
| Frozen protocol and file list | frozen rules: yes; both inside one signed approval: not found | in tests |
| Single use | yes | in tests |
| Separate approver and witness | designs: yes | **no**, same machine |
| Workers check for themselves | not found for improvement campaigns | in tests |
| Receipts an outsider can check | yes | verifier public, no outside user |
| Tamper-evident history | yes | in tests |
| Gated adoption | yes, several | Stage 20.33 |
| Causal inheritance | reported by others; we did not judge their evidence | **not shown** |
| Recursive improvement under enforced governance | in part: Armil, SEA | **not shown** |

## What may be said
**Claim A, demonstrated.** "On a public research branch, CAIN-42 implements signed, single-use approvals bound to repository, commit, files, protocol and work limit, with crash-safe records and a standalone receipt verifier. 115 attack tests pass. Known gaps are published." Supported, **only with the last sentence**.

**Claim B, contribution.** "FIRME AI is developing a specified approach to fail-closed cryptographic governance of recursive AI improvement." Supported. The draft is in this folder.

**Claim C, priority.** "FIRME AI is the first to demonstrate this combination." **NOT ESTABLISHED. Do not publish.** It would need the combination shown in one real run, separate people for approver and witness, an outside security review, an outside replication, and a professional search.

A narrower contribution may turn out to be new: one signed approval that covers commit, complete file list, frozen protocol, ledger state and work limit for a whole improvement campaign, checked again inside every worker. That is a hypothesis.

## Note on patents
At least one granted US patent covers closely related ground. Whether any claim applies to CAIN-42 is a legal question that this document does not answer. **A patent attorney should look at it before commercial use.**
