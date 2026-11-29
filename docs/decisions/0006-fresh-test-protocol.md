# Decision 0006: protocol for the one-off test on fresh paintings

Date: 2026-11-29. Status: accepted as a protocol; **the test has not been run** and no fresh image has been fetched.

## Hypothesis
A model built on the harmonised pipeline and trained on pilot-v2 identifies the painter of paintings from museums it has never seen better than chance.

## Frozen pipeline
- Images: resampled to 2 px/mm, one JPEG stage at quality 85, 3% margin, 64 px patches, at most 32 and at least 4 per painting (decision 0005, variant H, no residualisation).
- Features: the 88 values of decision 0003.
- Model: standardisation and L2 logistic regression with balanced class weights, trained on every pilot-v2 painting by the eight artists with at least five paintings. The penalty is chosen by 4-fold grouped cross-validation on pilot-v2 with seed 0.
- The code is tagged and the pilot-v2 features file hash recorded before the fresh images are fetched. Nothing is refitted or tuned afterwards.

## Fresh corpus
Built by the rules of decisions 0002 and 0004 (exact accepted attribution statements, unframed dimensions, aspect check, open licence, 4 px/mm delivered) from institutions that appear in no earlier corpus. Its manifest is frozen before feature extraction.

## Minimum size: the test is not run below this
- at least **40** test paintings by the eight trained artists;
- from at least **three** institutions, none supplying more than half;
- at least **five** artists with four or more paintings each.

Reason: a fresh set can be used once. With 16 paintings, a test at the 5% level would detect a true accuracy of 0.35 only 31% to 71% of the time, depending on whether chance is taken as 0.2 or 0.125; with 40 paintings, 69% to 94%. Spending the only unused paintings on a test that would probably be inconclusive either way is worse than waiting.

## Primary analysis
Balanced accuracy over the artists present in the test set. Significance by permuting the test labels 10,000 times against the fixed predictions (seed 0), one-sided. **Pass: p below 0.05.** A 95% interval from 2000 painting-level bootstrap resamples is reported alongside.

## Reported whatever the outcome
Number correct overall, by institution and by artist; the confusion matrix; the same test for the 4 px/mm pipeline of decision 0003 (comparison only); the same test for a model that sees only the four trivial values of decision 0004. If the trivial-values model also passes, a pass by the main model is not evidence of anything beyond format and size.

## What a result would mean
- Pass, trivial model fails: first evidence that the signal crosses museums. The feasibility gate's transfer row can then be preregistered with a threshold.
- Fail: the pooled artist signal seen so far does not generalise in this form. The Vermeer case stays closed and the approach needs rethinking before more data are collected.
The result does not bear on any Vermeer attribution either way.

## Current position
The metadata survey for `fresh-v1` (`datasets/fresh-v1/survey.json`) finds **16** eligible paintings: 12 from Statens Museum for Kunst and 4 from the Cleveland Museum of Art, by five artists. That is below every one of the three minimums. The test waits for more sources.
