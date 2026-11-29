# Decision 0002: pilot corpus, attribution rule and working scale

Date: 2026-11-29. Status: accepted. Issue: #2.

## Sources
Two institutions, so that the source confound can be measured at all.
- **National Gallery of Art, Washington**: open data CSV tables (CC0), revision `343e6d65fc7d3e8f7ab6465af6e1a93ea30d8f38`; images from its IIIF service, used only when `openaccess = 1`.
- **Rijksmuseum, Amsterdam**: Search API and Linked Data resolver, retrieved 2026-11-29; images from its IIIF service, used only when the record carries a rights statement (all were Public Domain Mark 1.0).

## Corpus
Paintings by the nine reference artists in BUILD_SPEC.md. No work by, attributed to or associated with Vermeer may enter: the builder refuses any record whose attribution mentions Vermeer or whose accession number is in the challenge registry, and a test checks the committed manifest.

## Attribution rule
A work is a reference work only if the institution's attribution statement exactly equals a string listed in `configs/pilot_corpus.json`. Qualified statements ("attributed to", "studio of", "workshop", "follower of", "copy after") map to their qualifier and are excluded. Anything else is `unknown` and excluded, including joint attributions and the Rijksmuseum notes "(mentioned on object)" and "(signed by artist)". The last two may well be secure attributions; they are excluded because their meaning was not verified, and are candidates for review.

## Dimensions
Scale needs the size of what the image shows. Painted-surface dimensions are preferred; unframed support dimensions (NGA "overall", Rijksmuseum "drager", "doek", "doekmaat", "paneel", "koperplaat") are accepted; framed and outer dimensions never are. An image is trusted only if its aspect ratio matches the documented one within 3%. `shows_whole_painted_surface` is therefore inferred from that match, not observed.

## Working scale
Fixed from image metadata before any pixel was read: the largest of 2, 3, 4, 5, 6, 8 px/mm at which at least 90% of eligible paintings have native scale of at least 1.5 times that value. Result: **4 px/mm**. Derivatives are requested at 6 px/mm and downsampled locally to 4, so every image passes through one server-side and one local reduction and none is upsampled.

## Outcome
121 candidates surveyed; 86 reference paintings (71 Rijksmuseum, 15 NGA); 35 excluded and kept in the manifest with their reason.

| Reason for exclusion | Count |
| --- | --- |
| Attribution not an exact accepted statement | 18 |
| Image aspect ratio does not match documented dimensions | 7 |
| Native scale below 6 px/mm | 8 |
| Source capped the delivered size below 4 px/mm | 2 |

## Known limitations
- **Institution imbalance.** NGA contributes 15 paintings across eight artists, one to four each. Cross-institution validation will be weak; a third source is needed before the feasibility gate.
- **Server-side processing differs.** NGA caps the longest side at 4096 px, so its derivatives arrive between 4.7 and 5.9 px/mm rather than 6. JPEG compression also differs strongly between the two services. Both are source confounds that the institution baseline must expose.
- **4 px/mm is 0.25 mm per pixel.** That resolves texture and edge handling, not individual bristle marks.
- **Small classes.** Fabritius has one painting and cannot be evaluated; van Mieris and Metsu have five each.
- Images are cached under `data/images/` and are not committed. The manifest records each derivative's URL and SHA-256.
