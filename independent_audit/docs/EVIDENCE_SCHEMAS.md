# Evidence formats used by the kit (inferred from the files)

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**

These descriptions were written by reading the files. No formal published schema exists for them; that gap is recorded.

| File (pin) | One record = | Fields the kit uses |
|---|---|---|
| `experiments/stage_14/data/replay_rep0.jsonl`, `replay_reps1_7.jsonl` (stage14) | one generation of one lineage (arm, rep, g) | `arm`, `rep`, `g`, `retained`, `replay_hash_match`, `replay_oracle_runs`, `recorded_compute_runs`, `candidates[]`: `truth_gain`, `finalist`, `gate` (`retained`, `alpha_used`) |
| `experiments/stage_14/data/cf14/cf14_rows.jsonl` (stage14) | one counterfactual lineage | `variant`, `rep`, `compute_runs`, `gens[]`: `retained`, `confirm_gain` |
| `experiments/stage_13/evidence/main_1fe732d/RESULTS.json` (stage13) | whole run | `gate_calibration_raw.null[]` (`clustered_bonf_retain`), `cycles_phase_b` (`"ARM|rep"` → cycles with `successful`), `G1_gate_calibration`, `P1_primary`, `R1_repeatability`, `main_ledger_verification`, `meta.prereg_sha256` |
| `.../auth_ledger.jsonl` (stage13) | one ledger event | `seq`, `prev_hash`, `hash` = SHA-256 of canonical JSON (sorted keys, `,`/`:` separators, UTF-8) of the record without `hash`; genesis `LEDGER_GENESIS:` + SHA-256(canonical grant) |
| `.../grant_used.json` + `authority_pubkey.hex` (stage13) | grant | Ed25519 over canonical JSON of the grant without `signature`; `issuer_fpr` = first 16 hex of SHA-256(public key) |
| `.../lineages/<phase>/<arm>/<rep>/G<n>.json` (stage13) | checkpoint | `hash`, `prev_hash` |
| `CAIN_SECOND_ORDER_RSI_RESULTS.json` (hda1_stream_v2) | run | `raw_rows[]` (`arm`, `seed`, `final_all_solve_rate`, `pure_mech_gen4_solve`, `full_ops`, `false_positives`), `comparisons`, `verdict`, `prereg_sha256` |
| `CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json` (hda1_stream_v2) | prereg | `seeds`, `hypotheses.H_SO_PRIMARY` (`sesoi`, `max_full_ops_ratio`, `rule`) |
| `CAIN_COMPUTE_MATCHED_COMPARISONS.json` (hda1_stream_v2) | run | `development.seeds`, `confirmatory.seeds`, `confirmatory.raw_rows[]` (`name`, `seed`, `final_all_solve_rate`, `full_ops`), `confirmatory.comparisons` |

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**
