# Photographic controls: does anything transfer once format differences are reduced?

Status: computed on 2026-11-29 from code at commit `67001e1` (clean worktree), corpus `pilot-v2`. Every figure is copied from [report.json](report.json). The plan is [decision 0005](../../docs/decisions/0005-photographic-controls.md), committed before any image was reprocessed.

Exploratory. This is the third analysis of largely the same paintings, with four variants. It is not an attribution result and involves no Vermeer works.

## Variants
- **A**: images at 4 px/mm, as in the cross-museum follow-up (recomputed here; identical to that report).
- **H**: harmonised images: 2 px/mm, one uniform JPEG stage, same 32 mm patches.
- **+R**: each feature has the part linearly explained by size and file format removed, inside the training folds.

## Results
Balanced accuracy on the primary seed with its 95% bootstrap interval; mean over five seeds in brackets.

| Variant | Artist, pooled (chance 0.125) | Institution (chance 0.333) | Artist, Rijksmuseum only (chance 0.167) |
| --- | --- | --- | --- |
| A | 0.322, 0.237 to 0.411 (0.350) | 0.472, 0.363 to 0.586 (0.541) | 0.499, 0.386 to 0.620 (0.472) |
| A+R | 0.212, 0.138 to 0.290 (0.249) | 0.677, 0.567 to 0.785 (0.687) | 0.485, 0.363 to 0.606 (0.409) |
| H | 0.322, 0.237 to 0.411 (0.296) | 0.463, 0.348 to 0.579 (0.412) | 0.459, 0.334 to 0.586 (0.487) |
| H+R | 0.255, 0.185 to 0.334 (0.264) | 0.579, 0.465 to 0.695 (0.573) | 0.439, 0.313 to 0.567 (0.435) |

A and H show the same pooled artist figure to three decimals. That is a coincidence: both have 35 of 104 correct, but they disagree on 22 paintings.

### Leave one institution out
Each painting is predicted by a model that never saw its museum.

| Variant | Met | National Gallery of Art | Rijksmuseum | Total correct | Pooled balanced accuracy |
| --- | --- | --- | --- | --- | --- |
| A | 4 of 20 | 5 of 13 | 14 of 25 | 23 of 58 | 0.233, 0.156 to 0.314 |
| A+R | 4 of 20 | 5 of 13 | 13 of 25 | 22 of 58 | 0.241, 0.154 to 0.327 |
| H | 7 of 20 | 6 of 13 | 16 of 25 | 29 of 58 | 0.454, 0.360 to 0.561 |
| H+R | 4 of 20 | 6 of 13 | 14 of 25 | 24 of 58 | 0.236, 0.162 to 0.320 |

Expected by chance: about 2.5, 1.9 and 8.3 correct respectively.

## Reading, by the rules set in advance
Decision 0005 said the controls are working only if institution accuracy falls towards chance.

- **Residualisation did not work, and made things worse.** With it, the museum becomes *easier* to identify from the features (0.677 and 0.579 against 0.472 and 0.463), and pooled artist accuracy falls. Removing a linear fit on covariates that differ by museum can write the covariates into the residuals when the relationship is not the same in every museum. As specified, it is not a valid control and should not be reused.
- **Harmonisation did not clearly reduce museum predictability.** On the primary seed it is unchanged (0.463 against 0.472). Over five seeds the mean is lower (0.412 against 0.541), but inside overlapping intervals, which the plan said not to interpret.
- By the plan's own criterion the outcome is therefore the third one: **these controls are insufficient, and nothing can be concluded about transfer.**

## One observation worth following up
With harmonised images and no residualisation, cross-museum prediction is right for 29 of 58 paintings instead of 23, and for 7 of 20 Met paintings instead of 4, spread over five painters instead of one.

This should be read cautiously:
- The jump in balanced accuracy (0.233 to 0.454) overstates it. The pooled set contains painters with one or two paintings, and a single correct call on them moves that average a great deal. In raw terms the gain is six paintings.
- It is one of four exploratory variants on paintings already analysed twice, and it disappears when residualisation is added.
- It was not accompanied by a clear fall in museum predictability.

It is a hypothesis: *texture at 2 to 8 mm, measured after strong downsampling, transfers between museums better than texture at 1 to 4 mm.* It can only be tested on paintings that have not been used yet.

## What this means for the project
- The feasibility gate still would not pass.
- **Further variants on these 106 paintings should stop.** Each new attempt on the same data makes a chance finding more likely. The harmonised pipeline should be frozen as it is and tested once on a fresh set of paintings from museums not yet used.
- Subject-matched comparison remains untested and is independent of the above.

## Reproduce
```
python -m artist_hand.features.extract --manifest datasets/pilot-v2/manifest.json --out data/features/pilot-v2.npz
python -m artist_hand.features.extract --manifest datasets/pilot-v2/manifest.json \
    --out data/features/pilot-v2-harmonised.npz --scale 2 --patch-size 64 --reencode-quality 85
python -m artist_hand.evaluation.controls --manifest datasets/pilot-v2/manifest.json \
    --features data/features/pilot-v2.npz --harmonised data/features/pilot-v2-harmonised.npz \
    --out experiments/m2-photographic-controls/report.json --cache data/features/m2-controls
```

## Deviations from the plan
None.
