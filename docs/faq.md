---
title: "CAIN-42 RSI-X FAQ and Glossary"
heading: "FAQ and glossary"
description: "Short answers about CAIN-42 RSI-X, covering AGI claims, certification, safety, how to run it and what RSI means, plus definitions of terms used on this site."
permalink: "/faq/"
---
# FAQ and glossary

## Is this AGI?

No. It is a small search system for synthetic choice problems. AGI is not established, and nothing here suggests that it is near.

## Has it achieved recursive self-improvement?

The software loop exists. Sustained recursive improvement as a scientific result is not established: most runs stop after one improvement.

## Is CAIN-42 certified?

Yes, for reproducibility and evidence integrity: certified by Grokbot, an external AI auditor, on December 24, 2026, for the seventh audit in a row. Library security and the overall release are not certified. The Stage 20 branches were not audited. [Details](evidence.md#external-audit).

## Does it train or change a language model?

No. It changes small search mechanisms and the settings of its own search policy.

## Can it act on its own without permission?

It cannot start itself: a person runs it. Once started, the published version approves its own candidates, so approval is not independent. See [governance](governed-ai-self-improvement.md).

## Is it safe to run?

Checking the evidence only reads files and runs the project's own scripts. Running the loop executes generated programs. Use a disposable machine or container, and read [execution security](execution-security.md) first.

## Can I use the code in my product?

There is no license file yet, so ask first.

## Does it use MCPGate or CAIN?

Not in this loop. They belong to the [intended design](architecture.md#intended-governance-chain).

## Glossary

| Term | Meaning here |
|---|---|
| **Mechanism** | The solver being improved: parameters or a small program |
| **Policy** | The settings that steer the search for better mechanisms |
| **Candidate** | A proposed new mechanism or policy |
| **Generation (G0, G1, …)** | One cycle of proposing, testing and adopting |
| **Adoption** | Making a candidate the starting point for the next generation |
| **First-order improvement** | The solver gets better |
| **Second-order improvement** | The process that finds improvements gets better |
| **Confirmation or holdout tasks** | Tasks not used during the search |
| **Sealed suite** | Test tasks kept for the final comparison |
| **Lineage** | One chain of generations from the same start |
| **Receipt** | A hashed record of one execution |
| **Ledger** | A database that records which authorizations and receipts were used |
| **Preregistration** | Publishing the plan and success rule before the experiment |
| **Replication** | An independent team obtaining the finding again |
| **Level E** | An internal milestone of the CAIN-42 program; not established |
