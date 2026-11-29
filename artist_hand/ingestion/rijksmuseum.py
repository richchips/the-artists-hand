"""Rijksmuseum, Amsterdam: Search API and Linked Data resolver adapter.

Documentation: https://data.rijksmuseum.nl/docs/ . The search returns Linked
Art identifiers; each is resolved to a HumanMadeObject record that carries the
attribution statement, dimensions, the IIIF access point and its rights
statement. The deprecated key-based REST API is not used.
"""

from __future__ import annotations

import re
from urllib.parse import urlencode

from artist_hand.datasets.manifest import DimensionBasis
from artist_hand.ingestion.candidates import Candidate, classify_attribution
from artist_hand.ingestion.http import Fetcher

INSTITUTION = "Rijksmuseum, Amsterdam"
SEARCH = "https://data.rijksmuseum.nl/search/collection"
HOSTS = frozenset({"data.rijksmuseum.nl", "id.rijksmuseum.nl", "iiif.micr.io"})
LD = {"Accept": "application/ld+json"}

AAT_ENGLISH = "http://vocab.getty.edu/aat/300388277"
AAT_ACCESSION = "http://vocab.getty.edu/aat/300312355"
AAT_HEIGHT = "http://vocab.getty.edu/aat/300055644"
AAT_WIDTH = "http://vocab.getty.edu/aat/300055647"
AAT_CM = "http://vocab.getty.edu/aat/300379098"
AAT_MM = "http://vocab.getty.edu/aat/300379097"
AAT_WEB_PAGE = "http://vocab.getty.edu/aat/300264578"
_UNIT_TO_MM = {AAT_CM: 10.0, AAT_MM: 1.0}
# Dutch part names used in the records: support, canvas, canvas size, panel, copper plate.
# Anything else (frames, outer sizes, queried values) is ignored and noted.
_PART_TO_BASIS = {
    part: DimensionBasis.SUPPORT
    for part in ("", "drager", "support", "doek", "doekmaat", "paneel", "koperplaat")
}


def search_ids(fetcher: Fetcher, creator: str) -> list[str]:
    """All object identifiers for paintings with an image by ``creator`` (paginated)."""
    url: str | None = (
        SEARCH + "?" + urlencode({"creator": creator, "type": "painting", "imageAvailable": "true"})
    )
    ids: list[str] = []
    while url:
        page = fetcher.get_json(url)
        ids.extend(item["id"] for item in page.get("orderedItems", []))
        url = (page.get("next") or {}).get("id")
    return ids


def _is_english(node: dict) -> bool:
    return any(lang.get("id") == AAT_ENGLISH for lang in node.get("language", []))


def _class_ids(node: dict) -> set[str]:
    ids = set()
    for item in node.get("classified_as", []):
        ids.add(item.get("id", ""))
        ids.update(eq.get("id", "") for eq in item.get("equivalent", []))
    return ids


def _year(value: str | None) -> int | None:
    match = re.match(r"(-?\d{4})", value or "")
    return int(match.group(1)) if match else None


def parse_object(record: dict, artist_key: str, accepted: frozenset[str], retrieved_on: str):
    """Build a Candidate from one resolved HumanMadeObject record."""
    accession = title = None
    for node in record.get("identified_by", []):
        if node.get("type") == "Identifier" and AAT_ACCESSION in _class_ids(node):
            accession = node.get("content")
        elif node.get("type") == "Name" and _is_english(node) and title is None:
            title = node.get("content")
    if not accession:
        raise ValueError(f"no accession number in {record.get('id')}")

    production = record.get("produced_by", {})
    statements = [
        node.get("content", "")
        for node in production.get("referred_to_by", [])
        if _is_english(node)
    ]
    statement = "; ".join(statements) if statements else "(no attribution statement)"
    timespan = production.get("timespan", {})

    # Whole-object dimensions only; a record can also list frame dimensions.
    sizes: dict[DimensionBasis, dict[str, float]] = {}
    notes: list[str] = []
    for node in record.get("dimension", []):
        part = " ".join(n.get("content", "") for n in node.get("identified_by", [])).strip().lower()
        factor = _UNIT_TO_MM.get((node.get("unit") or {}).get("id", ""))
        classes = _class_ids(node)
        axis = "height" if AAT_HEIGHT in classes else "width" if AAT_WIDTH in classes else None
        if axis is None or factor is None:
            continue
        basis = _PART_TO_BASIS.get(part)
        if basis is None:
            notes.append(f"ignored dimension for part '{part}'")
            continue
        try:
            sizes.setdefault(basis, {}).setdefault(axis, float(node["value"]) * factor)
        except (KeyError, ValueError):
            continue
    height = width = None
    basis = DimensionBasis.UNKNOWN
    for candidate_basis, dims in sizes.items():
        if "height" in dims and "width" in dims:
            height, width, basis = dims["height"], dims["width"], candidate_basis
            break

    iiif_base = rights = licence = None
    object_url = record["id"]
    for node in record.get("subject_of", []):
        for carrier in node.get("digitally_carried_by", []):
            points = [p.get("id", "") for p in carrier.get("access_point", [])]
            if AAT_WEB_PAGE in _class_ids(carrier) and points:
                object_url = points[0]
            for point in points:
                match = re.match(r"(https://iiif\.micr\.io/[^/]+)/full/", point)
                if match:
                    iiif_base = match.group(1)
                    for right in carrier.get("referred_to_by", []):
                        content = right.get("content", "")
                        if content.startswith("http"):
                            licence = content
                            rights = right.get("_label") or content
    if iiif_base and not rights:
        notes.append("image has no rights statement in the record")

    materials = [
        note.get("@value")
        for material in record.get("made_of", [])
        for note in material.get("notation", [])
        if note.get("@language") == "en"
    ]
    return Candidate(
        artwork_id=f"rijks-{accession}",
        artist_key=artist_key,
        artist_as_catalogued=statement,
        attribution_status=classify_attribution(statement, accepted),
        title=title or "(untitled in record)",
        institution=INSTITUTION,
        accession_id=accession,
        object_url=object_url,
        date_earliest=_year(timespan.get("begin_of_the_begin")),
        date_latest=_year(timespan.get("end_of_the_end")),
        medium=", ".join(m for m in materials if m and "paint" in m) or None,
        support=", ".join(m for m in materials if m and "paint" not in m) or None,
        height_mm=height,
        width_mm=width,
        dimension_basis=basis,
        iiif_base=iiif_base,
        iiif_version=3 if iiif_base else None,
        native_width_px=None,
        native_height_px=None,
        rights_statement=rights,
        licence_url=licence,
        credit_line=None,
        retrieved_on=retrieved_on,
        source_record=record["id"],
        notes=notes,
    )


def candidates(fetcher: Fetcher, artists: dict[str, dict], *, retrieved_on: str) -> list[Candidate]:
    """Search each configured artist, resolve every hit and read its IIIF image size."""
    result: dict[str, Candidate] = {}
    for key, spec in artists.items():
        for term in spec["search"]:
            for object_id in search_ids(fetcher, term):
                record = fetcher.get_json(object_id, LD)
                candidate = parse_object(record, key, frozenset(spec["accepted"]), retrieved_on)
                if candidate.artwork_id in result:
                    continue
                if candidate.iiif_base:
                    info = fetcher.get_json(candidate.iiif_base + "/info.json")
                    candidate.native_width_px = int(info["width"])
                    candidate.native_height_px = int(info["height"])
                result[candidate.artwork_id] = candidate
    return sorted(result.values(), key=lambda c: c.artwork_id)
