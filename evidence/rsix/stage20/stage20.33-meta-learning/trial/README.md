# Trial run of the second level (exploratory, development approver)
`run_rsix.py run --approver local-dev --engine meta --salt smoke2`, five generations, seeds and salts in the ledger. The program approved its own work.
A first attempt (salt `smoke`) crashed at generation 2: knowledge returned by the ledger has its keys sorted, and the code relied on their order.
After the fix a second attempt with the same salt was cut off by a two-minute limit in generation 2; its only finished generation is kept here.
The code of the run was not committed at the time. This commit holds it again; `verification/replay_meta.py` repeats all five generations and gives the
same policies and the same knowledge hashes, which shows that it is the same code.
Commands: `python3 -B verification/replay_meta.py evidence/rsix/stage20/stage20.33-meta-learning/trial/ledger.json.gz --salt smoke2`
