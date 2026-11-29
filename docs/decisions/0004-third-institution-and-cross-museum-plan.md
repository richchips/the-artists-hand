# Decision 0004: third institution, corpus pilot-v2 and the cross-museum analysis plan

Date: 2026-11-29. Status: accepted.

This record was committed before any feature was extracted from the Metropolitan Museum images and before any analysis was run on pilot-v2.

## Why
The M1 baseline (experiments/m1-baseline) had only 15 paintings outside the Rijksmuseum, so it could not say whether the artist signal survives a change of museum. A third source is the cheapest way to make that question answerable.

## Source
**The Metropolitan Museum of Art, New York**, Collection API (`/v1.1/search`, object endpoint), European Paintings department, retrieved 2026-11-29. Only objects flagged `isPublicDomain` are used (Open Access, CC0). Requests are spaced at two per second; a faster first attempt was blocked by the museum's web firewall and was not retried at speed.

## Differences from the other two sources
The Met does not offer IIIF for these images, so there is no server-side resize.
- The published original is downloaded and reduced locally in one step, where the other sources get a server reduction and then a local one.
- A Met painting is kept if its native scale reaches the 4 px/mm working scale. (IIIF sources must hold 6 px/mm natively so that the requested derivative is never an upsample.) Met originals are small: 20 of 26 accepted paintings qualify, and some are reduced by a factor close to 1, so they keep more of the original's sharpness and compression noise than images from the other sources.
This is a source confound by construction. It is one reason the plan below includes trivial non-pictorial baselines.

## Corpus pilot-v2
- All pilot-v1 records carry over unchanged (same images, same checksums); pilot-v1 stays as published.
- Attribution rule, dimension rule and the Vermeer exclusion are those of decision 0002. Accepted Met statements are listed in `configs/pilot_corpus_v2.json`.
- The working scale stays fixed at 4 px/mm. The metadata rule of decision 0002 would give 3 px/mm on the enlarged survey; it is not re-applied, because features must stay comparable with M1. The survey records both values.
- Result: 148 candidates, 106 reference paintings (71 Rijksmuseum, 20 Met, 15 National Gallery of Art).

## Analysis plan for pilot-v2
Features, patches, model, class threshold (5 paintings), fold design, seeds, bootstrap and permutation settings are those of decision 0003, unchanged.

1. **Artist, pooled:** all 88 features, with permutation test; whole-image colour baseline; texture only; colour only.
2. **Institution:** the three-way holding institution predicted from the same 88 features.
3. **Trivial baselines:** artist and institution each predicted from four non-pictorial values: log height and log width in millimetres, delivered pixels per millimetre, and JPEG bytes per delivered pixel. If these do as well as the 88 features, the features have not been shown to carry anything beyond format and photography.
4. **Within institution:** the artist task inside each institution that can support it. (For the Rijksmuseum the paintings are identical to M1, so that figure is a rerun, not new evidence.)
5. **Leave one institution out:** for each institution in turn, train on the other two and predict its paintings, using the artists with at least five training paintings. Every painting is then predicted once by a model that never saw its museum. Reported per institution as counts, and pooled as balanced accuracy with a painting-level bootstrap interval. The penalty is chosen by inner cross-validation on the training institutions only.

## Status of this plan
It was written after the M1 results were seen, and 86 of the 106 paintings were in M1. It is therefore a prespecified *follow-up*, not an independent confirmation, and its pooled artist figure will be close to M1's by construction. The new information is in items 3 and 5. No pass threshold is set; thresholds belong to the M2 preregistration.

## Not done here
Subject-matched comparison (portraits with portraits, interiors with interiors) needs subject labels for every painting, taken from the institutions' own classification. That is the next step and is not attempted in this record.
