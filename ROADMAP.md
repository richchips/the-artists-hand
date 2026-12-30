# Development roadmap

## Public milestones

| Version | Scope | Status |
| --- | --- | --- |
| v0.1 | [Research foundation and participation](CHANGELOG.md) | Research foundation |
| v0.2 | [Independent validation](docs/decisions/0006-fresh-test-protocol.md) and a documented feasibility decision | Awaiting data and expert review |
| v0.3 | Read-only gallery, comparator and experiment pages | Planned after the feasibility decision |
| v0.4 | Exploratory feature atlas | Proposed, subject to validation |

The research stages below govern which work can proceed. A no-go decision can still lead to a public viewer of the pilot evidence. It keeps the Vermeer case closed.

## M0: Foundation
- Research protocol, data policy, build specification and repository governance. *(drafted)*
- Manifest record schema, challenge lock and physical-scale utility with tests and CI. *(first code)*
- Complete the [partial rights census](case_studies/vermeer/README.md) for every accepted Vermeer and challenge work.
- Shortlist of master-versus-studio analogue groups, with references, for art-historical review.

## M1: Real CPU vertical slice *(implemented; see experiments/m1-baseline)*
- Museum ingestion and cache against the manifest schema, with rights validation.
- Curated small pilot corpus of reference artists; no Vermeer works and no disputed images.
- Resampling to a common physical scale; deterministic handcrafted feature extraction for one prespecified feature set.
- Painting-level pooled baseline and grouped evaluation, leakage tests.
- CLI reproducible JSON report with actual sample counts and metrics.

## M2: Feasibility gate *(preparatory run done; see experiments/m2-cross-museum-followup)*
- Source-institution classifier, leave-one-institution-out, trivial baselines.
- [Fresh museum survey](docs/museums.md) and independent transfer test once all minimums are met.
- Analogue task on master-versus-studio groups.
- Written go / no-go decision for the Vermeer case against the stop rules in the protocol. A no-go is reported and published.

## M3: Static research viewer
Gallery, synchronised comparator on institutional IIIF, report pages and Research & Evidence, generated from real M1/M2 results. No backend and no uploads.

## M4: Vermeer challenge (only if M2 passes)
Freeze protocol, dataset and code at a tagged commit; preregister thresholds and decision language; unlock; examine held-out disputed works; report limitations and obtain expert review.

## M5: Advanced methods and interactive laboratory
Frozen visual encoders, feature ablations, open-set detection, explainability, Fingerprint Atlas, Investigation Studio, FastAPI job service. Exploratory unless separately validated.

## M6: Public release
Accessible web demo, model/dataset cards, reproducible experiments, contribution process and possible research publication.

Gate each milestone on scientific validity and actual reproducibility, not appearance.
