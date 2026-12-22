# External replication: possible routes (draft, 2026-12-22). Nobody has been contacted. Nobody has agreed.

From one round of web searches; summaries, not full papers, were read. Check each before any contact.

| Route | Why it fits | Obstacle |
|---|---|---|
| ReScience C (resciencec.theoj.org) | peer-reviewed journal for computational replications, also failed ones; reviewers run the code; no author fee | authors cannot replicate their own or close collaborators' work: an unrelated team must submit |
| Machine Learning Reproducibility Challenge, via TMLR | established venue for replications | covers papers published at top ML venues; Stage 20 is unpublished. The 2026 window closed 30 September |
| Authors of LLaMEA (arXiv 2405.20132) | automatic design of search algorithms | must be willing; compute |
| Authors of arXiv 2407.10873 (Zhang et al.) | argue for stronger baselines and per-component tests in automated heuristic design; open benchmark | as above |
| Authors of the Darwin Goedel Machine (arXiv 2505.22954) | direct experience with self-improving agents and a no-self-improvement control | authors of competing prior work; useful critics, availability unknown |

Order that makes sense: publish the frozen package, write it up as a paper, then ask. A replicator needs a citable claim.

# Prior work that bears on any "first" claim
The Darwin Goedel Machine (Zhang, Hu, Lu, Lange, Clune; ICLR 2026) reports an agent that modifies its own code, tested empirically, and a gain over a baseline without self-improvement (SWE-bench 20.0% to 50.0%). It is earlier. A "first" claim would have to be narrower than "closed an RSI loop" and would need a full review. This search was not such a review.
