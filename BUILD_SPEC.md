# The Artist's Hand: master build specification

## Mission and scope
Build a local-first, open-source scientific web application for computational art attribution, workshop participation, stylistic similarity, copies and technique over time. Investigate whether multi-scale visual patterns generalise across paintings. Do not conflate visual appearance with behavioural identity or definitive authentication.

## Founding case
Investigate The Glass of Wine and The Love Letter, traditionally attributed to Vermeer, without favouring any outcome. Consider both consistent with Vermeer, a common alternative hand, distinct alternatives, one consistent and one not, collaboration and inconclusive evidence. Girl with a Flute is an additional locked challenge case. Reference artists: accepted Vermeer works, Pieter de Hooch, Gerard ter Borch, Gabriel Metsu, Nicolaes Maes, Jan Steen, Gerrit Dou, Frans van Mieris, Caspar Netscher and Carel Fabritius. Validate on larger independent corpora first.

## Computational architecture
- Micro: Gabor and wavelet filters, structure tensors, gradients, LBP, co-occurrence matrices, Fourier descriptors and stroke-like orientation/curvature proxies.
- Meso: multi-scale overlapping patches, local colour/tonal transitions, edge treatment, texture and comparable subject regions. Use physical scale only where documented.
- Macro: composition, light distribution, perspective, colour, geometry and subject placement; allow exclusion to test subject confounds.
- Technical imaging: distinct optional modalities for IR reflectography, X-ray, XRF, hyperspectral, microscopy and 3D topography. Never infer missing physical measurements from RGB.
- Baselines: pooled handcrafted features, nearest neighbours, regularised logistic regression, SVM, shrinkage covariance distances, one-class SVM and Isolation Forest where data permit.
- Advanced: frozen DINOv2 embeddings, contrastive/Siamese learning, multiple-instance learning, hierarchical Bayesian modelling and open-set recognition, only after independent validation. Check pretrained memorisation risk.
- Version each artist reference distribution; expose within/between-artist variation, feature families and uncertainty.
- Explainability: region similarity and anomaly maps, orientation maps, nearest patches, feature contributions, colour distributions and embedding projections. Do not interpret local anomaly as proof of another hand.

## Application
1. Gallery: search/filter artwork records, provenance, rights, dimensions, source, attribution status, imaging availability and dataset membership.
2. Investigation Studio: select or upload an artwork, select candidate artists, reference data, feature families and patch scales; run real jobs, inspect uncertainty and export. Blind mode hides identity metadata from investigator and model.
3. Comparator: OpenSeadragon/IIIF synchronised deep zoom and pan, region selection, overlays, adjustable opacity, patch comparisons and underlying images.
4. Fingerprint Atlas: PCA/UMAP exploration, similarity networks, artist clusters, historical timeline, filters and outliers. Projections are exploratory.
5. Experiment Laboratory: versioned datasets, hypotheses, model configs, grouped validation, ablation, robustness, confusion matrices, independent painting counts and reproducible records.
6. Casebook: Vermeer case and later reviewed contributions, clearly separating historical claims from computational findings.
7. Research & Evidence: references, dataset/model cards, methods, negative findings, limitations and contribution guidelines.

## Data
Use documented museum APIs and IIIF, starting with Rijksmuseum, NGA Washington, Art Institute of Chicago, Met and Wikimedia Commons. Check source-level and image-level rights. Cache downloads with checksums, rate limits, retries, duplicate grouping and immutable dataset manifests. No restricted imagery in Git.

## Stack and deployment
Python/FastAPI, NumPy, SciPy, scikit-image, OpenCV, scikit-learn, PyTorch optional; React, TypeScript, Vite, Tailwind, OpenSeadragon, Plotly or D3. SQLite metadata, Parquet features, local cache, JSON/YAML configs. CPU default, optional CUDA/MPS. Async job processing with cancellation/progress and cache keys including input hash and configuration. Local one-command setup, pinned dependencies and CI. Separate frontend/backend deployment; public demo may use genuinely generated precomputed results clearly labelled as such. Secure uploads (size/type limits, retention and deletion), protect against arbitrary URL fetching and never publish private user uploads automatically.

## Proposed layout
```
apps/web/
apps/api/
artist_hand/{ingestion,datasets,preprocessing,features,models,statistics,evaluation,explainability,reporting}/
experiments/
case_studies/vermeer/
notebooks/
configs/
tests/
docs/
scripts/
.github/workflows/
```

## UX
Museum conservation lab meets editorial art publication: ivory, charcoal, muted bronze, forest green, artwork-led, restrained graphics, accessible contrast and keyboard navigation. No misleading confidence gauges. Tagline: Every artist leaves a trace.

## Reporting
HTML/PDF/JSON/CSV: question, hypotheses, sources, rights, dataset, model, validation, real results, uncertainty, confounds, alternative interpretations and reproduction steps. Never a certificate of authenticity.

## First-release acceptance
Genuine rights-cleared data; real computational features; actual baseline model; painting-level validation; computed visual results; comparison workspace; reproducible report; uncertainty and limitations; CPU/local operation without paid APIs; tests and setup instructions. Start with a small real vertical slice. No simulated results. See RESEARCH_PROTOCOL.md for mandatory safeguards.
