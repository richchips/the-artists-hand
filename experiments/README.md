# Experiment guide

| Question | Plan | Results and commands | Machine-readable report |
| --- | --- | --- | --- |
| Can a model recognise painters in the pilot? | [0003](../docs/decisions/0003-prespecified-features-and-evaluation.md) | [M1 baseline](m1-baseline/README.md) | [JSON](m1-baseline/report.json) |
| Does it transfer between collections? | [0004](../docs/decisions/0004-third-institution-and-cross-museum-plan.md) | [Cross-museum evaluation](m2-cross-museum-followup/README.md) | [JSON](m2-cross-museum-followup/report.json) |
| Does standardising photographs help? | [0005](../docs/decisions/0005-photographic-controls.md) | [Photographic controls](m2-photographic-controls/README.md) | [JSON](m2-photographic-controls/report.json) |

## Follow one painting through the pipeline

```mermaid
flowchart LR
    A[Institutional record] --> B{Rights and scale}
    B -->|Pass| C[Local image and checksum]
    B -->|Fail| D[Recorded exclusion]
    C --> E[Physical scale and patches]
    E --> F[88 features per painting]
    F --> G[Grouped evaluation]
    G --> H[Report and uncertainty]
```

## What are the 88 features?

The baseline divides each painting into up to 32 square patches, each 32 mm across. Each patch produces 44 measurements.

| Measurement | Values per patch | What it describes |
| --- | ---: | --- |
| Gabor filters | 24 | Strength and variation of texture in four directions at three scales |
| Local binary patterns | 10 | Frequency of small neighbourhood patterns in light and dark areas |
| Gradients | 4 | Edge strength, consistency of direction and spread of orientations |
| CIELAB colour | 6 | Average and variation of lightness and two colour channels |

Taking the mean and standard deviation of each measurement across patches gives 88 values per painting. These describe appearance in a photograph. They cannot measure brush pressure, pigment composition or paint thickness. See the [feature definitions](../docs/decisions/0003-prespecified-features-and-evaluation.md) and [implementation](../artist_hand/features/handcrafted.py).

## How to read the scores

Standardisation and logistic regression are fitted inside training folds. Patches are pooled before evaluation. The held-out unit is a painting, with related records grouped. The class scores measure recognition among the available labels. They cannot measure authenticity.

## Verify without downloading images

After [setup](../README.md#try-it-locally), run from the repository root.

```sh
uv run --locked --extra dev python -m pytest tests/test_public_data.py -q
```

The checks recompute the manifest hash for each report, check census integrity and regenerate the tracker in memory. This verifies provenance and counts without retraining.

## Recompute a pilot result

Use a separate clean checkout. The original commands write to tracked manifest and report paths. Activate the locked environment with `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\Activate.ps1` on Windows. Skip any historical pip installation step when using the lock.

1. Choose the baseline or cross-museum report above. Review [image terms](../DATA_POLICY.md) first. Run its build command from the repository root. This requires network access and stores images under ignored `data/images/`.
2. Compare the rebuilt manifest with the committed version using `git diff -- datasets/`. Investigate any changed hash or selection before continuing. Never replace a missing image silently.
3. Run the extraction and evaluation commands in that report. For photographic controls first build pilot-v2 using the cross-museum instructions. Keep caches separate for each experiment.
4. Compare sample counts, seeds and metrics with the original JSON. Report discrepancies with the commit, platform and dependency versions. On Python 3.10–3.12 the lock matches the five scientific package versions in each report’s `provenance` block. The original runs used Python 3.10.12.

Do not run a build or analysis on fresh-v1. [Decision 0006](../docs/decisions/0006-fresh-test-protocol.md) requires the code and pilot features to be frozen before new images are fetched.
