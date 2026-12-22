# External custodian requirements

**Status: NOT ESTABLISHED. No external custodian has been approached or appointed by this stage.**

## Who qualifies

A person or organisation that did not write the candidate generator, does not report to its authors, has no stake in a positive result, and administers its own hosts and keys. A second account, server or AI agent run by this project does not qualify.

## What the custodian must do

1. Create the confirmatory and transfer tasks on its own systems, preferably from sources this project did not write. At minimum it must generate the salts itself.
2. Run the custodian and witness on hosts where no project member has access. The witness should be run by a third party.
3. Publish the dataset roots before any candidate is registered.
4. Hold the scoring labels, and run or appoint the scorers.
5. Accept only grants whose signer it has checked outside this repository.
6. Publish refusals, interrupted sessions and negative results.
7. Release the data after the signed analysis.

## Handoff

1. The project sends a commit hash, evaluator code hash, scoring rules and candidate registry. It sends no data and no keys.
2. The custodian reviews the code, builds it on its own host and sends its public key through a separate channel.
3. The custodian seals the data, publishes the roots and signs the attestation.
4. A scientific reviewer who belongs to neither side checks the custodian's identity and independence.
5. Only then may a confirmatory preregistration cite the roots and be frozen.

**Still to build:** remote transport. The prototype speaks over local sockets and identifies peers by uid. A remote version needs mutually authenticated TLS or signed requests. `LIVE` mode is also switched off and needs its own authorized change.

## Evidence to supply

Put `attestation.json` and `custodian.pub` in `experiments/stage25_35/external_custody/`. The fields are listed in `independent_eval/external_custody.py`. Check with:

```bash
python3 -m independent_eval.external_custody
```

The best possible answer is `EVIDENCE_PRESENT_HUMAN_REVIEW_REQUIRED`. No program can tell who really holds a key.
