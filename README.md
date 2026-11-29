# The Artist's Hand

*Every artist leaves a trace.*

An open-source computational art attribution laboratory. Investigating artistic authorship through multi-scale visual fingerprinting, machine-learning and reproducible science.

## Mission
Explore whether artists leave statistically distinguishable patterns in their work, and whether these patterns generalise to previously unseen paintings. This is an experimental research platform, not an authentication service.

Our first planned case study is the disputed attribution of Vermeer's *The Glass of Wine* and *The Love Letter*. We will develop and validate methods independently before examining these works.

## Project status
Milestone M1 is implemented: three museum adapters, a pilot corpus of 106 paintings by the comparison painters (no Vermeer works), a prespecified handcrafted feature set and a painting-level evaluation.

Results so far, all on painters other than Vermeer:
- [M1 baseline](experiments/m1-baseline/README.md): weak signal above chance, not shown to exceed a colour baseline.
- [Cross-museum follow-up](experiments/m2-cross-museum-followup/README.md): the signal mostly does not survive a change of museum, and image format alone predicts the museum well. On this evidence the feasibility gate would not pass.
- [Photographic controls](experiments/m2-photographic-controls/README.md): two attempts to remove format differences did not clearly work; one variant transferred better between museums and is recorded as a hypothesis to test on new paintings.

No validated model, attribution findings or working application are claimed.

The Vermeer case goes ahead only if a feasibility gate is passed (see the research protocol). If open data cannot support it, that will be reported as the result.

## Documentation
- [Build specification](BUILD_SPEC.md)
- [Research protocol](RESEARCH_PROTOCOL.md)
- [Data policy](DATA_POLICY.md)
- [Roadmap](ROADMAP.md)
- [Coding agent instructions](AGENTS.md)
- [Contributing](CONTRIBUTING.md)
- [Decision records](docs/decisions/)
- [Case 001: The Vermeer Question](case_studies/vermeer/README.md)

## Proposed application
First, a static research viewer: Gallery, synchronised deep-zoom Comparator, experiment reports and Research & Evidence pages, generated from real computed results. Later, once the method is validated: Investigation Studio, Fingerprint Atlas, Experiment Laboratory and Casebook on a FastAPI backend. Python computational core; React/TypeScript web interface. Analysing user-uploaded images is deliberately out of scope for now.

## Development
```
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Open science
Publish dataset manifests, code, configurations, independent painting-level evaluation, limitations and negative results. We distinguish image similarity from evidence of authorship, and neither constitutes a certificate of authenticity.

Software is Apache-2.0 ([LICENSE](LICENSE)). Documentation, protocols, manifests and schemas are CC BY 4.0 ([LICENSE-DOCS.md](LICENSE-DOCS.md)). Artwork imagery has separate rights.

## Getting involved
Art historians, conservators, statisticians, computer vision researchers and developers are welcome. Open an issue to discuss datasets, methodology or implementation.
