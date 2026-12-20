# Improvement Engine Spec (Draft)

Components: observer, weakness detector, hypothesis generator, candidate generator, experiment planner, evaluator, selector, inheritor, meta-improver.  
All decisions logged with inputs/outputs/hashes.  
Selection uses prespecified criteria only (no post-hoc threshold changes).  
Primary comparison: matched compute vs frozen baseline + random search + ablation.  
Second-order metric: downstream discovery yield on untouched tasks under equal budget.
