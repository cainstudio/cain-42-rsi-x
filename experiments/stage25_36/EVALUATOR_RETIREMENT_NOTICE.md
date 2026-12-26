# Evaluator retirement notice

**`improver/evaluation_engine/evaluator.py`: `UNSAFE_FOR_CONFIRMATORY_USE`**

The file is unchanged and stays available, because historical results depend on it and several records store its hash. The machine-readable status is in `improver/evaluation_engine/EVALUATOR_STATUS.json`.

## Why

1. **Credit without evidence.** A candidate that observes nothing and names an arm still receives that arm's hidden quality.
2. **Labels within reach.** Candidate code runs in the same process as the answers. A candidate that passes the repository's own validator can read them and score perfectly with no observations.
3. **Failures rewarded.** A program that crashes is replaced by a random arm and still scored.

Scenarios A25 and A19 demonstrate the first two.

## What this means for earlier results

Results from this evaluator are development evidence only. A text search of stored inventions and generations found no candidate using the label leak. All 27 distinct candidate programs stored in the repository contain a call for observations. Neither search shows what each program actually did when it ran.

## What is still allowed

- Reproducing historical results.
- Generating tasks and running parameter strategies inside `independent_eval/`, which scores separately.

## Enforcement

`independent_eval/confirmatory_gate.py` refuses a proposal that scores with this file, including a copy under another name. No confirmatory runner exists yet, so nothing calls the gate automatically. A future one must.
