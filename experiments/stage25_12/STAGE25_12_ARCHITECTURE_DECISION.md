# STAGE25_12 Architecture Decision

Decision: **C — both boundaries are necessary** (smallest safe design).

- Op-level/runner authorization guard prevents direct in-process bypass (demonstrated).
- Governed launcher provides OS resource isolation for subprocess execution (demonstrated separately) but must be made mandatory for governed campaign runs.
- CLI wrapper alone is insufficient (direct function import bypasses wrapper). Function-level guard alone is insufficient for OS limits.

Next integration: make governed_run/launcher the canonical entry for campaign execution AND keep op-level guards inside protected functions.
