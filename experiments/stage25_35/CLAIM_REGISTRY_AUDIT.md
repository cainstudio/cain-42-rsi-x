# Claim registry audit

## Problems found at `30d7e0f`

1. Three evidence paths did not exist: `stage25_33/SESOI_JUSTIFICATION.md`, `stage25_33/POWER_AND_SAMPLE_SIZE.md` and `stage25_33/CAUSAL_INHERITANCE_AUDIT.md`. The documents are in `stage25_32/`, and the second has a different name.
2. The verifier did not notice, because it checked paths only for claims marked SUPPORTED or PASS. No claim had either status, so no evidence path was ever checked.
3. README checks looked for two phrases and did not compare the table with the registry.
4. The Stage 25.34 report lists custody, threat model, evaluator and claim-audit documents. Its commit contains only the report.

## Changes

- Paths corrected. No existing claim was promoted.
- Five claims added. Two of them record that independence is NOT ESTABLISHED.
- Every claim now has seven separate evidence levels, from ARCHITECTURE_SPECIFIED to EXTERNALLY_REPLICATED.

The verifier now refuses:

- a missing or empty evidence file, for any status;
- an implementation claim backed only by documents, or a tested claim without tests;
- adversarial results made with different source code;
- YES for a level whose scenarios include a PARTIAL;
- any claim to the three outside levels, or any status above PARTIAL;
- a change to a locked scientific status;
- a README row that disagrees with the registry or is missing from it.

`ClaimRegistryTamper` in `tests/independent_eval/test_unprivileged.py` edits a copy of the repository in nine ways and checks each refusal.

**Limit:** the verifier lives in the repository it checks. Someone who can edit both can defeat it, so reviewers should run a copy they have read.
