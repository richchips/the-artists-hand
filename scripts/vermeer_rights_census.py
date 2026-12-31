"""Fill the Vermeer rights census from the holding institutions' own records.

    python scripts/vermeer_rights_census.py --nga-tables DIR --nga-revision SHA

Metadata survey. Pixel sizes come from the
institutions' records or IIIF ``info.json``; for the Met, which publishes
neither, from a bounded prefix of the image file. Only institutions with a
reachable data service appear; nothing is filled from memory or from
third-party sources. Leads for the other holders are in leads_wikidata.csv.
"""

from __future__ import annotations

import argparse
import csv
import re
from datetime import date
from pathlib import Path

from artist_hand.datasets.lock import ChallengeRegistry
from artist_hand.ingestion import met, nga, rijksmuseum
from artist_hand.ingestion.http import Fetcher

ROOT = Path(__file__).resolve().parent.parent
CASE = ROOT / "case_studies" / "vermeer"
SPECS = {
    "nga": {"match": ["Vermeer"], "accepted": ["Johannes Vermeer"]},
    "rijksmuseum": {"search": ["Johannes Vermeer"], "accepted": ["Johannes Vermeer"]},
    "met": {"search": ["Johannes Vermeer"], "match": ["Vermeer"], "accepted": ["Johannes Vermeer"]},
}
COLUMNS = [
    "title", "institution", "accession_id", "role", "attribution_as_catalogued",
    "catalogue_date_range", "support", "height_mm", "width_mm", "dimension_basis", "object_url",
    "best_open_image", "licence", "image_width_px", "image_height_px", "pixels_per_mm",
    "iiif_available", "photograph_date", "restoration_state", "retrieved_on", "notes",
]  # fmt: skip
# Staatliche Museen zu Berlin publish object records through their museum-digital instance.
# Only the one challenge work held there is read; its image is not requested.
SMB_HOSTS = frozenset({"smb.museum-digital.de"})
SMB_RECORDS = {"912C": "https://smb.museum-digital.de/json/object/61685"}


def smb_row(accession: str, url: str, today: str) -> dict:
    record = Fetcher(SMB_HOSTS).get_json(url)
    if record.get("object_inventory_number") != accession:
        raise RuntimeError(f"{url} is not inventory number {accession}")
    makers = [
        (event.get("people") or {}).get("people_name", "")
        + ("" if event.get("event_people_certain") == "j" else " (uncertain)")
        for event in record.get("object_events", [])
        if event.get("event_type") == 1
    ]
    pattern = r"Bildmaß \(Höhe x Breite\): ([\d.]+) x ([\d.]+) cm"
    size = re.search(pattern, record["object_dimensions"])
    rights = sorted({i["rights"] for i in record.get("object_images", []) if i.get("rights")})
    row = dict.fromkeys(COLUMNS, "")
    row.update(
        title=record["object_name"],
        institution=record["object_institution"]["institution_name"]
        + ", Staatliche Museen zu Berlin",
        accession_id=accession,
        role="challenge",
        attribution_as_catalogued=" + ".join(makers),
        support=record.get("object_material_technique", ""),
        height_mm=float(size.group(1)) * 10 if size else "",
        width_mm=float(size.group(2)) * 10 if size else "",
        dimension_basis="painted_surface" if size else "unknown",
        object_url=(record.get("object_links") or [{}])[0].get("link_text", url),
        licence="; ".join(rights),
        iiif_available="unknown",
        retrieved_on=today,
        notes="image size not read (image not requested)",
    )
    return row


def row_for(candidate, registry: ChallengeRegistry) -> dict:
    is_challenge = bool(
        registry.accession_keys
        & ChallengeRegistry.from_accession_ids([candidate.accession_id]).accession_keys
    )
    if is_challenge:
        role = "challenge"
    elif candidate.attribution_status.value == "accepted":
        role = "accepted by holding institution"
    else:
        role = f"not a reference work ({candidate.attribution_status.value})"
    scale = candidate.native_pixels_per_mm()
    dates = [candidate.date_earliest, candidate.date_latest]
    return {
        "title": candidate.title,
        "institution": candidate.institution,
        "accession_id": candidate.accession_id,
        "role": role,
        "attribution_as_catalogued": candidate.artist_as_catalogued,
        "catalogue_date_range": "-".join(str(d) for d in dates if d is not None),
        "support": candidate.support or candidate.medium or "",
        "height_mm": candidate.height_mm or "",
        "width_mm": candidate.width_mm or "",
        "dimension_basis": candidate.dimension_basis.value,
        "object_url": candidate.object_url,
        "best_open_image": (candidate.iiif_base or candidate.image_url or "")
        if candidate.rights_statement and candidate.licence_url
        else "",
        "licence": candidate.licence_url or "",
        "image_width_px": candidate.native_width_px or "",
        "image_height_px": candidate.native_height_px or "",
        "pixels_per_mm": f"{scale:.1f}" if scale else "",
        "iiif_available": "yes" if candidate.iiif_base else "no",
        "photograph_date": "",
        "restoration_state": "",
        "retrieved_on": candidate.retrieved_on,
        "notes": "; ".join(
            candidate.notes
            + ([] if scale or not candidate.native_width_px else ["scale not trusted"])
        ),
    }


def validate_rows(rows: list[dict], registry: ChallengeRegistry) -> None:
    """Refuse an incomplete challenge census or duplicated museum records."""
    keys = {(row["institution"], row["accession_id"]) for row in rows}
    if len(keys) != len(rows):
        raise ValueError("duplicate census record")
    challenges = [row["accession_id"] for row in rows if row["role"] == "challenge"]
    if ChallengeRegistry.from_accession_ids(challenges) != registry:
        raise ValueError("challenge records do not match the registry")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--nga-tables", type=Path, required=True)
    parser.add_argument("--nga-revision", default="main")
    args = parser.parse_args()
    today = date.today().isoformat()
    registry = ChallengeRegistry.from_json(CASE / "challenge_works.json")
    found = nga.candidates(
        args.nga_tables,
        {"vermeer": SPECS["nga"]},
        retrieved_on=today,
        source_record=f"NationalGalleryOfArt/opendata@{args.nga_revision}",
    )
    found += rijksmuseum.candidates(
        Fetcher(rijksmuseum.HOSTS, min_interval_s=0.2),
        {"vermeer": SPECS["rijksmuseum"]},
        retrieved_on=today,
    )
    found += met.candidates(
        Fetcher(met.HOSTS, min_interval_s=0.5), {"vermeer": SPECS["met"]}, retrieved_on=today
    )
    rows = [row_for(candidate, registry) for candidate in found]
    rows += [smb_row(accession, url, today) for accession, url in SMB_RECORDS.items()]
    rows.sort(key=lambda row: (row["institution"], row["accession_id"]))
    validate_rows(rows, registry)
    with (CASE / "rights_census.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows written")


if __name__ == "__main__":
    main()
