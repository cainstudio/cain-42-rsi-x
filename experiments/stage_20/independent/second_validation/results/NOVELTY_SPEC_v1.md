# Motif novelty rule, complete definition

A motif **counts as invention** only if (1) distance >= 3 and (2) behaviour < 0.95. (Causal ablations are a further, separate condition.)

**Seeds.** The ten slots m p w t r B n u sd ts, the constant, bonus = sqrt(div(log(t), add(p,1))), ucb = add(m, bonus), and the slots `sd` and `ts` written out: sqrt(div(mul(m,sub(1,m)),add(p,1))) and add(m, mul(sqrt(div(mul(m,sub(1,m)),add(p,3))), z)), z being a random draw.

**1. Distance.** Ordered tree edit distance, unit cost to insert, delete or relabel one node (deleting a node hands its children to its parent). All constants share one label. Minimum over every subtree of every seed.

**2. Behaviour.** For each of N >= 400 simulated decisions, rank all arms by the motif and by each seed (ucb, bonus, div(log t, add(p,1)), add(p,1), ten slots). Spearman with mid-ranks; values within 1e-12 are tied; both constant = 1, one constant = 0. Average over decisions, take the absolute value, then the maximum over seeds.
A decision: n ~ integer 10..80; B = round(n*U(0.2,4)) limited to 6..128; t ~ integer 1..B. Arm qualities: U(0,0.3) with probability 0.8, else U(0.45,1). t-1 earlier pulls: a uniformly random arm with probability 0.4, else the arm with the largest (w+1)/(p+2) + U(0,0.1); reward 1 with probability = quality. Slots as in SPEC.md with r = B-t+1; ts = clip(m + sqrt(m(1-m)/(p+3))*Normal(0,1)). Operators as in SPEC.md.

The random generator is not prescribed, so two implementations agree up to sampling error. A value within 0.01 of 0.95 must be reported as borderline.
