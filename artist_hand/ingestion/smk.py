"""Statens Museum for Kunst (SMK), Copenhagen: open API adapter.

Documentation: https://www.smk.dk/en/article/smk-api/ . Search endpoint
``/api/v1/art/search/`` with the ``[object_names:maleri]`` filter (paintings).
Only records flagged ``public_domain`` with a rights URL are used. Images come
from the museum's IIIF service when the record has one, otherwise from the
``image_native`` download the record lists.
"""

from __future__ import annotations

from urllib.parse import urlencode

from artist_hand.datasets.manifest import DimensionBasis
from artist_hand.ingestion.candidates import Candidate, classify_attribution
from artist_hand.ingestion.http import Fetcher

INSTITUTION = "Statens Museum for Kunst, Copenhagen"
SEARCH = "https://api.smk.dk/api/v1/art/search/"
HOSTS = frozenset({"api.smk.dk", "iip.smk.dk"})
PAGE = 100
_UNIT_TO_MM = {"centimeter": 10.0, "millimeter": 1.0}
_AXES = {"højde": "height", "bredde": "width"}


def search_items(fetcher: Fetcher, keys: str) -> list[dict]:
    items: list[dict] = []
    offset = 0
    while True:
        params = urlencode(
            {"keys": keys, "filters": "[object_names:maleri]", "rows": PAGE, "offset": offset}
        )
        page = fetcher.get_json(f"{SEARCH}?{params}")
        batch = page.get("items") or []
        items.extend(batch)
        offset += PAGE
        if not batch or offset >= int(page.get("found") or 0):
            return items


def statement(item: dict) -> str:
    """Every listed maker with any role or note, so that qualified records never look plain."""
    parts = []
    for maker in item.get("production") or []:
        text = maker.get("creator") or "(unnamed)"
        extra = "; ".join(v for v in (maker.get("creator_role"), maker.get("notes")) if v)
        parts.append(f"{text} ({extra})" if extra else text)
    return " + ".join(parts) or "(no attribution statement)"


def _year(value: str | None) -> int | None:
    try:
        return int((value or "")[:4])
    except ValueError:
        return None


def parse_item(item: dict, artist_key: str, accepted: frozenset[str], retrieved_on: str):
    """Build a Candidate from one search item."""
    size: dict[str, float] = {}
    notes: list[str] = []
    for entry in item.get("dimensions") or []:
        axis = _AXES.get(entry.get("type", ""))
        factor = _UNIT_TO_MM.get(entry.get("unit", ""))
        if entry.get("part") != "Netto":  # "Brutto" is the framed size
            continue
        if axis and factor:
            try:
                size.setdefault(axis, float(entry["value"]) * factor)
            except (KeyError, TypeError, ValueError):
                notes.append("unreadable dimension value")
    has_size = "height" in size and "width" in size
    rights = item.get("rights") if item.get("public_domain") else None
    usable_image = bool(rights) and bool(item.get("has_image"))
    iiif = item.get("image_iiif_id") if usable_image else None
    native = item.get("image_native") if usable_image and not iiif else None
    if item.get("has_image") and not item.get("public_domain"):
        notes.append("image is not flagged public domain")
    titles = item.get("titles") or [{}]
    dates = (item.get("production_date") or [{}])[0]
    text = statement(item)
    return Candidate(
        artwork_id=f"smk-{item['object_number']}",
        artist_key=artist_key,
        artist_as_catalogued=text,
        attribution_status=classify_attribution(text, accepted),
        title=titles[0].get("title") or "(untitled in record)",
        institution=INSTITUTION,
        accession_id=item["object_number"],
        object_url=item.get("frontend_url") or f"https://open.smk.dk/artwork/image/{item['object_number']}",
        date_earliest=_year(dates.get("start")),
        date_latest=_year(dates.get("end")),
        medium=", ".join(item.get("techniques") or []) or None,
        support=None,
        height_mm=size.get("height") if has_size else None,
        width_mm=size.get("width") if has_size else None,
        dimension_basis=DimensionBasis.SUPPORT if has_size else DimensionBasis.UNKNOWN,
        iiif_base=iiif,
        iiif_version=2 if iiif else None,
        native_width_px=item.get("image_width") if usable_image else None,
        native_height_px=item.get("image_height") if usable_image else None,
        rights_statement="Public Domain (SMK public_domain = true)" if usable_image else None,
        licence_url=rights if usable_image else None,
        credit_line=None,
        retrieved_on=retrieved_on,
        source_record=f"https://api.smk.dk/api/v1/art/?object_number={item['object_number']}",
        notes=notes,
        image_url=native,
    )


def candidates(fetcher: Fetcher, artists: dict[str, dict], *, retrieved_on: str) -> list[Candidate]:
    """Search each configured artist; keep paintings whose makers include a matching name."""
    result: dict[str, Candidate] = {}
    for key, spec in artists.items():
        for term in spec["search"]:
            for item in search_items(fetcher, term):
                makers = [m.get("creator") or "" for m in item.get("production") or []]
                if not any(name in maker for name in spec["match"] for maker in makers):
                    continue
                candidate = parse_item(item, key, frozenset(spec["accepted"]), retrieved_on)
                result.setdefault(candidate.artwork_id, candidate)
    return sorted(result.values(), key=lambda c: c.artwork_id)
