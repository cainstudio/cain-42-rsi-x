# Failure and Rollback Policy
On regression/gate failure/auth failure/budget exceed: halt, record, rollback to last verified generation, preserve artifacts. No silent recovery.
