"""Write schemas/artwork_record.schema.json from the manifest model.

Run from the repository root after changing artist_hand/datasets/manifest.py:

    python scripts/export_schema.py
"""

from __future__ import annotations

import json
from pathlib import Path

from artist_hand.datasets.manifest import DatasetManifest

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "artwork_record.schema.json"


def render() -> str:
    schema = DatasetManifest.model_json_schema()
    return json.dumps(schema, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    SCHEMA_PATH.parent.mkdir(parents=True, exist_ok=True)
    SCHEMA_PATH.write_text(render(), encoding="utf-8")
    print(f"wrote {SCHEMA_PATH}")
