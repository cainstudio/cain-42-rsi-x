# Known Bypasses (Stage 2)

1. **4F.14 env-ledger/key redirect (same privilege):** caller controlling process env can point trusted ledger/key paths to attacker-controlled resources; mutation succeeds. Demonstrated.
2. **Import-callable bypass on 4F.7A line:** guards absent. On 4F.6/4F.9 line main() guarded; but not all entrypoints.
3. **Unprotected state mutations:** generation artifact writes, evaluation result writes, inheritance, config changes have no op-level auth.
4. **No external key custody/approval:** trust root controllable by same-privilege actor.
5. **No holdout access gate.**
