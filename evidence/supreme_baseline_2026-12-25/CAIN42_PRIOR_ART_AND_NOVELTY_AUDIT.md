# CAIN-42 Prior Art and Novelty Audit

**Version:** 0.1-DRAFT (preliminary planning artifact)  
**Date:** 2026-12-25  
**Status:** PRELIMINARY. Not exhaustive. No web literature search was executed in this session; no external citations are fabricated here.

## 1. Scope and honesty

This document defines the comparison method and initial hypothesis space for novelty assessment. It **does not** establish historical priority. A defensible novelty claim requires a systematic prior-art search (papers, patents, repos, standards, dates, artifacts) and evidence of first/unique combination.

## 2. Comparison axes (use exact capability combination)

Evaluate candidates on:

1. Cryptographic authorization of execution (signed, scoped, expiring).
2. Mandatory enforcement at execution boundary (default-deny).
3. Single-use/replay-resistant execution receipts.
4. Tamper-evident append-only evidence ledger with checkpoint/truncation detection.
5. Offline independent verification of receipts/evidence.
6. Explicit separation of propose/approve/execute/evaluate/adopt/witness roles.
7. Causal generational lineage for recursive improvement.
8. Preregistered scientific evaluation with negative-result preservation.
9. Public claim registry mapping claims to evidence and verification commands.
10. Bounded experimental RSI loop (not AGI claim).

## 3. Relevant prior-art domains to search (required)

- Recursive self-improvement / self-improving agents.
- Automated ML / AutoML / program synthesis / self-modifying code.
- Capability-based security / authorization tokens / least privilege.
- Secure execution / sandboxing / supply-chain attestations.
- Reproducible computational science / preregistration.
- Tamper-evident logs / transparency logs / Merkle/audit ledgers.
- Agent governance / tool authorization / policy enforcement.
- Multi-party approval / key management / witness cosigning.

## 4. Preliminary differentiation hypothesis (NOT A NOVELTY CLAIM)

CAIN-42's plausible contribution (to be tested) is not any single primitive, but a **governed RSI evidence package** combining: scoped cryptographic execution authorization + fail-closed execution gating + replay-resistant receipts/ledger + preregistered RSI evaluation + public negative-result preservation + claim registry. 

This hypothesis is **unverified**. Many components exist in prior systems (capability tokens, transparency logs, reproducibility manifests, AutoML/self-improvement loops). The novelty question is whether CAIN-42's exact integrated combination, enforcement model, and evidence protocol is previously demonstrated.

## 5. Required prior-art record format

For each relevant precedent:

| Field | Required content |
|---|---|
| Name / URL / DOI / repo | Exact identifier |
| Date | First public date |
| Authors/maintainers | Names/org |
| What was demonstrated | Concrete artifact/result |
| Governance mechanism | None / policy / crypto / human |
| Cryptographic properties | signatures, hashes, ledger, etc. |
| Execution enforcement | where/how |
| Independent verification | yes/no/how |
| Recursive improvement evidence | none/optimization/2nd-order/compounding |
| Similarities | exact |
| Differences | exact |
| Open questions | unresolved |

## 6. Initial known-adjacent systems (to investigate, not fully analyzed here)

- AutoGPT / agent-loop systems (self-improving agent claims; governance often weak) - investigate.
- DSPy / MIPRO / prompt optimization systems (optimization, not governed cryptographic RSI execution) - investigate.
- FunSearch / AlphaEvolve-style systems (evolutionary code improvement; different governance/evidence model) - investigate.
- OpenAI/DeepMind/Anthropic agent tool governance mechanisms (policy/tool auth; different scope) - investigate.
- Sigstore/Rekor/in-toto/SLSA (supply-chain provenance/attestations; not RSI loop) - investigate.
- Certificate Transparency / Trillian-style Merkle logs (tamper evidence; not RSI governance) - investigate.
- Macaroons/biscuits/capability tokens (scoped auth; not RSI lineage/eval) - investigate.

**Caution:** The above are domain pointers only. No similarity/difference claims are asserted as verified prior-art findings in this draft.

## 7. Novelty decision rule

May claim "new architecture/protocol/result" only when:
- systematic search documented,
- nearest precedents compared on all axes,
- exact delta stated,
- independent reviewer can audit the search,
- claim is narrowly scoped.

Otherwise use: "integration of existing techniques" / "unverified novelty claim".

## 8. Current novelty status

**UNVERIFIED.** No historical-first claim permitted.
