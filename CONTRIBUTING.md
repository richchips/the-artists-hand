# Contributing

Open an issue before major changes. Explain research rationale, expected outcome, data rights, tests and possible confounds. Use a branch and pull request. Include actual test results and reproducibility instructions. Do not upload restricted artwork or personally identifying data. Respect competing interpretations and communicate uncertainty. See AGENTS.md and RESEARCH_PROTOCOL.md.

## Setup
```
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
ruff check .
pytest
```

### Windows (PowerShell, tested offline)

Tested on Windows with Python 3.12.12 and uv 0.11.16, from a fresh clone:

```powershell
uv venv .venv
.venv\Scripts\Activate.ps1
uv pip install --python .venv/Scripts/python.exe -e ".[dev]"
.venv\Scripts\ruff.exe check .
.venv\Scripts\python.exe -m pytest -q
```

On Windows, `source .venv/bin/activate` does not exist: the virtual environment lives in `.venv\Scripts` and PowerShell activates it with `Activate.ps1`. If PowerShell blocks local scripts, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.

Observed result: `ruff check .` -> `All checks passed!`; `pytest -q` -> `133 passed` (with scikit-learn `FutureWarning` / `UserWarning` on the evaluation tests). No network access was needed after installing the dependencies, and no artwork or private data was used.

## Ground rules for changes
- Changes to the research protocol, the challenge lock or the manifest record need a decision record in `docs/decisions/`.
- After changing `artist_hand/datasets/manifest.py`, regenerate the schema with `python scripts/export_schema.py`; a test fails if it is stale.
- Manifest and rights-census rows cite the institution's own page and a retrieval date.
- Art-historical contributions are as welcome as code: literature, attribution histories, condition and treatment records, and candidate master-versus-studio groups for the analogue task.
