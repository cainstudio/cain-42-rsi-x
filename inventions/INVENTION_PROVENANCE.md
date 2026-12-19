# Invention Provenance

This document records how "inventions" in RSI-X were produced and what is / is not claimed.

## Scope (important)
- **Human-authored**: grammar templates (`improver/invention_engine/invent.py`), AST safety validator, sandbox probe, task/evaluator code, acceptance rule, experiment design.
- **Machine-authored (autonomous within harness)**: template selection, parameter sampling, code instantiation, candidate evaluation, adoption/rejection decision.
- **Not claimed**: novel algorithm discovery beyond the grammar; open-ended invention; human-free research.

## Definition used
An "invention candidate" is a Python program synthesized from a grammar template with machine-chosen parameters that passes AST validation and a sandbox probe. It is "validated/adopted" only if it improves over the incumbent on the preregistered holdout/selection rule.

## Evidence
- Machine-readable provenance: `inventions/INVENTION_PROVENANCE.json`
- Candidate source: `inventions/candidates/`
- Adopted/validated source: `inventions/validated/`
- Per-generation invention artifacts: `generations/G*/invented/`
- Selection/acceptance logs: `generations/G*/candidates.json`

## Rejected/failed inventions
Candidates that failed validation or were not selected remain recorded in generation candidate logs (and only validated candidates are promoted). See `results/failures/known_failures.json`.
