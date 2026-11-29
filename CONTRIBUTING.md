# Contributing

Open an issue before major changes. Explain research rationale, expected outcome, data rights, tests and possible confounds. Use a branch and pull request. Include actual test results and reproducibility instructions. Do not upload restricted artwork or personally identifying data. Respect competing interpretations and communicate uncertainty. See AGENTS.md and RESEARCH_PROTOCOL.md.

## Setup
```
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
ruff check .
pytest
```

## Ground rules for changes
- Changes to the research protocol, the challenge lock or the manifest record need a decision record in `docs/decisions/`.
- After changing `artist_hand/datasets/manifest.py`, regenerate the schema with `python scripts/export_schema.py`; a test fails if it is stale.
- Manifest and rights-census rows cite the institution's own page and a retrieval date.
- Art-historical contributions are as welcome as code: literature, attribution histories, condition and treatment records, and candidate master-versus-studio groups for the analogue task.
