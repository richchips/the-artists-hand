# The Artist's Hand: master build specification

## Mission and scope
Build a local-first, open-source scientific web application for computational art attribution, workshop participation, stylistic similarity, copies and technique over time. Investigate whether multi-scale visual patterns generalise across paintings. Do not conflate visual appearance with behavioural identity or definitive authentication.

Research comes first. The application exists to show real, reproducible results; it is built only as far as the evidence reaches. See [RESEARCH_PROTOCOL.md](RESEARCH_PROTOCOL.md) for the feasibility gate that decides whether the founding case proceeds.

## Founding case
Investigate The Glass of Wine and The Love Letter, traditionally attributed to Vermeer, without favouring any outcome. Girl with a Flute is an additional locked challenge case.

The case is framed as an outlier question against the accepted Vermeer corpus, because the alternative discussed in the literature is an unidentified studio hand with no reference corpus of its own. Reference artists (Pieter de Hooch, Gerard ter Borch, Gabriel Metsu, Nicolaes Maes, Jan Steen, Gerrit Dou, Frans van Mieris, Caspar Netscher and Carel Fabritius) are used to validate that the method detects hands at all, together with a master-versus-studio analogue task. Validate on larger independent corpora first. An outlier result admits several readings (another hand, collaboration, atypical autograph work, condition or photography) which the method cannot separate.

## Computational architecture
All features are computed at a common physical scale (pixels per millimetre) derived from documented dimensions. Each feature family declares the minimum scale it needs; images below it are excluded from that family, never upsampled.

- Micro: Gabor and wavelet filters, structure tensors, gradients, LBP, co-occurrence matrices, Fourier descriptors and stroke-like orientation/curvature proxies. Whether museum RGB photographs resolve brush-scale structure is an open question to be tested, not assumed.
- Meso: multi-scale overlapping patches, local colour/tonal transitions, edge treatment, texture and comparable subject regions.
- Macro: composition, light distribution, perspective, colour, geometry and subject placement; allow exclusion to test subject confounds.
- Technical imaging: distinct optional modalities for IR reflectography, X-ray, XRF, hyperspectral, microscopy and 3D topography. Never infer missing physical measurements from RGB.
- Baselines: pooled handcrafted features, nearest neighbours, regularised logistic regression, SVM, shrinkage covariance distances, one-class SVM and Isolation Forest where data permit. Always include trivial baselines (global colour, image size, compression statistics) and a source-institution classifier as confound checks.
- Advanced: frozen DINOv2 embeddings, contrastive/Siamese learning, multiple-instance learning, hierarchical Bayesian modelling and open-set recognition, only after independent validation. Check pretrained memorisation risk.
- Version each artist reference distribution; expose within/between-artist variation, feature families and uncertainty.
- Explainability: region similarity and anomaly maps, orientation maps, nearest patches, feature contributions, colour distributions and embedding projections. Do not interpret local anomaly as proof of another hand.

The list above is a menu, not a plan. The first release implements one small prespecified feature set and one baseline model. Additions are exploratory until validated.

## Application
Built in two stages.

### Stage 1: static research viewer (first release)
A read-only site generated from genuinely computed results. No backend, no uploads, no accounts.
1. Gallery: search/filter artwork records, provenance, rights, dimensions, source, attribution status, imaging availability and dataset membership.
2. Comparator: OpenSeadragon synchronised deep zoom and pan, region selection, overlays, adjustable opacity and patch comparisons. Images are loaded directly from the holding institutions' IIIF servers wherever they exist, so the project does not redistribute artwork imagery.
3. Report pages: one per experiment, rendered from the JSON report, with dataset, model, validation, results, uncertainty, confound checks and limitations.
4. Research & Evidence: references, dataset/model cards, methods, negative findings, limitations and contribution guidelines.

### Stage 2: interactive laboratory (after the method is validated)
5. Investigation Studio: select an artwork from the curated corpus, candidate artists, reference data, feature families and patch scales; run real jobs, inspect uncertainty and export. Blind mode hides identity metadata from investigator and model.
6. Fingerprint Atlas: PCA/UMAP exploration, similarity networks, artist clusters, historical timeline, filters and outliers. Projections are exploratory.
7. Experiment Laboratory: versioned datasets, hypotheses, model configs, grouped validation, ablation, robustness, confusion matrices, independent painting counts and reproducible records.
8. Casebook: Vermeer case and later reviewed contributions, clearly separating historical claims from computational findings.

### Deferred: user uploads
Analysing a user's own image is out of scope until the method is validated and reviewed. An upload box invites exactly the authentication use this project disclaims, and its output on an unvetted photograph of unknown scale and condition would not be meaningful. If it is ever added: local-only by default, size/type limits, retention and deletion, no arbitrary URL fetching, never published automatically, and results labelled as exploratory similarity only.

## Data
Use documented museum APIs and IIIF, starting with Rijksmuseum, NGA Washington, Art Institute of Chicago, Met, Staatliche Museen zu Berlin and Wikimedia Commons. Check source-level and image-level rights. Cache downloads with checksums, rate limits, retries, duplicate grouping and immutable dataset manifests. No restricted imagery in Git. The manifest record is defined in code (`artist_hand.datasets.manifest`) and exported to `schemas/artwork_record.schema.json`. See [DATA_POLICY.md](DATA_POLICY.md).

## Stack and deployment
Research core: Python, NumPy, SciPy, scikit-image, OpenCV, scikit-learn, pydantic; PyTorch optional. Parquet features, local cache, JSON/YAML configs, SQLite metadata where a database is needed. CPU default, optional CUDA/MPS. Cache keys include input hash and configuration. Local one-command setup, pinned dependencies and CI.

Stage 1 viewer: React, TypeScript, Vite, Tailwind, OpenSeadragon, Plotly or D3, deployed as a static site reading versioned JSON/Parquet results.

Stage 2 adds FastAPI with async job processing, cancellation and progress, deployed separately from the frontend.

## Layout
```
artist_hand/{ingestion,datasets,preprocessing,features,models,statistics,evaluation,explainability,reporting}/
schemas/
case_studies/vermeer/
experiments/
configs/
tests/
docs/decisions/
scripts/
apps/web/        (stage 1)
apps/api/        (stage 2)
notebooks/
.github/workflows/
```
The Python pipeline and pilot reports are implemented. See the [roadmap](ROADMAP.md) for current milestones. The static viewer and interactive service are planned.

## UX
Museum conservation lab meets editorial art publication: ivory, charcoal, muted bronze, forest green, artwork-led, restrained graphics, accessible contrast and keyboard navigation. No misleading confidence gauges. Tagline: Every artist leaves a trace.

## Reporting
HTML/PDF/JSON/CSV: question, hypotheses, sources, rights, dataset, model, validation, real results, uncertainty, confounds, alternative interpretations and reproduction steps. Every report states the number of independent paintings and the smallest p-value that sample could support. Never a certificate of authenticity.

## First-release acceptance
Genuine rights-cleared data; real computational features at a common physical scale; actual baseline model; painting-level validation; feasibility gate run and reported whatever its outcome; computed visual results; comparison workspace; reproducible report; uncertainty and limitations; CPU/local operation without paid APIs; tests and setup instructions. Start with a small real vertical slice. No simulated results. See RESEARCH_PROTOCOL.md for mandatory safeguards.
