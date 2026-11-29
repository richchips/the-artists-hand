# Case 001: The Vermeer Question
Status: planned; no computational results. Proceeds only if the feasibility gate in the research protocol is passed.

## Challenge paintings
| Work | Institution | Accession |
| --- | --- | --- |
| The Glass of Wine | Gemäldegalerie, Staatliche Museen zu Berlin | 912C |
| The Love Letter | Rijksmuseum, Amsterdam | SK-A-1595 |
| Girl with a Flute (separate case) | National Gallery of Art, Washington | 1942.9.98 |

The machine-readable list is [challenge_works.json](challenge_works.json); the dataset loader refuses these works for any development purpose. Their treatment as challenge works is not an assertion that any specific attribution is correct or incorrect.

## How the question is framed
The recent argument about The Glass of Wine and The Love Letter proposes an origin in Vermeer's studio rather than a named rival painter. There is no body of securely attributed work by any Vermeer studio hand to compare against. The case therefore asks whether each challenge work is an outlier relative to accepted Vermeer paintings, judged against how much accepted paintings differ from one another. With roughly three dozen accepted works, that comparison is coarse, and the protocol states the limit explicitly.

Girl with a Flute is useful for a different reason: its holding institution now catalogues it as studio of Vermeer after technical study. It stays locked and is reported separately. It is one painting and cannot calibrate anything.

## Starting literature to verify before analysis
- https://jhna.org/articles/vermeer-in-dispute-the-authorship-of-the-glass-of-wine-and-the-love-letter/ (art-historical case for doubt)
- https://jhna.org/articles/vermeers-studio-and-the-girl-with-a-flute/ (technical study behind the National Gallery of Art's reattribution)
- https://www.nature.com/articles/s40494-021-00618-w (machine learning on surface topography)

Note on the third reference: it classifies patches of surface height data from profilometry, on a small set of paintings made for the experiment by art students. It motivates the idea that fine-scale structure carries information about a hand. It does not show that the same is recoverable from RGB photographs of seventeenth-century paintings, which is what this project has access to.

Still needed: counter-arguments and institutional statements supporting the traditional attributions, so that the literature record is not one-sided.

## Rights census
[rights_census.csv](rights_census.csv) has one row per accepted Vermeer painting and challenge work. It is empty apart from the three challenge works' identifiers. Fill each row from the holding institution's own page and record the retrieval date. The census is an M0 deliverable and decides whether the case is viable.

## Rules
Follow the draft research protocol. Do not download or inspect challenge images for model development. Record institutional attribution statements and competing arguments, not only evidence supporting a preferred conclusion.
