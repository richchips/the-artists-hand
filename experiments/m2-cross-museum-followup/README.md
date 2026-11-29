# Cross-museum follow-up: does the artist signal survive a change of museum?

Status: computed on 2026-11-29 from code at commit `2df77cb` (clean worktree), corpus `pilot-v2`. Every figure is copied from [report.json](report.json). The plan is [decision 0004](../../docs/decisions/0004-third-institution-and-cross-museum-plan.md), committed before the new images were processed.

This is a follow-up planned after the M1 results were seen, and 86 of its 106 paintings were in M1. It is not an independent confirmation, not an attribution result, and involves no Vermeer works.

## Corpus
105 paintings with features: 70 Rijksmuseum, 20 Metropolitan Museum of Art, 15 National Gallery of Art. Eight artists have at least five paintings (104 paintings).

## Results
Balanced accuracy from out-of-fold predictions on the primary seed, 95% interval from 2000 painting-level bootstrap resamples, and the range over five seeds.

| Analysis | Paintings | Classes | Balanced accuracy | 95% interval | Over 5 seeds | Chance |
| --- | --- | --- | --- | --- | --- | --- |
| Artist, all 88 features | 104 | 8 | 0.322 | 0.237 to 0.411 | 0.322 to 0.381 | 0.125 |
| Artist, whole-image colour baseline | 104 | 8 | 0.209 | 0.145 to 0.276 | 0.203 to 0.259 | 0.125 |
| Artist, texture features only | 104 | 8 | 0.356 | 0.267 to 0.444 | 0.281 to 0.369 | 0.125 |
| Artist, colour features only | 104 | 8 | 0.295 | 0.221 to 0.370 | 0.255 to 0.339 | 0.125 |
| **Artist, four trivial values** | 104 | 8 | 0.235 | 0.152 to 0.312 | 0.226 to 0.249 | 0.125 |
| Institution, all 88 features | 105 | 3 | 0.472 | 0.363 to 0.586 | 0.472 to 0.590 | 0.333 |
| **Institution, four trivial values** | 105 | 3 | 0.726 | 0.625 to 0.825 | 0.687 to 0.726 | 0.333 |

The four trivial values are log height, log width, delivered pixels per millimetre and JPEG bytes per pixel. They contain nothing about what is painted.

Permutation test for the pooled artist analysis: p = 0.005, the floor for 200 permutations (mean under permuted labels 0.132).

### Within one institution
| Institution | Paintings | Classes | Balanced accuracy | 95% interval | Chance |
| --- | --- | --- | --- | --- | --- |
| Rijksmuseum (identical to M1) | 62 | 6 | 0.499 | 0.386 to 0.620 | 0.167 |
| Metropolitan Museum of Art | 10 | 2 | 0.600 | 0.300 to 0.900 | 0.500 |
| National Gallery of Art | - | - | insufficient data | | |

### Leave one institution out
Each painting is predicted by a model trained only on the other two museums.

| Held out | Artists the model could choose from | Correct | Expected by chance |
| --- | --- | --- | --- |
| Metropolitan Museum of Art | 8 | 4 of 20 | 2.5 |
| National Gallery of Art | 7 | 5 of 13 | 1.9 |
| Rijksmuseum | 3 | 14 of 25 | 8.3 |

Pooled over the 58 held-out paintings: balanced accuracy 0.233 (0.156 to 0.314) across seven artists. The label set differs by held-out museum, so the nominal chance level of 0.143 is approximate.

The successes are concentrated: all four correct Met paintings are by ter Borch (4 of 5), and no Met painting by de Hooch, Dou, Maes, Metsu or Netscher was assigned correctly (0 of 15). With the Rijksmuseum held out, de Hooch was 5 of 5 and Maes 1 of 10.

## Reading
- **Inside the cross-validated pool there is still signal above chance**, about the same as M1.
- **It mostly does not survive a change of museum.** Pooled leave-one-institution-out accuracy is only a little above its approximate chance level, and for the Met it is 4 of 20.
- **Format alone explains a lot.** Four non-pictorial values identify the museum at 0.726 and the artist at 0.235; the latter's interval overlaps the full model's. Painters differ in the sizes they worked at, and museums differ in how they photograph and compress, so neither is surprising, but it means the 88 features have not been shown to carry more than format, colour and museum.
- **Texture features do not look worse than the full set**, and whole-image colour looks weakest, but all these intervals overlap and no paired comparison was prespecified.
- Under any reasonable threshold, the "trivial baselines" and "leave one institution out" rows of the feasibility gate would not pass on this evidence.

## What would have to change before the gate is worth running
1. **Remove the photographic differences that can be removed**: fetch every image at one scale by IIIF tiles where the server caps size, re-encode all images identically before feature extraction, and regress out or match on physical size.
2. **Subject-matched comparison**, using the institutions' own classifications, so that portraits are compared with portraits.
3. **More paintings per artist from more museums.** Eight artists across three museums leaves most cells with fewer than five paintings.
4. **Ask whether 4 px/mm is enough.** Many of these images hold 10 to 20 px/mm natively; a finer working scale on the subset that supports it is the obvious next feature experiment, and must be prespecified like this one.

## Reproduce
```
python -m artist_hand.ingestion.pilot build --config configs/pilot_corpus_v2.json
python -m artist_hand.features.extract --manifest datasets/pilot-v2/manifest.json --out data/features/pilot-v2.npz
python -m artist_hand.evaluation.followup --features data/features/pilot-v2.npz \
    --manifest datasets/pilot-v2/manifest.json \
    --out experiments/m2-cross-museum-followup/report.json --cache data/features/m2-permutations
```

## Deviations from the plan
None.
