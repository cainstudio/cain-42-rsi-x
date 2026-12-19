#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT"
python3 experiments/so2_validated_confirmatory/run_so2.py \
  --episodes 72 \
  --screen-candidates 8 \
  --screen-episodes 3 \
  --discovery-budget 24 \
  --eval-budget 16 \
  --dev-per-domain 3 \
  --val-per-domain 6 \
  --val-seeds 3 \
  --out experiments/so2_validated_confirmatory/results_external_repro.json
