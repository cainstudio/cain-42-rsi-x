# Designs tried, at most three

Room in JOBS: first item that fits 0.656, most valuable 0.808, best of 60 random 0.890, long search 0.940 (optimum 1).

## Design 1, names `dev-A`, 20 pairs per family: no credible direction
PACK and JOBS together, 40 pairs, 95% intervals:
- learned minus empty **+0.0034 [-0.0059, +0.0126]**; learned minus shuffled +0.0086 [-0.0005, +0.0177]
- empty minus frozen +0.0002 [-0.0086, +0.0089]: learning inside one run did not help either
- the donor's solver with no knowledge was better than learned knowledge by 0.0144 [+0.0068, +0.0220]

Data: `dev-A.json`.

## Design 2: what was changed, written before its run
1. **Credit.** Design 1 credited a feature with the absolute difference, which on six tasks is mostly noise. Now it is the squared difference minus its own squared error: noise gives zero on average.
2. **Room.** After five batches all arms were close to the ceiling (PACK 0.957 of 0.970). The budget is now three batches, 324 task runs with 24 candidates, for every arm.
3. **Experience.** Donors now run 12 generations instead of 4, on 12 variants.

## Design 2, names `dev-B`, 40 pairs per family: no credible direction
PACK and JOBS together, 80 pairs, 95% intervals:
- learned minus empty **+0.0047 [-0.0057, +0.0150]**; learned minus shuffled **-0.0001 [-0.0105, +0.0102]**
- empty minus frozen -0.0015 [-0.0109, +0.0078]
- the donor's solver alone was better than learned knowledge by 0.0373 [+0.0280, +0.0466] on the donor's families, and worse on LINK, which donors never saw, by 0.0239 [0.0027, 0.0452]

Data: `dev-B.json`.

## No third design
What a lineage passes on usefully here is its solver, not its search knowledge. The one obvious third design, storing in which *direction* each feature helped, would hand over the donor's solver under another name and break the separation this stage is about. Design 2 is therefore final and runs once on `fresh-*` names. Written before that run.
