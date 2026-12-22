# Campaign 3 Import/Compatibility Root Cause

## Reproduced
- `run_campaign3.py` failed: `ImportError: cannot import name 'invent_mechanisms_v2'` from `improver.invention_engine.invent`.
- After v2 added, failed: `AttributeError: 'AdaptiveSelector' object has no attribute 'merge_inherited'`.

## Root cause
- This branch's `run_campaign3.py` expects invention_engine v2 API (`invent_mechanisms_v2` with archive) and selector v2 API (`merge_inherited`/`to_dict`/`from_dict`) present in `/root/RSI-X` but missing from this repo copy.

## Fix (minimal)
- Added `invent_mechanisms_v2` (+ supporting mutation/crossover helpers) to `improver/invention_engine/invent.py`.
- Added `to_dict`/`from_dict`/`merge_inherited` to `improver/adaptive_selection/selector.py`.

## Verification
- Import passes.
- Authorized campaign3 run completed to `DONE campaign3` in disposable copy under dual guards after fix (new receipt required because prior crashed attempt consumed first receipt — fail-closed).
