# Contributing to The Artist's Hand

Art historians, conservators, museum staff, statisticians and developers can all contribute. Read the [code of conduct](CODE_OF_CONDUCT.md). Use [Discussions](https://github.com/richchips/the-artists-hand/discussions) for questions and [issues](https://github.com/richchips/the-artists-hand/issues/new/choose) for specific proposals. Search existing threads before starting one.

## Bring a museum record

1. Check the [tracker](docs/museums.md) and [source survey](docs/surveys/2026-11-29-fresh-test-set-sources.md). Look for a work by one of the eight painters at a museum outside the pilot. Check for loans and duplicate accessions.
2. Use the holding institution’s catalogue. Copy the precise attribution, accession, object link, retrieval date and any stated dimensions, including units and whether they refer to the support or frame. Record image-specific rights and the source of that statement. Mark gaps unknown.
3. [Submit the record](https://github.com/richchips/the-artists-hand/issues/new?template=museum.yml). Send links and metadata only. Do not fetch fresh images, attach artwork, share credentials or publish private correspondence. Record restricted sources as leads pending rights review.

A maintainer checks the institutional evidence, duplication, rights and scale against [the data policy](DATA_POLICY.md). An issue alone cannot add an eligible painting. Keep fresh-test records separate from the [Vermeer census](case_studies/vermeer/README.md).

## Pick a first task

- **Catalogue research** — trace one Stockholm lead to its institutional page and document the measurements or missing evidence.
- **Art history** — suggest a master and workshop comparison group with settled attributions, citations and counterarguments for expert review.
- **Statistics** — check one reported confidence interval against its JSON and explain the sample exclusions.
- **Python** — propose an adapter for a new museum with synthetic, offline tests for rights, uncertain makers and framed dimensions.

## Make a change

Discuss major changes first. Fork the repository, create a short-lived branch and keep each pull request focused. Use Python 3.10 or 3.12. Run the commands below from the root of your clone, substituting 3.10 if needed. CI uses uv 0.14.0 and the committed lock.

```sh
python -m pip install uv==0.14.0
uv sync --locked --extra dev --python 3.12
uv run --locked --extra dev ruff check .
uv run --locked --extra dev python -m pytest -q
```

For a dependency change, explain why it is needed, update `pyproject.toml`, run `uv lock` and review the lock diff. For a manifest model change regenerate with `uv run --locked --extra dev python scripts/export_schema.py`. Regenerate the [tracker](docs/museums.md) after an approved survey change.

Use UK English, type hints and deterministic seeds. Document the actual commands and outcomes, including any failures. Keep generated caches, credentials, personal data and museum imagery out of Git. Only submit material you can license under the [software](LICENSE) or [documentation](LICENSE-DOCS.md) terms.

## Research review

Changes to the protocol, challenge lock or manifest record require a [decision record](docs/decisions/). Explain the hypothesis, controls, unit of analysis, thresholds and possible confounds before running an experiment. Separate exploratory findings from prespecified tests. Preserve negative results and the [challenge lock](artist_hand/datasets/lock.py). Follow the [research protocol](RESEARCH_PROTOCOL.md) and [repository instructions](AGENTS.md).

Maintainers check provenance, limits on interpretation, tests, reproducibility and rights. Resolve review comments before merging. Request subject expertise for contested attributions. Credit non-code contributors by their preferred public name with consent. See the [review guide](docs/maintainers.md).
