"""Cleveland Museum of Art: Open Access API adapter.

Documentation: https://openaccess-api.clevelandart.org/ . Only artworks whose
``share_license_status`` is CC0 are used. The museum publishes fixed image
files, not IIIF; the full-size file is taken, since the smaller "print" JPEG
falls below the working scale for most paintings.
"""

from __future__ import annotations

from urllib.parse import urlencode

from artist_hand.datasets.manifest import DimensionBasis
from artist_hand.ingestion.candidates import Candidate, classify_attribution
from artist_hand.ingestion.http import Fetcher

INSTITUTION = "Cleveland Museum of Art"
API = "https://openaccess-api.clevelandart.org/api/artworks/"
HOSTS = frozenset({"openaccess-api.clevelandart.org", "openaccess-cdn.clevelandart.org"})
CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"
PAGE = 100


def search(fetcher: Fetcher, artist: str) -> list[dict]:
    records: list[dict] = []
    skip = 0
    while True:
        params = urlencode({"artists": artist, "type": "Painting", "limit": PAGE, "skip": skip})
        page = fetcher.get_json(f"{API}?{params}")
        batch = page.get("data") or []
        records.extend(batch)
        skip += PAGE
        if not batch or skip >= int((page.get("info") or {}).get("total") or 0):
            return records


def statement(record: dict) -> str:
    """Makers with their qualifier and role, e.g. 'attributed to Jan Steen'."""
    parts = []
    for creator in record.get("creators") or []:
        name = (creator.get("description") or "").split(" (")[0].strip() or "(unnamed)"
        qualifier = (creator.get("qualifier") or "").strip()
        role = (creator.get("role") or "").strip()
        text = f"{qualifier} {name}".strip()
        parts.append(text if role in ("", "artist") else f"{text} ({role})")
    return " + ".join(parts) or "(no attribution statement)"


def _int(value) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def parse_record(record: dict, artist_key: str, accepted: frozenset[str], retrieved_on: str):
    unframed = (record.get("dimensions") or {}).get("unframed") or {}
    has_size = bool(unframed.get("height")) and bool(unframed.get("width"))
    full = (record.get("images") or {}).get("full") or {}
    open_access = record.get("share_license_status") == "CC0" and bool(full.get("url"))
    notes = []
    if full.get("url") and record.get("share_license_status") != "CC0":
        notes.append("image is not CC0")
    text = statement(record)
    return Candidate(
        artwork_id=f"cma-{record['accession_number']}",
        artist_key=artist_key,
        artist_as_catalogued=text,
        attribution_status=classify_attribution(text, accepted),
        title=record.get("title") or "(untitled in record)",
        institution=INSTITUTION,
        accession_id=record["accession_number"],
        object_url=record.get("url") or f"{API}{record['id']}",
        date_earliest=record.get("creation_date_earliest"),
        date_latest=record.get("creation_date_latest"),
        medium=record.get("technique") or None,
        support=None,
        # Published in metres.
        height_mm=float(unframed["height"]) * 1000.0 if has_size else None,
        width_mm=float(unframed["width"]) * 1000.0 if has_size else None,
        dimension_basis=DimensionBasis.SUPPORT if has_size else DimensionBasis.UNKNOWN,
        iiif_base=None,
        iiif_version=None,
        native_width_px=_int(full.get("width")) if open_access else None,
        native_height_px=_int(full.get("height")) if open_access else None,
        rights_statement="Cleveland Museum of Art Open Access; CC0" if open_access else None,
        licence_url=CC0 if open_access else None,
        credit_line=record.get("creditline") or None,
        retrieved_on=retrieved_on,
        source_record=f"{API}{record['id']}",
        notes=notes,
        image_url=full.get("url") if open_access else None,
    )


def candidates(fetcher: Fetcher, artists: dict[str, dict], *, retrieved_on: str) -> list[Candidate]:
    result: dict[str, Candidate] = {}
    for key, spec in artists.items():
        for term in spec["search"]:
            for record in search(fetcher, term):
                if not any(name in statement(record) for name in spec["match"]):
                    continue
                candidate = parse_record(record, key, frozenset(spec["accepted"]), retrieved_on)
                result.setdefault(candidate.artwork_id, candidate)
    return sorted(result.values(), key=lambda c: c.artwork_id)
