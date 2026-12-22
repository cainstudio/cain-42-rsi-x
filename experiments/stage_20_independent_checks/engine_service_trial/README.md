# Trial: engine as a separate service

**Stage 20 does not use this.** It is a trial for the open point "compute is audited, not prevented". The engine computes only against a signed, single-use compute receipt, up to the approved amount, and keeps its own hash-chained log.

15 of 15 checks as expected (`eng_*.json`).
* **Same numbers:** the ledger is byte-identical with and without the service, for the control arm (T=100) and for the first three batches of the lineage arms (T=1000).
* **Attacks refused:** no receipt; replayed, altered, forged or expired receipts; more work than approved, also with 12 threads at once; malformed work; receipt reuse after the service was killed. With a full disk the service ends.

**Not tested:** the connection to the campaign runner, running as an isolated systemd service, the final evaluation, a complete cycle with inheritance, full size. The `audit` function has not been run. The receipts in the test were signed by the test itself, not by the real governor.
**Limits:** root controls everything. The service's log is chained but not signed. A changed runner could bring its own engine. Results are tied to the ledger only by re-execution.
Tests, code and trial are by the same author; no one else has reviewed them. `probe_*.py` measured how approved amounts relate to engine work. To run the tests: a copy of `experiments/stage_20` at 59365a3 with `engine20.py` added.
