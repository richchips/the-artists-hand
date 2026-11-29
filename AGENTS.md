# Instructions for coding agents

Read BUILD_SPEC.md, RESEARCH_PROTOCOL.md and DATA_POLICY.md before implementation. Follow ROADMAP.md in order.

- Build a real, small end-to-end vertical slice before adding advanced models or polishing the UI. The first application is a static viewer; do not build a backend or upload flow until the roadmap reaches it.
- Never fabricate artwork, source citations, analysis outputs, metrics or heatmaps. Mark synthetic fixtures clearly.
- Keep all representations of an original artwork in the same data partition; fit transformations only on training folds.
- Exclude disputed and ambiguous works from primary reference training. Keep Vermeer challenge cases locked: load records through `artist_hand.datasets.lock`, never around it, and do not weaken its tests.
- Compute features at a common physical scale (`artist_hand.preprocessing.scale`). Exclude images below a feature family's minimum scale; never upsample to reach it.
- Run the feasibility gate in RESEARCH_PROTOCOL.md before any Vermeer case analysis and report its outcome even if it fails.
- Do not fill manifests or the rights census from memory. Every row comes from the institution's own page, with a retrieval date.
- RGB descriptors are proxies for appearance, not physical brush pressure, pigment composition or paint thickness.
- Report uncertainty and abstain on out-of-distribution or insufficient data. Never label similarity as authenticity probability.
- Preserve image-level rights, provenance and checksums. Do not commit restricted imagery, secrets, uploaded works or large caches.
- Use UK English in user-facing copy.
- Prefer small, reviewable commits, type hints, documented interfaces, deterministic seeds and tests. Record experimental failures.
- CPU-first; no paid APIs required. Avoid unnecessary complexity.
- Run tests and report actual outcomes, including blockers. Do not claim unexecuted tests passed.
