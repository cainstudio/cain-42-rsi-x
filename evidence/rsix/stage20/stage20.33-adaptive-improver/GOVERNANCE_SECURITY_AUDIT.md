# Governance and security review

An internal review by the project itself, not an outside audit and not a security certification.

## Weaknesses found and fixed
| Weakness | Fix |
|---|---|
| Restoring an older ledger allowed a fresh exam unless the user had kept the newest hash by hand | An outside witness keeps the history; an older, cut, forked or replaced ledger is refused |
| The approver could sign again and again to get fresh exams, with no trace outside | The witness numbers every exam before it is drawn. The bar rises with each one, also after a crash |
| The approver alone determined the exam's seed | Seed = approver's signature combined with the witness's draw |
| Two copies of a ledger could adopt different candidates for one parent | One certificate per parent, unless the first proposal was rejected |
| Search knowledge was adopted without any check of its content | It must keep its kind, format, limits and generation count; the replay checks the rest |
| The offline verifier did not notice changes in repeated columns of an adoption record | Compared with the proposal |
| An impossible exam number made the verifier crash instead of reporting | Reported as malformed |
| Nothing prevented confidential files from entering an evidence folder | Classes and an automatic check |

The two verifier errors were found while writing the attacks in this folder.

## Results
47 tests cover all 32 cases that were asked for, and nine more: [matrix](ADVERSARIAL_TEST_MATRIX.json), [measured results](ADVERSARIAL_TEST_RESULTS.json). No earlier test was removed or weakened.

## Still open
1. No approver, witness or auditor outside this machine has taken part.
2. A new ledger under a new name starts its exam count again. The witness's log shows it; nothing forbids it.
3. The witness is optional in development, and for the older engines also in production.
4. Work that was interrupted before its receipt stays "unknown". Exactly-once execution is not claimed.
5. The older engines `legacy` and `race` can still adopt a worse candidate (Stage 20.32). They were kept as they are.
6. If a witness entry is made and the program then crashes, that candidate has used up its exam.
