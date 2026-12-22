# Scientific RSI-X Transition Plan (separate from governance)

## Objective
Test second-order RSI: does an improved improver produce measurably better future improvers under equal compute/matched opportunities?

## Required next experiment (preregistered before confirmatory run)
- Use frozen PREREG_DIAGNOSTIC_V2 as diagnostic baseline only; create new immutable prereg for confirmatory second-order test.
- Conditions: G0 frozen improver vs G1 candidate improver vs RANDOM matched modifications vs NO-INHERITANCE control.
- Equal compute, equal task exposure, independent seeds, untouched holdouts, independent scoring.
- Primary endpoint: discovery/improvement yield delta (predefined SESOI), with uncertainty + multiplicity correction.
- Causal ablation: remove inherited mechanism and measure delta.
- Preserve negative results; no tuning on exposed holdouts.

## Boundary
Solver improvement != improver improvement != causal inheritance != repeated recursion != Stage 42.
AGI/RSI closure/external replication remain NOT ESTABLISHED until qualifying evidence exists.
