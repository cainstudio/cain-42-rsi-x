# Verify CAIN-42 yourself (about 30 seconds)

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

```bash
git clone --depth 1 -b campaign-governed-rsi-stage17-independent-audit-2026-12-22 https://github.com/cainstudio/cain-42-rsi-x.git cain42-audit
sh cain42-audit/independent_audit/run_audit.sh
```

Requirements: Python 3.10 or later and git. No account, token or installs are needed.

The kit checks:
- the integrity and provenance of the published RSI evidence;
- that the published numbers can be recalculated from the raw data;
- that 15 deliberate forgeries are caught.

**A pass is not replication and does not show that any RSI claim is true.**

Read next:
- `independent_audit/AUDITOR_README.md`: what the kit checks;
- `independent_audit/docs/REPLICATE.md`: how to go further than verification;
- `independent_audit/docs/LATEST_AUDIT_REPORT.md`: the authors' own latest run.
