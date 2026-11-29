# Development roadmap

All milestones are planned, not completed.

## M0: Foundation
Research protocol, data policy, build specification and repository governance.

## M1: Real CPU vertical slice
- Dataset manifest schema, rights validation, museum ingestion and cache.
- Curated small pilot corpus; no disputed images in training.
- Deterministic multi-scale handcrafted feature extraction.
- Painting-level pooled baseline and grouped evaluation, leakage tests.
- CLI reproducible JSON report with actual sample counts and metrics.

## M2: Investigation application
FastAPI endpoints, gallery, synchronised comparator, real job results, report exports, tests and secure upload flow.

## M3: Advanced methods
Frozen visual encoders, feature ablations, open-set detection, confound tests, explainability and Fingerprint Atlas.

## M4: Vermeer challenge
Freeze protocol and dataset, validate on independent artists, examine held-out disputed works, report limitations and obtain expert review.

## M5: Public release
Accessible web demo, model/dataset cards, reproducible experiments, contribution process and possible research publication.

Gate each milestone on scientific validity and actual reproducibility, not appearance.
