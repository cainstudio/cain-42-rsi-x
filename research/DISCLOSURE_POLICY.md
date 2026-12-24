# Release disclosure boundaries

| Class | Allowed | Prohibited |
|---|---|---|
| Public | Exact reviewed Git objects, sanitized tests, versioned schemas, aggregate negative findings and documented exclusions | Automatic publication merely because a file exists or a local check passed |
| Controlled | Unpublished original Stage 20 raw archives, worker logs and independently managed evaluator assets; access through the evidence custodian | Exposure through PR ancestry, public portal feed, audit logs, or synthetic substitutes presented as originals |
| Never public | Private keys, tokens, private personal data, unapproved engine source and sensitive infrastructure details | Including them to satisfy a completeness metric |

`verification/evidence_registry/build_snapshot.py` allows only pinned public objects. Existing public Git objects do not grant permission to add unpublished archives or expose hidden tasks. An omission that limits verification must be visible to the reader; any proposed public raw export requires disclosure review, stable schema, immutable source pins, and a negative-result/exclusion inventory. Withheld sources may not be marked publicly reproducible.
