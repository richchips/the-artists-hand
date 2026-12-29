# Data and image rights

Use official open museum datasets and verify permission for each digital image. Public-domain status of an artwork does not by itself establish permission to redistribute its photograph.

## Manifest requirements
Stable artwork ID, artist as catalogued, attribution status, role in the study (reference, development, challenge or excluded), title, date range, medium, support, painted-surface dimensions in millimetres, institution/accession ID, object URL, image URL, rights statement/licence URL, credit line, retrieval date, modality, pixel dimensions, SHA-256, duplicate group, inclusion decision and dataset version. Record corrections and provenance.

Also record, where the source states it:
- **Photograph date and restoration state.** A painting photographed before and after treatment is two different measurements of one artwork. Keep both under the same artwork ID and say which is which.
- **Whether dimensions refer to the painted surface, the support or the frame.** Prefer painted-surface dimensions. The pilot accepts documented unframed support dimensions as a proxy under [decision 0002](docs/decisions/0002-pilot-corpus-and-working-scale.md). Record the basis and exclude frames.

The record is defined in `artist_hand/datasets/manifest.py`; `schemas/artwork_record.schema.json` is generated from it. Pixels per millimetre is derived, not entered by hand.

## Sources to evaluate
- Rijksmuseum data services (search, linked-data resolver, OAI-PMH, IIIF): https://data.rijksmuseum.nl/docs/ . The older key-based REST API is deprecated; do not build on it.
- National Gallery of Art open data: https://github.com/NationalGalleryOfArt/opendata
- Art Institute of Chicago API: https://api.artic.edu/docs/
- The Met open access: https://www.metmuseum.org/about-the-met/policies-and-documents/open-access
- Staatliche Museen zu Berlin terms of use: https://www.smb.museum/en/open-science/use/ (holds The Glass of Wine; licences vary per image)
- Wikimedia Commons: https://commons.wikimedia.org/ (check the uploader's stated source and licence for each file; prefer institutional donations)

Other holders of accepted Vermeer paintings must be assessed individually in the rights census; several do not publish openly licensed high-resolution images.

## Rights census
`case_studies/vermeer/rights_census.csv` is a partial inventory intended to cover every painting needed for the founding case with its best openly licensed image and resulting scale. Complete and review it before any Vermeer modelling, and it is the evidence for the "sample adequacy" row of the feasibility gate. Rows are filled from the institutions' own pages, with the retrieval date; do not fill them from memory.

## Display without redistribution
Where an institution serves IIIF, the web viewer requests tiles from that institution directly. The project then stores only the manifest record and derived features.

## Rules
Verify terms before use. Keep licensed images out of Git unless redistribution is expressly permitted. Do not commit API keys, private uploads or caches. Store data locally with deletion options. Publish manifests and derived features only when permitted. Document takedown/correction requests through repository issues without exposing private data.

## Licences
Software is Apache-2.0 ([LICENSE](LICENSE)). Documentation, protocols, manifests and schemas written for this project are CC BY 4.0 ([LICENSE-DOCS.md](LICENSE-DOCS.md)). Artwork imagery keeps the rights stated by its source and is covered by neither.
