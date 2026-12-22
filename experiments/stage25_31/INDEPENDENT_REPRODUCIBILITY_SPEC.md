# Independent Reproducibility Spec

Package must include: exact commit, frozen prereg hash, env/deps, seeds, raw trial outputs, scoring script, offline verifier, reproduction commands, resource accounting.
Verifier must recompute primary metric from raw per-instance data without importing campaign verdict logic.
Clean-clone local reproduction != independent external replication.
