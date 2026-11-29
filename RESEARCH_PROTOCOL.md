# Draft research protocol v0.2 (not preregistered)

Changes from v0.1 are summarised in [docs/decisions/0001-feasibility-and-scope.md](docs/decisions/0001-feasibility-and-scope.md).

## Questions
1. **Method question (primary).** Can a model separate artist-associated visual patterns from imaging, subject and period confounds when tested on independent paintings?
2. **Case question (secondary, gated).** Do the locked Vermeer challenge works fall inside or outside the distribution of accepted Vermeer paintings, relative to how accepted works compare with one another?

The case question is only asked if the method question and the feasibility gate below are passed. A failed gate is a publishable result.

## Framing of the Vermeer case
The live alternative to "painted by Vermeer" in the recent literature is "painted in Vermeer's studio by another hand", not "painted by de Hooch or Metsu". An unknown studio hand has no reference corpus and shares the master's room, props, materials and probably his direction. The case is therefore a **one-class / outlier problem** against the accepted corpus, not a multi-class classification among named contemporaries.

Consequences:
- The named contemporaries (de Hooch, ter Borch, Metsu, Maes, Steen, Dou, van Mieris, Netscher, Fabritius) validate that the method detects *hands* at all. They do not answer the case question.
- The accepted Vermeer corpus is roughly three dozen paintings. A leave-one-out reference distribution of about 30 works cannot support an empirical p-value much below 1/31 (about 0.03). No stronger statement may be made, however extreme a score looks.
- Similarity cannot distinguish "same alternative hand", "different alternative hands", "collaboration" or "atypical autograph work". These are listed as interpretations of an outlier result, not as hypotheses the method tests.

## Sampling
Curate attributed paintings with institutional provenance and documented inclusion/exclusion criteria before modelling. Record uncertainty, period, dimensions, medium, support, institution, imaging source, photograph date, restoration state and rights. Exclude uncertain, workshop and disputed works from primary reference training. Use larger corpora for development; reserve Vermeer challenge works until protocol and models are frozen. No claims of ground-truth authorship from catalogues alone.

**Period matching.** The challenge works are dated about a decade apart. Each is compared against (a) the full accepted corpus and (b) a period-matched subset fixed in advance from catalogue dates. Report both, and report the subset size.

**Rights census first.** Before any modelling, complete `case_studies/vermeer/rights_census.csv` for every accepted Vermeer and challenge work: institution, accession, best openly licensed image, pixel dimensions, physical dimensions, resulting pixels per millimetre and licence. The census decides whether the case is viable.

## Physical scale (mandatory)
Patches are only comparable at a common physical scale. For every image compute pixels per millimetre from documented painted-surface dimensions and resample to a fixed working scale before feature extraction.
- Images without trustworthy physical dimensions are excluded from scale-dependent features.
- Each feature family declares the minimum pixels per millimetre it needs. Images below it are excluded from that family rather than upsampled.
- Report the distribution of native pixels per millimetre by artist and by institution; a difference between groups is itself a confound.
- RGB photographs measure appearance. Published evidence that brush-scale signal identifies a hand comes from surface topography under controlled conditions, not from museum photographs of aged and restored paintings. Micro-scale RGB features are a hypothesis to test, not an assumption.

## Analysis unit and splits
The original painting is the independent unit. Group all copies of its digital image, crops, technical images and patches by stable artwork ID. Also group pendants, autograph replicas and known copies with their source painting. Audit duplicate hashes and perceptual duplicates. Use grouped outer folds and grouped nested inner folds for tuning; fit normalisation, feature selection, PCA and calibration inside training folds. Aggregate patch outputs at painting level using prespecified pooling; avoid letting larger paintings dominate. If data are too sparse to support meaningful validation, report that rather than extrapolate.

## Feasibility gate (before any case analysis)
Run on development data only, with challenge works locked.

| Check | Stop rule |
| --- | --- |
| **Source confound.** Predict holding institution from the same features, grouped by painting. | If institution is predicted about as well as artist (overlapping painting-level bootstrap intervals for balanced accuracy relative to chance), artist results are not interpretable. Stop or redesign. |
| **Leave-one-institution-out.** Train on all but one institution, test on the held-out one. | If artist performance collapses to near chance, stop. |
| **Trivial baselines.** Global colour histogram, image size, aspect ratio and JPEG statistics only. | If these match the full model, the model has learned photography, not painting. Stop. |
| **Analogue task.** Master versus studio or close-follower pairs with settled attributions (see below). | If accepted works by the master are not separated from studio works better than chance at painting level, the case question is not asked. |
| **Sample adequacy.** Rights census complete. | If fewer than a prespecified number of accepted Vermeers have usable images at working scale, the case is declared infeasible with current open data. |

Numerical thresholds for each row are fixed in the preregistration, before development results are seen.

## Analogue validation task
Method validation must mirror the case, not only the easier between-artist task. Assemble a development set of master-and-studio or master-and-follower groups where current scholarship is settled and open images exist. Candidates are to be proposed with literature references and reviewed by an art historian before use; none is selected yet. Held-out accepted works by the master should score as inliers and the studio works as outliers.

## Controls
Test simple colour/subject/source baselines, feature ablations, cross-museum and cross-image validation, held-out artist rejection, compression/resolution sensitivity, subject-matched regions and source-museum predictability. Document restoration, varnish, craquelure, ageing, medium, support and physical scale where known. Where several photographs of one painting exist (for example before and after treatment), report the score spread across them: it is a floor on measurement noise. Pretrained encoders may have memorised famous paintings; compare to handcrafted features and document overlap uncertainty.

## Feature set discipline
The build specification lists many candidate descriptors. With roughly 30 reference paintings, an open-ended search over them guarantees a spurious result. The confirmatory analysis uses one prespecified feature set and one prespecified model, chosen on development data that contain no Vermeer works. Everything else is labelled exploratory and reported in full.

## Metrics
Balanced accuracy, macro F1, per-class sensitivity/specificity, confusion matrix, open-set rejection and coverage versus error; AUROC and calibration only when appropriate. Bootstrap/permutation at painting level (respect grouping/strata), disclose sample sizes and uncertainty. Report all prespecified comparisons and distinguish exploratory from confirmatory analyses. Avoid arbitrary authenticity percentages. Freeze thresholds using development data; allow inconclusive or unknown.

## Vermeer challenge
Hold The Glass of Wine (Gemäldegalerie, Berlin, 912C), The Love Letter (Rijksmuseum, SK-A-1595) and Girl with a Flute (National Gallery of Art, Washington, 1942.9.98) outside reference training, tuning and calibration. The lock is enforced in code (`artist_hand.datasets.lock`) and in tests, not only by convention.

Confirmatory outputs, per challenge work:
1. Its rank among leave-one-out scores of accepted works (full corpus and period-matched subset), with the smallest attainable p-value stated alongside.
2. For the pair The Glass of Wine / The Love Letter, whether their mutual distance is unusual relative to all pairs of accepted works.

Decision language, fixed in advance:
- **Outlier**: more extreme than every accepted work in both reference sets.
- **Not distinguishable**: inside the accepted range in both.
- **Inconclusive**: anything else, or any failed robustness check.

"Outlier" means atypical on these features in these photographs. It is not evidence of another hand without independent technical and art-historical support. No test or outcome is yet registered or computed.

## Preregistration and unlock
Before the lock is opened: freeze protocol, dataset manifest and code at a tagged commit; register the plan (for example on OSF) with the commit hash, manifest hash, thresholds and decision language; record the registration URL in the repository. The unlock function requires that record.

## Reproducibility
Record Git commit, dependency versions, dataset manifest hash, model and feature configuration, seed, split IDs, run logs, predictions and analysis code. Publish negative findings and methodological changes. Seek independent art historian/conservation review before making consequential attribution claims.
