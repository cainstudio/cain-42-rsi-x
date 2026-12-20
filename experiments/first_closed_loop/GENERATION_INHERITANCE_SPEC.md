# Generation Inheritance Spec (Draft)

- Each generation G(n) has immutable snapshot: code hash, config hash, policy/mechanism, parent, candidate diff, eval results, decision, evidence manifest.
- Inheritance requires: prespecified gate pass, no regression beyond threshold, transfer/fresh-holdout evidence per prereg, auth record for state transition.
- Rejected candidates retained in record; never deleted.
- Rollback restores last verified generation snapshot.
- No autonomous promotion to public claim; status remains NOT ESTABLISHED until independent evidence.
