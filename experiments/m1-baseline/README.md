# M1 baseline: can handcrafted features tell the reference painters apart?

Status: computed on 2026-11-29 from code at commit `4631aab` (clean worktree), corpus `pilot-v1`. Every figure below is copied from [report.json](report.json); the plan it follows is [decision 0003](../../docs/decisions/0003-prespecified-features-and-evaluation.md), fixed before extraction.

This is a method check on painters other than Vermeer. It is not an attribution result, and it says nothing yet about the Vermeer case.

## Corpus
85 paintings with features (70 Rijksmuseum, 15 National Gallery of Art); one painting was too small for four patches. Eight artists have at least five paintings (84 paintings); Fabritius has one and is not evaluated.

## Results
Balanced accuracy from out-of-fold predictions, 95% interval from 2000 painting-level bootstrap resamples.

| Analysis | Paintings | Classes | Balanced accuracy | 95% interval | Chance |
| --- | --- | --- | --- | --- | --- |
| Artist, all 88 features | 84 | 8 | 0.358 | 0.261 to 0.457 | 0.125 |
| Artist, whole-image colour baseline | 84 | 8 | 0.259 | 0.173 to 0.355 | 0.125 |
| Artist, texture features only | 84 | 8 | 0.322 | 0.231 to 0.415 | 0.125 |
| Artist, colour features only | 84 | 8 | 0.299 | 0.205 to 0.395 | 0.125 |
| Institution, all 88 features | 85 | 2 | 0.655 | 0.519 to 0.783 | 0.500 |
| Artist, Rijksmuseum only | 62 | 6 | 0.499 | 0.386 to 0.620 | 0.167 |

- Permutation tests (200 permutations): p = 0.005 for both the pooled and the Rijksmuseum-only artist analyses, which is the smallest value 200 permutations can give. Mean balanced accuracy under permuted labels was 0.124 and 0.165.
- Across the five seeds the pooled artist result ranged from 0.336 to 0.374, and the Rijksmuseum-only result from 0.429 to 0.499 (the primary seed is the top of that range).
- Cross-institution, trained on Rijksmuseum and tested on 12 National Gallery of Art paintings by six artists: 8 correct. Too few to attach an interval.
- Per-artist recall is very uneven: in the pooled analysis de Hooch 0.67 and van Mieris 0.60, but Metsu 0.00 and Netscher 0.14.

## What this does and does not show
- **There is signal above chance.** The features separate these painters better than permuted labels do, including inside a single museum where the source cannot help.
- **It is weak.** Roughly one painting in three is assigned correctly across eight painters.
- **It is not shown to exceed colour.** The whole-image colour baseline reaches 0.259 and its interval overlaps the full model's. No paired comparison was prespecified, so no claim is made that texture adds anything.
- **The source is partly predictable.** The same features identify the holding institution at 0.655 against 0.5. That is far from perfect, but the two institutions are very unbalanced (70 against 15), so this estimate is itself uncertain.
- **Nothing here isolates a painter's hand.** These painters differ in subject (portraits, genre interiors, tavern scenes), palette, support and period. Features at 1 to 4 mm and colour statistics can pick up any of those. Separating hand from subject is the job of the M2 controls, not of this baseline.

## Reproduce
```
pip install -e ".[dev]"
python -m artist_hand.ingestion.pilot build
python -m artist_hand.features.extract --manifest datasets/pilot-v1/manifest.json --out data/features/pilot-v1.npz
python -m artist_hand.evaluation.m1 --features data/features/pilot-v1.npz \
    --manifest datasets/pilot-v1/manifest.json --out experiments/m1-baseline/report.json \
    --cache data/features/m1-permutations
```
`build` re-downloads the images listed in the committed survey and fails if a painting can no longer be retrieved; extraction refuses any image whose checksum differs from the manifest. The evaluation takes about ten minutes on one core and can be stopped and resumed with `--max-seconds`.

## Deviations from the plan
One, recorded as amendment 1 in decision 0003: the fold splitter was replaced with an exactly stratified one after the first run reported insufficient data for every artist analysis. No artist result had been seen at that point.
