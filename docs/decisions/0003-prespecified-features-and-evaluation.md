# Decision 0003: prespecified feature set and evaluation plan for M1

Date: 2026-11-29. Status: accepted. Issues: #3, #4.

This record was committed before any feature was extracted from the pilot corpus and before any model was fitted. Everything in it is fixed for the M1 report. Anything done differently later is exploratory and must say so.

## Preprocessing
1. Decode the cached derivative to 8-bit RGB.
2. Resample to the working scale of 4 px/mm with a Lanczos filter, using the scale actually delivered for that image. Images below 4 px/mm are not used.
3. Discard a 3% margin on every side to keep panel edges, tacking margins and residual frame out of the patches.

## Patches
- Square patches of 128 px (32 mm), non-overlapping, on a grid centred in the cropped image.
- At most 32 patches per painting. When the grid has more, 32 are drawn without replacement using a generator seeded from the SHA-256 of the artwork ID, so the choice is reproducible and independent of run order.
- A painting with fewer than 4 patches is not evaluated.
The cap stops large paintings from contributing more than small ones.

## Feature set (44 values per patch)
Computed on CIELAB. Texture features use L scaled to 0..1.

| Family | Features | Count |
| --- | --- | --- |
| Texture: Gabor | Mean and standard deviation of response magnitude for 4 orientations (0, 45, 90, 135 degrees) at wavelengths of 4, 8 and 16 px (1, 2 and 4 mm) | 24 |
| Texture: local binary patterns | Histogram of rotation-invariant uniform patterns, 8 neighbours at radius 1 | 10 |
| Texture: gradients | Mean and standard deviation of gradient magnitude, mean structure-tensor coherence, entropy of the 8-bin magnitude-weighted orientation histogram | 4 |
| Colour | Mean and standard deviation of L, a and b | 6 |

## Painting-level representation
Mean and standard deviation of each patch feature across the painting's patches: 88 values. The painting is the unit from here on; patches are never split across folds.

## Model
Standardisation fitted on training folds, then multinomial logistic regression with L2 penalty and balanced class weights. The penalty strength C is chosen from 0.01, 0.1, 1 and 10 by inner grouped stratified cross-validation on balanced accuracy.

## Evaluation
- **Classes:** artists with at least 5 evaluable reference paintings.
- **Splits:** stratified 5-fold cross-validation grouped by `group_id`, nested 4-fold inside for C. Seed 0 for the primary analysis; seeds 1 to 4 reported as repeats.
- **Metrics:** balanced accuracy and macro F1 from out-of-fold predictions, with 95% intervals from 2000 painting-level bootstrap resamples stratified by artist; per-class recall; confusion matrix.
- **Permutation test:** artist labels permuted 200 times, full nested procedure rerun; the smallest reportable p-value is therefore 1/201.

## Prespecified comparisons
1. **Chance:** 1 / number of classes for balanced accuracy.
2. **Global colour baseline:** the same model on whole-image colour only (mean and standard deviation of L, a, b plus an 8-bin histogram per channel, 30 values).
3. **Texture only** and **colour only** subsets of the 88 values.
4. **Institution baseline:** the same features and model predicting the holding institution instead of the artist.
5. **Within-institution:** the artist task repeated on Rijksmuseum paintings alone, where institution cannot help.
6. **Cross-institution:** train on Rijksmuseum, test on National Gallery of Art, for artists present in both. With 15 test paintings this is reported descriptively, without an interval-based claim.

## Reading the results
The artist result is interpretable only to the extent that it exceeds the global colour baseline and survives within one institution. If the institution baseline is near perfect, pooled artist accuracy across institutions carries a source component of unknown size. No threshold is declared a pass here: M1 reports numbers; the pass or stop decision belongs to the M2 gate, whose thresholds are fixed at preregistration.

## Limits
The classes are small (5 to 18 paintings), so intervals will be wide. At 4 px/mm the features describe texture at 1 to 4 mm, not individual brush marks. Lanczos resampling and JPEG compression both shape fine texture and differ by source.

## Amendment 1 (2026-11-29): exact stratification
The first run of the evaluation reported `insufficient_data` for every artist analysis. The cause was the fold splitter, not the plan: scikit-learn's `StratifiedGroupKFold` stratifies only approximately and left some training folds with three paintings of a five-painting class, too few for the four inner folds. With exact stratification a class of five always has four paintings in training, which is what the plan assumed.

Change: folds are now built by `stratified_group_folds`, which deals each class's paintings round-robin across folds. Nothing else in this record changed: classes, features, model, metrics, seeds and comparisons are as written above.

What had been seen when this change was made: no artist cross-validation result of any kind (none had been computed). The two analyses that do not use outer folds over artists had run: the institution baseline, and the cross-institution test. The institution baseline also uses the splitter, so its figure in the final report may differ slightly from that first run.
