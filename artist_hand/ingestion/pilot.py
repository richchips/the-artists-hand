"""Build the pilot corpus: survey metadata, choose the working scale, fetch images.

    python -m artist_hand.ingestion.pilot survey --nga-tables DIR
    python -m artist_hand.ingestion.pilot build  --images data/images

``survey`` writes ``datasets/<version>/survey.json`` (metadata only, every
candidate including excluded ones). ``build`` reads the survey, downloads one
IIIF derivative per eligible painting and writes ``manifest.json``. ``build``
is resumable: rerun it until it reports nothing left to fetch.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import time
from datetime import date
from pathlib import Path

from PIL import Image

from artist_hand.datasets.lock import ChallengeRegistry, Purpose, select_records
from artist_hand.datasets.manifest import (
    ArtworkRecord,
    DatasetManifest,
    ImageRecord,
    StudyRole,
)
from artist_hand.ingestion import cleveland, met, nga, rijksmuseum, smk
from artist_hand.ingestion.http import Fetcher
from artist_hand.preprocessing.scale import pixels_per_mm

REPO_ROOT = Path(__file__).resolve().parents[2]
CHALLENGE_FILE = REPO_ROOT / "case_studies" / "vermeer" / "challenge_works.json"
Image.MAX_IMAGE_PIXELS = 400_000_000


class ForbiddenWorkError(RuntimeError):
    """Raised if a work that must not be in this corpus is about to enter it."""


def load_config(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def choose_working_scale(native_scales: list[float], rule: dict) -> float:
    """Largest candidate scale that keeps the required fraction of paintings.

    A painting is kept at scale W if its native scale is at least
    ``server_oversampling * W``, so that neither the server nor we ever upsample.
    The rule uses image metadata only; no pixel data or result is consulted.
    """
    if not native_scales:
        raise ValueError("no eligible paintings to choose a working scale from")
    factor = rule["server_oversampling"]
    best = None
    for scale in sorted(rule["candidates_px_per_mm"]):
        kept = sum(1 for native in native_scales if native >= factor * scale)
        if kept / len(native_scales) >= rule["minimum_retained_fraction"]:
            best = float(scale)
    if best is None:
        raise ValueError("no candidate working scale retains enough paintings")
    return best


def check_forbidden(entries: list[dict], config: dict, registry: ChallengeRegistry) -> None:
    for entry in entries:
        text = f"{entry['artist_as_catalogued']} {entry['accession_id']}"
        hit = [s for s in config["forbidden_substrings"] if s.lower() in text.lower()]
        if hit or registry.accession_keys & ChallengeRegistry.from_accession_ids(
            [entry["accession_id"]]
        ).accession_keys:
            raise ForbiddenWorkError(f"{entry['artwork_id']} must not enter the pilot corpus")


def survey(config: dict, nga_tables: Path, nga_revision: str, out: Path) -> dict:
    today = date.today().isoformat()
    artists = config["artists"]

    def specs(source: str) -> dict[str, dict]:
        return {key: spec[source] for key, spec in artists.items() if source in spec}

    found = []
    if specs("nga"):
        nga.download_tables(nga_tables, Fetcher(nga.HOSTS))
        found += nga.candidates(
            nga_tables,
            specs("nga"),
            retrieved_on=today,
            source_record=f"NationalGalleryOfArt/opendata@{nga_revision}",
        )
    # Paced adapters: (module, seconds between requests).
    for name, module, interval in (
        ("rijksmuseum", rijksmuseum, 0.1),
        ("met", met, 0.5),
        ("smk", smk, 0.5),
        ("cleveland", cleveland, 0.5),
    ):
        if specs(name):
            fetcher = Fetcher(module.HOSTS, min_interval_s=interval)
            found += module.candidates(fetcher, specs(name), retrieved_on=today)
    entries = [candidate.to_json() for candidate in found]
    check_forbidden(entries, config, ChallengeRegistry.from_json(CHALLENGE_FILE))
    eligible = [e["native_pixels_per_mm"] for e in entries if e["exclusion_reason"] is None]
    # Later corpus versions keep the scale fixed by decision 0002 so that features stay
    # comparable; the metadata rule is then recorded for information only and may not apply.
    fixed = config["working_scale"].get("fixed_px_per_mm")
    try:
        by_rule = choose_working_scale(eligible, config["working_scale"])
    except ValueError:
        if fixed is None:
            raise
        by_rule = None
    working = float(fixed if fixed is not None else by_rule)
    result = {
        "dataset_version": config["dataset_version"],
        "surveyed_on": today,
        "working_scale_px_per_mm": working,
        "working_scale_by_rule_px_per_mm": by_rule,
        "working_scale_rule": config["working_scale"],
        "candidates": entries,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return result


def derivative_url(entry: dict, px_per_mm: float) -> str:
    if not entry.get("iiif_base"):
        return entry["image_url"]  # no resize service: the published original
    width = round(px_per_mm * entry["width_mm"])
    return f"{entry['iiif_base']}/full/{width},/0/default.jpg"


def _reason(entry: dict, target: float, working: float) -> str | None:
    """Why a surveyed painting is not used, or None.

    IIIF sources are asked for a derivative at ``target`` and must hold that
    natively. Sources without a resize service deliver their original, which
    only has to reach the working scale (decision 0004).
    """
    if entry["exclusion_reason"]:
        return entry["exclusion_reason"]
    needed = target if entry.get("iiif_base") else working
    if entry["native_pixels_per_mm"] < needed:
        return (
            f"native scale {entry['native_pixels_per_mm']:.1f} px/mm is below the "
            f"{needed:.1f} px/mm needed for the working scale"
        )
    return None


def eligible_candidates(data: dict) -> list[dict]:
    """Metadata that passes the build checks before delivery of any image."""
    working = data["working_scale_px_per_mm"]
    target = working * data["working_scale_rule"]["server_oversampling"]
    return [e for e in data["candidates"] if _reason(e, target, working) is None]


def build(config: dict, survey_path: Path, images: Path, out: Path, max_seconds: float) -> int:
    """Fetch missing derivatives, then write the manifest. Returns images still missing."""
    data = json.loads(survey_path.read_text(encoding="utf-8"))
    registry = ChallengeRegistry.from_json(CHALLENGE_FILE)
    check_forbidden(data["candidates"], config, registry)
    target = data["working_scale_px_per_mm"] * data["working_scale_rule"]["server_oversampling"]
    hosts = nga.HOSTS | rijksmuseum.HOSTS | met.HOSTS | smk.HOSTS | cleveland.HOSTS
    fetcher = Fetcher(hosts, timeout_s=300)
    images.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    missing = 0
    records: list[ArtworkRecord] = []
    for entry in data["candidates"]:
        reason = _reason(entry, target, data["working_scale_px_per_mm"])
        image_records: tuple[ImageRecord, ...] = ()
        if reason is None:
            path = images / f"{entry['artwork_id']}.jpg"
            url = derivative_url(entry, target)
            if not path.exists():
                if time.monotonic() - started > max_seconds:
                    missing += 1
                    continue
                payload = fetcher.get(url)
                Image.open(io.BytesIO(payload)).verify()
                path.write_bytes(payload)
            payload = path.read_bytes()
            with Image.open(io.BytesIO(payload)) as image:
                width_px, height_px = image.size
            # A server may cap the size it returns. Use the scale actually delivered.
            delivered = pixels_per_mm(width_px, height_px, entry["width_mm"], entry["height_mm"])
            if delivered < data["working_scale_px_per_mm"]:
                reason = (
                    f"source delivered {delivered:.1f} px/mm (size cap), below the working "
                    f"scale of {data['working_scale_px_per_mm']:.1f} px/mm"
                )
            else:
                image_records = (
                    ImageRecord(
                        image_url=url,
                        iiif_info_url=(
                            f"{entry['iiif_base']}/info.json" if entry.get("iiif_base") else None
                        ),
                        rights_statement=entry["rights_statement"],
                        licence_url=entry["licence_url"],
                        credit_line=entry["credit_line"],
                        redistribution_permitted=False,
                        retrieved_on=entry["retrieved_on"],
                        width_px=width_px,
                        height_px=height_px,
                        sha256=hashlib.sha256(payload).hexdigest(),
                        native_width_px=entry["native_width_px"],
                        native_height_px=entry["native_height_px"],
                        shows_whole_painted_surface=True,
                    ),
                )
        records.append(
            ArtworkRecord(
                artwork_id=entry["artwork_id"],
                artist_key=entry["artist_key"],
                artist_as_catalogued=entry["artist_as_catalogued"],
                attribution_status=entry["attribution_status"],
                role=StudyRole.REFERENCE if reason is None else StudyRole.EXCLUDED,
                title=entry["title"],
                date_earliest=entry["date_earliest"],
                date_latest=entry["date_latest"],
                medium=entry["medium"],
                support=entry["support"],
                height_mm=entry["height_mm"],
                width_mm=entry["width_mm"],
                dimension_basis=entry["dimension_basis"],
                institution=entry["institution"],
                accession_id=entry["accession_id"],
                object_url=entry["object_url"],
                inclusion_reason=reason
                or "accepted attribution by the holding institution; open image at working scale",
                corrections=tuple(entry["notes"]),
                images=image_records,
            )
        )
    if missing:
        return missing
    manifest = DatasetManifest(
        dataset_version=data["dataset_version"],
        description=config["description"]
        + f" Working scale {data['working_scale_px_per_mm']} px/mm; "
        f"derivatives retrieved at {target} px/mm.",
        records=tuple(records),
    )
    # Proves no challenge work is present under any role.
    select_records(manifest, Purpose.TRAINING, registry)
    out.write_text(
        json.dumps(manifest.model_dump(mode="json"), indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["survey", "build"])
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "configs" / "pilot_corpus.json")
    parser.add_argument("--nga-tables", type=Path, default=REPO_ROOT / "data" / "nga")
    parser.add_argument("--nga-revision", default="main")
    parser.add_argument("--images", type=Path, default=REPO_ROOT / "data" / "images")
    parser.add_argument("--max-seconds", type=float, default=float("inf"))
    args = parser.parse_args(argv)
    config = load_config(args.config)
    folder = REPO_ROOT / "datasets" / config["dataset_version"]
    if args.command == "survey":
        result = survey(config, args.nga_tables, args.nga_revision, folder / "survey.json")
        eligible = len(eligible_candidates(result))
        print(
            f"{len(result['candidates'])} candidates, {eligible} eligible before delivery, "
            f"working scale {result['working_scale_px_per_mm']} px/mm"
        )
        return 0
    missing = build(
        config, folder / "survey.json", args.images, folder / "manifest.json", args.max_seconds
    )
    print(f"{missing} image(s) still to fetch" if missing else "manifest written")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
