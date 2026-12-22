"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: interface contracts for the Stage 15 components that DO NOT EXIST YET (blocker X7).

Every function below is a stub that raises NotImplementedComponent. Nothing here is working functionality.
The contract tests in test_x7_contracts15.py were written first; they record each component as
NOT IMPLEMENTED until a real implementation passes them. A stub fails closed: any attempt to integrate it
stops the caller immediately, before any oracle run.

Each stub's docstring states: interface, invariants, and failure behaviour. Previous versions of search code
(experiments/stage_11..13/src) are not modified; new code goes in new files."""


class NotImplementedComponent(NotImplementedError):
    pass


def _stub(name):
    raise NotImplementedComponent(f"X7: component '{name}' is not implemented (contract only)")


def factor_a_proposals(rng_stream, incumbent, n_multi=12, steps=(2, 4)):
    """Factor A, exhaustion escape. After a retain, returns exactly n_multi multi-step candidates (2-4 operators each),
    drawn only from the dedicated A sub-stream. Invariants: deterministic given the stream; every candidate carries
    _op = "multi"; total proposals per generation unchanged (24). Failure: raises on stream exhaustion or count mismatch."""
    _stub("factor_a_proposals")


def factor_b_dedup(candidates, seen_signatures, signature_fn):
    """Factor B, behavioural deduplication. Returns (kept, rejected) where a candidate is rejected iff its behaviour
    signature was already evaluated in this lineage. Invariants: kept + rejected == candidates (as a multiset);
    rejected candidates consume zero oracle runs; refill keeps compute at 1,648 per generation (fill rule).
    Failure: raises if the fill rule cannot reach 1,648 runs."""
    _stub("factor_b_dedup")


def factor_c_gate(finalist_scores, incumbent_scores, reserve_runs=125, alpha=0.05):
    """Factor C, sequential gate with a reserve. Returns (retain: bool, runs_used: int). Invariants: runs_used <= reserve;
    the per-generation null-retain rate meets the pre-freeze calibration (X6). Failure: raises on any score vector
    length mismatch; never retains on missing data."""
    _stub("factor_c_gate")


def fill_rule(planned_runs, used_runs, target=1648):
    """Compute equalisation. Returns the extra runs to schedule so that every generation uses exactly `target` runs.
    Invariants: result >= 0; used + result == target. Failure: raises if used > target (integrity stop)."""
    _stub("fill_rule")


def build_libraries(pool_lineage_state, rng_stream):
    """Part II libraries V (validated), U (selection-matched unvalidated), S (scrambled), E (empty) from one pool lineage.
    Invariants: |V| == |U| == |S|; E empty; U passes the overlap rule against V (X13); S preserves arity and size.
    Failure: returns U-INFEASIBLE flag (never a silently smaller U)."""
    _stub("build_libraries")


def overlap_near_duplicate(prim_a, prim_b, lib):
    """Overlap rule used by build_libraries. Returns True iff prim_a and prim_b are near-duplicates under the signature
    the operator approves (X13). Invariants: symmetric; reflexive. Failure: raises on evaluation error (never False)."""
    _stub("overlap_near_duplicate")


def transplant(theta, recipient_seed_state):
    """Part III: inject process state theta into a fresh recipient. Invariants: only whitelisted meta tables are copied;
    incumbent, library and task data are never copied; generation-0 truth scores are identical across cells for the
    same donor (checked by the caller). Failure: raises on any non-whitelisted field."""
    _stub("transplant")


def derange_theta(theta, rng_stream):
    """T-scrambled control: a seeded derangement of each Beta table's keys (no key keeps its own counts).
    Invariants: multiset of pseudo-count pairs per table preserved; no fixed points. Failure: raises for tables of size 1."""
    _stub("derange_theta")


def yoked_replay(donor_ledger, rng_stream):
    """T-yoked control: replays the donor's credit events with outcomes permuted (equal exposure, credit decoupled).
    Invariants: same number of updates as the donor; byte-identical replay given the same stream. Failure: raises on
    ledger hash mismatch."""
    _stub("yoked_replay")


def theta_alpha(theta, alpha):
    """Dose arm: pseudo-counts a -> 1 + alpha (a - 1). Invariants: alpha = 0 gives the naive state exactly; alpha = 1
    gives theta exactly; monotone in alpha. Failure: raises for alpha outside [0, 1]."""
    _stub("theta_alpha")


def sealed_evaluation_adapter(custodian_endpoint, program, authorization):
    """Blind scoring on sealed domains through the custody mechanism (custody15.py). Returns aggregate results only.
    Invariants: no sealed item content crosses to the development side; every call ledgered. Failure: raises on any
    refusal; never falls back to unsealed data."""
    _stub("sealed_evaluation_adapter")


def analyse_part(rows, sap):
    """Confirmatory analysis: cluster bootstrap, IUT, TOST, Holm, the operator-chosen verdict rule (X4), missing-data
    rule (X15), multiplicity scope (X14). Invariants: deterministic given rows and seed; validated on synthetic
    fixtures with planted effects, nulls and missingness before freeze. Failure: returns INCOMPLETE, never a verdict,
    when integrity checks fail."""
    _stub("analyse_part")


COMPONENTS = ["factor_a_proposals", "factor_b_dedup", "factor_c_gate", "fill_rule", "build_libraries", "overlap_near_duplicate",
              "transplant", "derange_theta", "yoked_replay", "theta_alpha", "sealed_evaluation_adapter", "analyse_part"]
