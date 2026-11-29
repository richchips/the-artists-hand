# Instructions for coding agents

Read BUILD_SPEC.md, RESEARCH_PROTOCOL.md and DATA_POLICY.md before implementation. Follow ROADMAP.md in order.

- Build a real, small end-to-end vertical slice before adding advanced models or polishing the UI.
- Never fabricate artwork, source citations, analysis outputs, metrics or heatmaps. Mark synthetic fixtures clearly.
- Keep all representations of an original artwork in the same data partition; fit transformations only on training folds.
- Exclude disputed and ambiguous works from primary reference training. Keep Vermeer challenge cases locked.
- RGB descriptors are proxies for appearance, not physical brush pressure, pigment composition or paint thickness.
- Report uncertainty and abstain on out-of-distribution or insufficient data. Never label similarity as authenticity probability.
- Preserve image-level rights, provenance and checksums. Do not commit restricted imagery, secrets, uploaded works or large caches.
- Use UK English in user-facing copy.
- Prefer small, reviewable commits, type hints, documented interfaces, deterministic seeds and tests. Record experimental failures.
- CPU-first; no paid APIs required. Avoid unnecessary complexity.
- Run tests and report actual outcomes, including blockers. Do not claim unexecuted tests passed.
