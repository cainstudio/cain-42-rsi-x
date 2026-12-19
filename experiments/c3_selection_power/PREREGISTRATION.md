# C3 Selection/Power Preregistration (RSI-X)

Date: 2026-12-19
Branch: research/audit-and-c2plus
Status: preregistered before confirmatory run (dev calibration allowed first)

## Question
Does holdout-aware inner selection reduce false acceptance / improve realized validation gain, and is the second-order signal measurable with adequate power?

## Primary outcomes
- C3a (selection): realized validation gain of accepted mechanism (validation suite, independent seeds/tasks) by inner_selection mode (`dev`, `two_stage`, `holdout`) under equal candidate budget.
- C3b (second-order pilot): delta in policy discovery yield (selected policy vs frozen G0) with random-policy and no-change controls; report 95% CI.

## Controls
- Equal discovery/eval budget across modes.
- Frozen G0 baseline policy.
- Random-policy mutation control.
- No-change control (identity mutation).
- Independent validation suite disjoint by salt from dev/hold.

## Decision rules
- No RSI claim upgrade.
- "Supported" only if preregistered confirmatory CI excludes 0 with adequate N; otherwise INCONCLUSIVE.
- Negative/neutral results retained.

## Deviations
Any deviation logged in `DEVIATIONS.md`.
