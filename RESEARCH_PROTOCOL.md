# Draft research protocol v0.1 (not preregistered)

## Question
Can a model distinguish artist-associated visual patterns from imaging, subject and period confounds when tested on independent paintings? Secondary question: how do locked disputed Vermeer works compare with reference distributions?

## Sampling
Curate attributed paintings with institutional provenance and documented inclusion/exclusion criteria before modelling. Record uncertainty, period, dimensions, medium, institution, imaging source and rights. Exclude uncertain, workshop and disputed works from primary reference training. Use larger corpora for development; reserve Vermeer challenge works until protocol and models are frozen. No claims of ground-truth authorship from catalogues alone.

## Analysis unit and splits
The original painting is the independent unit. Group all copies of its digital image, crops, technical images and patches by stable artwork ID. Audit duplicate hashes and perceptual duplicates. Use grouped outer folds and grouped nested inner folds for tuning; fit normalisation, feature selection, PCA and calibration inside training folds. Aggregate patch outputs at painting level using preregistered pooling; avoid letting larger paintings dominate. If data are too sparse to support meaningful validation, report that rather than extrapolate.

## Controls
Test simple colour/subject/source baselines, feature ablations, cross-museum and cross-image validation, held-out artist rejection, compression/resolution sensitivity, subject-matched regions and source-museum predictability. Document restoration, varnish, craquelure, ageing, medium and physical scale where known. Pretrained encoders may have memorised famous paintings; compare to handcrafted features and document overlap uncertainty.

## Metrics
Balanced accuracy, macro F1, per-class sensitivity/specificity, confusion matrix, open-set rejection and coverage versus error; AUROC and calibration only when appropriate. Bootstrap/permutation at painting level (respect grouping/strata), disclose sample sizes and uncertainty. Report all prespecified comparisons and distinguish exploratory from confirmatory analyses. Avoid arbitrary authenticity percentages. Freeze thresholds using development data; allow inconclusive or unknown.

## Vermeer challenge
Hold The Glass of Wine, The Love Letter and Girl with a Flute outside reference training, tuning and calibration. Compare against accepted reference works and contemporaries, using validated models only. Consider same/different alternative hands, one or both consistent with Vermeer, collaboration and insufficient evidence. Similarity alone cannot distinguish these hypotheses conclusively. No test or outcome is yet registered or computed.

## Reproducibility
Record Git commit, dependency versions, dataset manifest hash, model and feature configuration, seed, split IDs, run logs, predictions and analysis code. Publish negative findings and methodological changes. Seek independent art historian/conservation review before making consequential attribution claims.
