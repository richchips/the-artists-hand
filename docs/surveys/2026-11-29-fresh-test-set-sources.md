# Survey: where could a fresh test set come from?

Date: 2026-11-29. Metadata only: no painting image was requested for this survey, and nothing here has been used in any analysis.

## Why
The photographic-controls experiment left one hypothesis worth testing: that the harmonised pipeline (2 px/mm, uniform re-encode) transfers between museums. It can only be tested on paintings not used so far, from museums not used so far. This survey asks which museums could supply them.

## Method
1. A census from Wikidata of paintings whose creator is one of the nine reference artists, by collection (`scripts/survey_wikidata.py`, output in `wikidata_census_2026-11-29.csv`). Qualified attributions are left out. Wikidata's collection property mixes present and former owners, so the counts are upper bounds. Wikidata was used to decide where to look, not as a source of attribution.
2. For museums with a public API reachable from this environment, a direct count of paintings with an unqualified attribution and an openly licensed image.
3. Each institution's own statement of image terms, where found.

## Findings

### Museums with an open licence and a working API
| Museum | Usable paintings | How counted | Image terms |
| --- | --- | --- | --- |
| Statens Museum for Kunst, Copenhagen | about 15 (5 Dou, 3 van Mieris, 2 de Hooch, 2 ter Borch, 1 each Metsu, Netscher, Steen) | SMK API: plain attribution, `public_domain`, IIIF image | Public Domain Mark in the API record |
| J. Paul Getty Museum, Los Angeles | up to 13 (3 Steen, 3 ter Borch, 2 each de Hooch, Maes, van Mieris, 1 Dou) | Wikidata only; not yet checked against the Getty API | CC0 Open Content; Linked Art API with IIIF (https://data.getty.edu/museum/collection/docs/) |
| Art Institute of Chicago | 5 (2 Netscher, 1 each Maes, Steen, ter Borch) | AIC API: plain attribution, `is_public_domain`, image present | CC0 |
| Cleveland Museum of Art | 4 (1 each de Hooch, Dou, Steen, ter Borch) | Cleveland Open Access API, `cc0` filter | CC0 |

Together: roughly 35 to 40 paintings, with no single museum above about 15. Metsu, Netscher and Maes would be thin (one to three each); van Mieris and Dou comparatively well covered.

### Large holdings that are not straightforwardly usable
| Museum | Paintings (Wikidata) | Obstacle |
| --- | --- | --- |
| Mauritshuis, The Hague | 54 | Its site offers high-resolution downloads "for non-commercial use" and refused automated requests from this environment (HTTP 403). An earlier release to Europeana was described as public domain. The terms need clarifying with the museum; no API. |
| Bavarian State Painting Collections, Munich | 61 | Images of public-domain works are offered under CC BY-SA 4.0 at 3000 px on the long edge. Usable in principle with attribution; no API found, so access would mean asking the museum or collecting by hand. |
| National Gallery, London | 50 | Images are offered for non-commercial use only. |
| Louvre; Dresden; Hermitage; Gemäldegalerie Berlin | 54; 55; 65; 51 | Terms not verified in this survey. Berlin publishes some images as Public Domain Mark and should be checked painting by painting. |
| The Leiden Collection | 82 | Private collection; terms not verified. |
| Amsterdam Museum; Museum Boijmans Van Beuningen; Nationalmuseum, Stockholm | 40; 35; 13 | Not checked here; worth a second pass. |

### Not reachable or key-gated from this environment
Harvard Art Museums and Europeana need an API key. Finna (Finnish museums) refused requests.

## What this means
- A fresh test set of **about 35 to 40 paintings from four museums** can be assembled now from open-licence APIs alone. With eight painters that is enough for one honest pass-or-fail test with a wide interval (roughly plus or minus 0.15 on balanced accuracy), not for fine comparisons.
- A test set large enough to be decisive needs the Mauritshuis or Munich holdings. Both hinge on a question only the museum can answer, so the practical route is to write to them: state the research purpose, ask for confirmation of terms and for bulk access to the listed paintings.
- Subject labels should be collected at the same time as the fresh set, so that the subject-matched comparison can be run on it once, too.

## Proposed next step
1. Verify the Getty count through its API (attribution wording, open image, dimensions).
2. Write a decision record that freezes the harmonised pipeline, the model trained on all of pilot-v2, the single analysis and what counts as a pass, **before** any fresh image is fetched.
3. Build the fresh corpus (SMK, Getty, Chicago, Cleveland) and run the test once.
4. In parallel, contact the Mauritshuis and the Bavarian State Painting Collections.

## Update, same day: what the adapters found
After this survey the sources were checked properly, still without fetching any painting image.

| Museum | Outcome |
| --- | --- |
| Statens Museum for Kunst | Adapter written. 47 candidates; **12 eligible**. Lost: 19 to qualified or joint attributions, 7 because the image does not match the documented size (probably framed or detail photographs), 7 because the open image is too small, 2 for a missing image or missing dimensions. |
| Cleveland Museum of Art | Adapter written. **4 eligible**, using the full-size files. |
| J. Paul Getty Museum | Not reachable. Object records can be read by identifier, but finding them needs the SPARQL endpoint, which returned "authorization token is wrong or missing". The public object pages do not expose the identifier. Needs a token from the Getty, or a list of identifiers. |
| Art Institute of Chicago | Metadata reachable; the image server answered with a browser challenge page. Not pursued, since getting past it would mean defeating bot protection. |

Total eligible now: **16 paintings from two museums**, against the roughly 35 to 40 estimated above. Decision 0006 sets the minimum for the one-off test at 40 from three museums, so the test is not run.

What would close the gap: Getty access (up to 13), Chicago images by another route (5), and above all the Mauritshuis or Munich holdings.
