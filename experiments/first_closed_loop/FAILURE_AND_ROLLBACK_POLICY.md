# Failure and Rollback Policy (Draft)

- Any gate failure, auth failure, scope violation, regression, or anomaly => HALT_BLOCKED and log.
- Rollback target: last verified generation snapshot (hash-identified).
- No silent retry with altered parameters outside prereg.
- Preserve failed candidates/artifacts/logs.
- Emergency stop: operator or automatic on resource/permission breach.
