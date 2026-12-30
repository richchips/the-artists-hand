# The Artist's Hand

![Every artist leaves a trace.](docs/assets/mark.svg)

[![CI](https://github.com/richchips/the-artists-hand/actions/workflows/ci.yml/badge.svg)](https://github.com/richchips/the-artists-hand/actions/workflows/ci.yml)
[![Python 3.10 and 3.12 tested in CI](https://img.shields.io/badge/Python-3.10%20%7C%203.12-214a40)](pyproject.toml)
[![Apache 2.0](https://img.shields.io/badge/code-Apache%202.0-214a40)](LICENSE)
[![CC BY 4.0](https://img.shields.io/badge/docs-CC%20BY%204.0-214a40)](LICENSE-DOCS.md)

**Can we recognise the painter when the photograph comes from a different museum?**

The Artist's Hand is an open computational art history project. We compare colour and texture across Dutch paintings, then test how much the results depend on the size of the painting and the way it was photographed.

[Read the experiments](experiments/README.md) · [Explore the datasets](datasets/README.md) · [Help find paintings](docs/museums.md) · [Contribute](CONTRIBUTING.md) · [Discussions](https://github.com/richchips/the-artists-hand/discussions)

## What we found

Four measurements alone identified the museum with **72.6% balanced accuracy** across 105 paintings from three museums, against 33.3% by chance. The measurements were height, width, image resolution and JPEG bytes per pixel. None describes the subject of a painting.

| Can the model identify the painter? | Paintings | Balanced accuracy | 95% interval |
| --- | ---: | ---: | ---: |
| [Mixed museums, eight painters](experiments/m2-cross-museum-followup/README.md) | 104 | 32.2% | 23.7–41.1% |
| [Museum held out](experiments/m2-cross-museum-followup/README.md) | 58 | 23.3% | 15.6–31.4% |
| [Museum held out, standardised resolution and JPEG encoding](experiments/m2-photographic-controls/README.md) | 58 | 45.4% | 36.0–56.1% |

Balanced accuracy gives each painter equal weight. Chance is 12.5% for the mixed pool. The held-out comparisons have different candidate painters per museum, so 14.3% is only approximate. The last two rows reuse paintings. The apparent improvement is exploratory and needs an independent test.

## Help us find the next 24 paintings

Our [museum tracker](docs/museums.md) lists **16 of at least 40** candidates. One more work each by Pieter de Hooch, Jan Steen and Gerard ter Borch, plus two by Frans van Mieris, would bring five painters to four works each. We also need a third new museum and no museum can supply more than half.

[Suggest a museum record](https://github.com/richchips/the-artists-hand/issues/new?template=museum.yml) with its accession number, institutional link and retrieval date. Metadata only, please. No programming experience needed.

## Try it locally

With Git, Python 3.10 or 3.12 and [uv](https://docs.astral.sh/uv/), run these commands from a terminal.

```sh
git clone https://github.com/richchips/the-artists-hand.git
cd the-artists-hand
uv sync --locked --extra dev --python 3.12
uv run --locked --extra dev python -m scripts.museum_tracker
uv run --locked --extra dev python -m pytest -q
```

After setup, the tracker and tests run offline. The tracker reads the committed survey. Tests check the experiment manifests and challenge safeguards without downloading paintings. See [reproduction instructions](experiments/README.md) for the full pipeline.

## Where the research stands

**v0.1 research foundation.** The Python research tools, five museum adapters and three experiment reports are available. The [roadmap](ROADMAP.md) puts independent validation before a gallery or comparator.

[The Vermeer question](case_studies/vermeer/README.md) remains locked. The pilot contains no Vermeer paintings. The [feasibility checks](RESEARCH_PROTOCOL.md) include testing whether a method can distinguish a master from a workshop. No authentication service or attribution verdict is available.

## Project guide

- [Research protocol](RESEARCH_PROTOCOL.md) · [Design decisions](docs/decisions/) · [Build specification](BUILD_SPEC.md)
- [Data and image rights](DATA_POLICY.md) · [Conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md)
- [Changelog](CHANGELOG.md) · [Citation](CITATION.cff) · [Contributors](https://github.com/richchips/the-artists-hand/graphs/contributors)

Code is [Apache 2.0](LICENSE). Project documentation, schemas and original data descriptions are [CC BY 4.0](LICENSE-DOCS.md). Images and third-party metadata retain their source terms. Cite the commit used and credit the holding institutions.
