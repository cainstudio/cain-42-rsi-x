# Authorization Handoff Design (minimal)

- Parent issues signed receipt and stores in ledger (ISSUED).
- Governed launcher starts restricted child process with receipt/ledger/key/payload paths as args (no signing key embedded in receipt; key is operator-supplied trusted path outside repo).
- Child calls gateway.authorize_file(..., consume=True) which re-validates signature/binding/expiry/revocation and atomically consumes in shared ledger. Child cannot forge context without a valid signed receipt + trusted key + consumable ledger state.
- Child sets in-process auth context only after successful gateway consume.
- Single-use enforced by ledger atomic consume; replay fails closed.
