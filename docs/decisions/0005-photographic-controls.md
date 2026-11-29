# Decision 0005: photographic controls on pilot-v2

Date: 2026-11-29. Status: accepted.

Committed before any image was reprocessed and before any analysis in this record was run.

## Question
The cross-museum follow-up (experiments/m2-cross-museum-followup) found that the artist signal mostly fails to transfer between museums and that four non-pictorial values predict the museum well. Does anything transfer once the differences in photography and file handling that *can* be removed locally are removed?

## What is and is not controlled
The museums differ in resize history and JPEG compression. Those differences live mostly at fine scale. They cannot be undone, but they can be made smaller relative to the content, and the remaining dependence on format can be modelled out.

Not attempted here: re-fetching images through IIIF tiles to bypass the National Gallery of Art size cap. Under the harmonised pipeline below every image is reduced by at least a factor of two from what was delivered, which makes the cap immaterial; tile fetching would add many requests for no change in the result.

## Two controls
**H. Harmonised images.** Same corpus (pilot-v2), same cached files.
1. Resample each image to **2 px/mm** (Lanczos) instead of 4. Every image is then reduced by at least 2x from its delivered scale, which averages across the 8-pixel JPEG block structure and brings sources to a common effective resolution.
2. Encode the result as JPEG at quality 85 and decode it again, so that every image passes through one identical final codec stage.
3. 3% margin as before. Patches of **64 px**, which is the same 32 mm square as before. At most 32 and at least 4 patches per painting, chosen as in decision 0003.
4. The same 44 feature definitions. Their physical meaning shifts: the Gabor wavelengths of 4, 8 and 16 px are now 2, 4 and 8 mm.

**R. Residualisation.** Inside every training fold, each of the 88 features is regressed (ordinary least squares with intercept) on the four trivial values of decision 0004: log height, log width, delivered pixels per millimetre and JPEG bytes per delivered pixel. The model sees only the residuals. The regression is fitted on training paintings and applied to test paintings, so it sits inside the cross-validation like the scaler. This removes what is linearly explained by size and file format, including any real association between a painter and the sizes they worked at.

## Variants
| Label | Images | Residualised |
| --- | --- | --- |
| A | 4 px/mm (as in the follow-up; figures taken from its report) | no |
| A+R | 4 px/mm | yes |
| H | harmonised 2 px/mm | no |
| H+R | harmonised 2 px/mm | yes |

## Analyses, for each variant
Model, class threshold, folds, seeds and bootstrap settings as in decision 0003.
1. Artist from the 88 features, pooled.
2. Holding institution from the 88 features.
3. Leave one institution out, per institution and pooled, as in decision 0004.
4. Artist within the Rijksmuseum.
No permutation tests are run; the question is comparative and the intervals carry the uncertainty.

## How it will be read
Controls are working if institution accuracy (2) falls towards chance. The artist signal is credible across museums only if leave-one-institution-out accuracy (3) is clearly above chance when it does. Three outcomes are possible and all are reportable:
- institution falls and transfer rises: photography was masking a transferable signal;
- institution falls and transfer stays near chance: the pooled artist signal was largely photographic or specific to one museum's holdings;
- institution does not fall: these controls are insufficient and nothing can be concluded about transfer.
No threshold is set. Four variants on about a hundred paintings are a small exploratory family; differences between variants inside overlapping intervals will not be interpreted.

## Status
Exploratory follow-up, planned after seeing the two earlier reports on largely the same paintings.
