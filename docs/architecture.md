---
title: "RSI-X Architecture | How the CAIN-42 Improvement Loop Works"
heading: "RSI-X architecture"
description: "The CAIN-42 RSI-X architecture, component by component, with source files. Which parts are implemented, partial or not integrated, and the intended governance chain."
permalink: "/architecture/"
---
# RSI-X architecture

RSI-X is one Python process that starts a separate, restricted process whenever it runs a generated program. State is kept in JSON files and SQLite databases. There is no server.

<figure><svg viewBox="0 0 740 200" role="img" aria-labelledby="d1t"><title id="d1t">The improvement loop: a parent mechanism and policy, propose, authorize, run isolated, score, confirm on separate tasks, adopt or reject, record, and back to the parent</title><defs><marker id="d1a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z"/></marker></defs><rect class="ok" x="10" y="20" width="150" height="54" rx="8"/><text x="85.0" y="43" text-anchor="middle">Parent</text><text class="s" x="85.0" y="61" text-anchor="middle">mechanism + policy</text><rect class="ok" x="200" y="20" width="150" height="54" rx="8"/><text x="275.0" y="43" text-anchor="middle">Propose</text><text class="s" x="275.0" y="61" text-anchor="middle">change or invent</text><rect class="part" x="390" y="20" width="150" height="54" rx="8"/><text x="465.0" y="43" text-anchor="middle">Authorize</text><text class="s" x="465.0" y="61" text-anchor="middle">one-time approval</text><rect class="ok" x="580" y="20" width="150" height="54" rx="8"/><text x="655.0" y="43" text-anchor="middle">Run isolated</text><text class="s" x="655.0" y="61" text-anchor="middle">separate process</text><rect class="ok" x="580" y="130" width="150" height="54" rx="8"/><text x="655.0" y="153" text-anchor="middle">Score</text><text class="s" x="655.0" y="171" text-anchor="middle">development tasks</text><rect class="ok" x="390" y="130" width="150" height="54" rx="8"/><text x="465.0" y="153" text-anchor="middle">Confirm</text><text class="s" x="465.0" y="171" text-anchor="middle">separate tasks</text><rect class="part" x="200" y="130" width="150" height="54" rx="8"/><text x="275.0" y="153" text-anchor="middle">Adopt or reject</text><text class="s" x="275.0" y="171" text-anchor="middle">needs own approval</text><rect class="ok" x="10" y="130" width="150" height="54" rx="8"/><text x="85.0" y="153" text-anchor="middle">Record</text><text class="s" x="85.0" y="171" text-anchor="middle">files and hashes</text><path marker-end="url(#d1a)" d="M160 47H197"/><path marker-end="url(#d1a)" d="M350 47H387"/><path marker-end="url(#d1a)" d="M540 47H577"/><path marker-end="url(#d1a)" d="M655 74V127"/><path marker-end="url(#d1a)" d="M580 157H543"/><path marker-end="url(#d1a)" d="M390 157H353"/><path marker-end="url(#d1a)" d="M200 157H163"/><path marker-end="url(#d1a)" d="M85 130V77"/></svg><figcaption>The loop in the published code. Solid green: implemented. Solid amber: partial. Dashed gray: not connected. Amber here means that the approvals exist and are required, but in development the program approves itself.</figcaption></figure>

## One generation, step by step

[`run_generation`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/run_rsix.py) does the following:

1. **Load the parent.** The best mechanism and policy of the previous generation become the starting point.
2. **Create tasks.** One set for development and another, separate set for confirmation.
3. **Invent programs.** A few candidates are generated from human-written templates.
4. **Generate the rest.** The remaining budget goes to changed or combined versions of the best candidate so far. Kinds of change that helped before are chosen more often.
5. **Score on development tasks.** Generated programs pass a syntax filter, need a one-time approval, and run in the worker process, which never receives the true answers.
6. **Confirm and adopt.** The best candidate must beat its parent on the confirmation tasks. Its adoption then needs a second approval and verified receipts, and is stored in [one transaction](governed-ai-self-improvement.md#how-an-adoption-is-stored).
7. **Try to improve the policy**, from generation 2. Eight changed policies are compared by how much improvement they find, with equal budgets, and the winner is confirmed on separate episodes.
8. **Record.** Settings, all candidates, scores, parentage and hashes are written to `generations/G<n>/`.

"Discovery" is therefore steps 3 to 5. RSI-X does not look for problems on its own; people wrote the task families.

## Components and their state

| Component | Source | State |
|---|---|---|
| Candidate generation | [`generator.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/candidate_generation/generator.py), [`invent.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/invention_engine/invent.py) | Implemented |
| Evaluation | [`evaluator.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/evaluation_engine/evaluator.py) | Implemented |
| Selection | [`selector.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/adaptive_selection/selector.py) | Implemented |
| Policy change | [`self_modify.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/self_modification/self_modify.py) | Implemented |
| Isolated worker | [`sandbox.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/invention_engine/sandbox.py), [`worker.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/invention_engine/worker.py) | Implemented; Linux with bubblewrap for full isolation |
| Execution approval | [`authorization.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/governance/authorization.py) | Required on the normal run path; self-approved in development |
| Adoption approval | Same ledger | Required; self-approved in development |
| Receipts | [`security_profile.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/evaluation_engine/security_profile.py) | Implemented |
| Verification | [`offline_verifier.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/verification/offline_verifier.py), [`receipt_verifier.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/verification/receipt_verifier.py), [`ledger_verifier.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/verification/ledger_verifier.py) | Implemented, by the same project |

## Intended governance chain

The target is that no single part can propose, approve, run and grade a change.

<figure><svg viewBox="0 0 740 95" role="img" aria-labelledby="d2t"><title id="d2t">Intended chain: agent proposes, CAIN decides, MCPGate enforces, system executes, evidence remembers</title><defs><marker id="d2a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z"/></marker></defs><rect class="ok" x="8" y="20" width="130" height="54" rx="8"/><text x="73.0" y="43" text-anchor="middle">Agent proposes</text><text class="s" x="73.0" y="61" text-anchor="middle">RSI-X</text><rect class="no" x="156" y="20" width="130" height="54" rx="8"/><text x="221.0" y="43" text-anchor="middle">CAIN decides</text><text class="s" x="221.0" y="61" text-anchor="middle">not connected</text><rect class="no" x="304" y="20" width="130" height="54" rx="8"/><text x="369.0" y="43" text-anchor="middle">MCPGate enforces</text><text class="s" x="369.0" y="61" text-anchor="middle">not connected</text><rect class="ok" x="452" y="20" width="130" height="54" rx="8"/><text x="517.0" y="43" text-anchor="middle">System executes</text><text class="s" x="517.0" y="61" text-anchor="middle">RSI-X worker</text><rect class="part" x="600" y="20" width="130" height="54" rx="8"/><text x="665.0" y="43" text-anchor="middle">Evidence remembers</text><text class="s" x="665.0" y="61" text-anchor="middle">receipts, hashes</text><path marker-end="url(#d2a)" d="M138 47H153"/><path marker-end="url(#d2a)" d="M286 47H301"/><path marker-end="url(#d2a)" d="M434 47H449"/><path marker-end="url(#d2a)" d="M582 47H597"/></svg><figcaption>The intended separation of roles. Solid green: implemented. Solid amber: partial. Dashed gray: not connected.</figcaption></figure>

In the current code, one local process plays the first four roles. **CAIN, MCPGate and ClawX are not connected to it.** The local ledger stands in for them during development; it does not give the separation that the chain is meant to provide.

## Design choices worth knowing

- **Standard library only.** An auditor does not have to trust third-party packages. The price is slower statistics.
- **Fixed random seeds.** A rerun gives the same numbers. That makes checking easy, but repeating a run adds no new statistical evidence.
- **Files, not a service.** Every intermediate result can be opened and hashed.
