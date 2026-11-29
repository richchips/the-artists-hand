"""National Gallery of Art, Washington: open data CSV adapter.

Source: https://github.com/NationalGalleryOfArt/opendata (CC0). The CSV files
are read from a local directory; ``download_tables`` fetches them. Images are
served by the gallery's IIIF service and are only used when the published
image row is flagged ``openaccess = 1``.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from artist_hand.datasets.manifest import DimensionBasis
from artist_hand.ingestion.candidates import Candidate, classify_attribution
from artist_hand.ingestion.http import Fetcher

INSTITUTION = "National Gallery of Art, Washington"
RAW_BASE = "https://raw.githubusercontent.com/NationalGalleryOfArt/opendata/main/data"
TABLES = ("objects", "objects_dimensions", "published_images")
HOSTS = frozenset({"raw.githubusercontent.com", "api.nga.gov"})
CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"
# Preferred first. "framed" is never used.
_ELEMENTS = (
    ("painted surface", DimensionBasis.PAINTED_SURFACE),
    ("overall", DimensionBasis.SUPPORT),
    ("support", DimensionBasis.SUPPORT),
)

csv.field_size_limit(2**31 - 1)


def download_tables(directory: Path, fetcher: Fetcher) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for table in TABLES:
        target = directory / f"{table}.csv"
        if not target.exists():
            target.write_bytes(fetcher.get(f"{RAW_BASE}/{table}.csv"))


def _rows(path: Path):
    with path.open(encoding="utf-8", newline="") as handle:
        yield from csv.DictReader(handle)


def _int(value: str) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _matches(attribution: str, names: frozenset[str]) -> bool:
    return any(name in attribution for name in names)


def candidates(
    directory: Path,
    artists: dict[str, dict],
    *,
    retrieved_on: str,
    source_record: str,
) -> list[Candidate]:
    """Return every NGA painting whose attribution mentions a configured artist.

    ``artists`` maps artist_key to ``{"match": [...], "accepted": [...]}``:
    substrings that select rows, and the exact attribution strings that count
    as accepted.
    """
    selected: dict[str, tuple[str, dict]] = {}
    for row in _rows(directory / "objects.csv"):
        if row["classification"] != "Painting":
            continue
        for key, spec in artists.items():
            if _matches(row["attribution"], frozenset(spec["match"])):
                selected[row["objectid"]] = (key, row)
                break

    dimensions: dict[str, dict[str, dict[str, float]]] = defaultdict(lambda: defaultdict(dict))
    for row in _rows(directory / "objects_dimensions.csv"):
        if row["objectid"] in selected and row["unitname"] == "centimeters":
            try:
                value_mm = float(row["dimension"]) * 10.0
            except ValueError:
                continue
            dimensions[row["objectid"]][row["element"]][row["dimensiontype"]] = value_mm

    images: dict[str, dict] = {}
    for row in _rows(directory / "published_images.csv"):
        object_id = row["depictstmsobjectid"]
        if (
            object_id in selected
            and row["viewtype"] == "primary"
            and row["sequence"] in ("0", "")
            and object_id not in images
        ):
            images[object_id] = row

    result: list[Candidate] = []
    for object_id, (key, row) in sorted(selected.items(), key=lambda item: int(item[0])):
        spec = artists[key]
        height = width = None
        basis = DimensionBasis.UNKNOWN
        for element, element_basis in _ELEMENTS:
            dims = dimensions.get(object_id, {}).get(element, {})
            if "height" in dims and "width" in dims:
                height, width, basis = dims["height"], dims["width"], element_basis
                break
        image = images.get(object_id)
        open_access = bool(image) and image["openaccess"] == "1"
        notes = []
        if image and not open_access:
            notes.append("published image is not flagged open access")
        result.append(
            Candidate(
                artwork_id=f"nga-{row['accessionnum']}",
                artist_key=key,
                artist_as_catalogued=row["attribution"],
                attribution_status=classify_attribution(
                    row["attribution"], frozenset(spec["accepted"])
                ),
                title=row["title"],
                institution=INSTITUTION,
                accession_id=row["accessionnum"],
                object_url=f"https://www.nga.gov/artworks/{object_id}",
                date_earliest=_int(row["beginyear"]),
                date_latest=_int(row["endyear"]),
                medium=row["medium"] or None,
                support=None,
                height_mm=height,
                width_mm=width,
                dimension_basis=basis,
                iiif_base=image["iiifurl"] if open_access else None,
                iiif_version=2 if open_access else None,
                native_width_px=_int(image["width"]) if open_access else None,
                native_height_px=_int(image["height"]) if open_access else None,
                rights_statement=(
                    "National Gallery of Art open access image (openaccess = 1); CC0"
                    if open_access
                    else None
                ),
                licence_url=CC0 if open_access else None,
                credit_line=row["creditline"] or None,
                retrieved_on=retrieved_on,
                source_record=source_record,
                notes=notes,
            )
        )
    return result
