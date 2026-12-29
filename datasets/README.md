# Dataset guide

Each survey records candidates, including exclusions. A manifest records the build outcome and image hashes. Work at painting level and use the [challenge lock](../artist_hand/datasets/lock.py) when loading manifest records. The repository contains no collection of image files.

| Snapshot | Institutions | Selection and use |
| --- | --- | --- |
| [pilot-v1](pilot-v1/manifest.json) | Rijksmuseum, National Gallery of Art (Washington) | 86 reference paintings. 85 yielded enough patches, 84 entered the eight-painter baseline. |
| [pilot-v2](pilot-v2/manifest.json) | Same two plus the Metropolitan Museum of Art | 106 including the original 86. 105 yielded enough patches, 104 entered the eight-painter comparison. |
| [fresh-v1](fresh-v1/survey.json) | Statens Museum for Kunst, Cleveland Museum of Art | Metadata only. 51 candidates, 23 pass the initial filters and 16 also meet the native resolution rule. No experiment has run. |

## Reading a record

Start with the institution, accession, object URL and retrieval date. Compare the exact attribution to the [configuration](../configs/). Qualified, joint and uncertain attributions are excluded from reference training. Check the dimension basis, aspect ratio, image rights and delivered size separately. A plausible aspect ratio cannot rule out every frame or crop.

At a working scale of 4 px/mm, IIIF candidates need 6 native px/mm for the requested derivative. Direct originals need 4. Delivery can still fall short. No upsampling is permitted. See [the selection rules](../docs/decisions/0002-pilot-corpus-and-working-scale.md) and [Met extension](../docs/decisions/0004-third-institution-and-cross-museum-plan.md).

The pilot overrepresents the Rijksmuseum. Subject matter, support, restoration and photography may all affect similarity. These records cannot establish authorship. Different images or crops of the same painting must stay in the same partition.

## Adding evidence

Follow the [museum contribution guide](../CONTRIBUTING.md). Keep the [Vermeer inventory](../case_studies/vermeer/README.md) separate. Its challenge rows are metadata for assessing feasibility. Leads from aggregators require confirmation from the institution. Do not redistribute photographs or assume the repository licence covers museum records.
