"""The Metropolitan Museum of Art, New York: Collection API adapter.

Documentation: https://metmuseum.github.io/ . Uses the paginated
``/v1.1/search`` endpoint (``/v1/search`` was retired on 2026-10-01) and the
object endpoint. Only objects flagged ``isPublicDomain`` are used; their images
fall under the museum's Open Access (CC0) policy.

The Met does not serve these images through IIIF, so there is no
server-side resize: the published original is downloaded and reduced locally.
Its pixel size is read from the first bytes of the file during the survey.
"""

from __future__ import annotations

import io
from urllib.parse import urlencode

from PIL import Image, UnidentifiedImageError

from artist_hand.datasets.manifest import DimensionBasis
from artist_hand.ingestion.candidates import Candidate, classify_attribution
from artist_hand.ingestion.http import Fetcher, FetchError

INSTITUTION = "The Metropolitan Museum of Art, New York"
API = "https://collectionapi.metmuseum.org/public/collection"
HOSTS = frozenset({"collectionapi.metmuseum.org", "images.metmuseum.org"})
CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"
PAGE = 100
EUROPEAN_PAINTINGS = 11
HEADER_BYTES = 262_144


def search_ids(fetcher: Fetcher, query: str) -> list[int]:
    """Every object ID whose artist field matches ``query`` and that has an image."""
    ids: list[int] = []
    offset = 0
    while True:
        params = urlencode(
            {
                "artistOrCulture": "true",
                "hasImages": "true",
                "departmentId": EUROPEAN_PAINTINGS,
                "q": query,
                "offset": offset,
                "limit": PAGE,
            }
        )
        page = fetcher.get_json(f"{API}/v1.1/search?{params}")
        batch = page.get("objectIDs") or []
        ids.extend(batch)
        offset += PAGE
        if not batch or offset >= int(page.get("total") or 0):
            return ids


def image_size(fetcher: Fetcher, url: str) -> tuple[int, int] | None:
    """Pixel size read from the start of the file, or None if it cannot be determined."""
    try:
        head = fetcher.get(url, {"Range": f"bytes=0-{HEADER_BYTES - 1}"})
        with Image.open(io.BytesIO(head)) as image:
            return image.size
    except (FetchError, UnidentifiedImageError, OSError):
        return None


def statement(record: dict) -> str:
    keys = ("artistPrefix", "artistDisplayName", "artistSuffix")
    parts = tuple(record.get(key) for key in keys)
    return " ".join(part.strip() for part in parts if part and part.strip())


def parse_object(record: dict, artist_key: str, accepted: frozenset[str], retrieved_on: str):
    """Build a Candidate from one object record (image size is filled in by the caller)."""
    height = width = None
    basis = DimensionBasis.UNKNOWN
    notes: list[str] = []
    for measurement in record.get("measurements") or []:
        name = (measurement.get("elementName") or "").strip().lower()
        values = measurement.get("elementMeasurements") or {}
        if name == "overall" and values.get("Height") and values.get("Width"):
            # Centimetres. "Overall" is the unframed object; "Framed" is never used.
            height, width = float(values["Height"]) * 10.0, float(values["Width"]) * 10.0
            basis = DimensionBasis.SUPPORT
            break
        if name and name != "framed":
            notes.append(f"ignored measurement '{name}'")
    text = statement(record)
    open_access = bool(record.get("isPublicDomain")) and bool(record.get("primaryImage"))
    if record.get("primaryImage") and not record.get("isPublicDomain"):
        notes.append("image is not flagged public domain")
    return Candidate(
        artwork_id=f"met-{record['accessionNumber']}",
        artist_key=artist_key,
        artist_as_catalogued=text or "(no attribution statement)",
        attribution_status=classify_attribution(text, accepted),
        title=record.get("title") or "(untitled in record)",
        institution=INSTITUTION,
        accession_id=record["accessionNumber"],
        object_url=record.get("objectURL") or f"{API}/v1/objects/{record['objectID']}",
        date_earliest=record.get("objectBeginDate"),
        date_latest=record.get("objectEndDate"),
        medium=record.get("medium") or None,
        support=None,
        height_mm=height,
        width_mm=width,
        dimension_basis=basis,
        iiif_base=None,
        iiif_version=None,
        native_width_px=None,
        native_height_px=None,
        rights_statement=(
            "The Metropolitan Museum of Art Open Access (isPublicDomain = true); CC0"
            if open_access
            else None
        ),
        licence_url=CC0 if open_access else None,
        credit_line=record.get("creditLine") or None,
        retrieved_on=retrieved_on,
        source_record=f"{API}/v1/objects/{record['objectID']}",
        notes=notes,
        image_url=record["primaryImage"] if open_access else None,
    )


def candidates(fetcher: Fetcher, artists: dict[str, dict], *, retrieved_on: str) -> list[Candidate]:
    """Search each configured artist and keep paintings whose artist field names them."""
    result: dict[str, Candidate] = {}
    for key, spec in artists.items():
        for term in spec["search"]:
            for object_id in search_ids(fetcher, term):
                try:
                    record = fetcher.get_json(f"{API}/v1/objects/{object_id}")
                except FetchError:
                    continue  # the search index lists some IDs the object endpoint no longer has
                if record.get("classification") != "Paintings":
                    continue
                if not any(name in statement(record) for name in spec["match"]):
                    continue
                candidate = parse_object(record, key, frozenset(spec["accepted"]), retrieved_on)
                if candidate.artwork_id in result:
                    continue
                if candidate.image_url:
                    size = image_size(fetcher, candidate.image_url)
                    if size:
                        candidate.native_width_px, candidate.native_height_px = size
                    else:
                        candidate.notes.append("image size could not be read")
                result[candidate.artwork_id] = candidate
    return sorted(result.values(), key=lambda c: c.artwork_id)
