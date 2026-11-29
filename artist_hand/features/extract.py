"""Extract painting-level features for every usable work in a manifest.

    python -m artist_hand.features.extract --manifest datasets/pilot-v1/manifest.json \\
        --images data/images --out data/features/pilot-v1.npz

Resumable: per-painting results are cached beside the output file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from artist_hand.datasets.lock import (
    ChallengeRegistry,
    Purpose,
    assert_no_challenge,
    select_records,
)
from artist_hand.datasets.manifest import ArtworkRecord, DatasetManifest
from artist_hand.features.handcrafted import (
    GLOBAL_COLOUR_NAMES,
    POOLED_FEATURE_NAMES,
    global_colour,
    patch_features,
    pool,
)
from artist_hand.preprocessing.patches import (
    MIN_PATCHES,
    PATCH_SIZE_PX,
    WORKING_SCALE_PX_PER_MM,
    cut_patches,
    to_working_scale,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
CHALLENGE_FILE = REPO_ROOT / "case_studies" / "vermeer" / "challenge_works.json"


# Non-pictorial values: format and photography, nothing about what is painted (decision 0004).
TRIVIAL_NAMES = ("log_height_mm", "log_width_mm", "delivered_px_per_mm", "jpeg_bytes_per_pixel")


class ImageMismatchError(RuntimeError):
    """The cached image is not the one the manifest describes."""


def painting_features(
    record: ArtworkRecord,
    images: Path,
    *,
    scale_px_per_mm: float = WORKING_SCALE_PX_PER_MM,
    patch_size: int = PATCH_SIZE_PX,
    reencode_quality: int | None = None,
) -> dict | None:
    """Features for one painting, or None if it has too few patches."""
    (image_record,) = record.images
    path = images / f"{record.artwork_id}.jpg"
    payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != image_record.sha256:
        raise ImageMismatchError(f"{path} does not match the manifest checksum")
    scale = record.image_pixels_per_mm(image_record)
    if scale is None:
        raise ImageMismatchError(f"{record.artwork_id} has no trustworthy scale")
    with Image.open(path) as image:
        array = to_working_scale(image, scale, scale_px_per_mm, reencode_quality)
    patches = cut_patches(array, record.artwork_id, patch_size)
    if len(patches) < MIN_PATCHES:
        return None
    matrix = np.stack([patch_features(patch) for patch in patches])
    delivered_pixels = image_record.width_px * image_record.height_px
    return {
        "pooled": pool(matrix),
        "global_colour": global_colour(array),
        "trivial": np.array(
            [
                np.log(record.height_mm),
                np.log(record.width_mm),
                scale,
                len(payload) / delivered_pixels,
            ]
        ),
        "n_patches": len(patches),
    }


def extract(
    manifest_path: Path, images: Path, out: Path, max_seconds: float, **settings
) -> int:
    manifest = DatasetManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
    registry = ChallengeRegistry.from_json(CHALLENGE_FILE)
    records = select_records(manifest, Purpose.DEVELOPMENT_EVALUATION, registry)
    assert_no_challenge(records, registry)
    cache = out.parent / (out.stem + "-cache")
    cache.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    pending = 0
    rows = []
    skipped = []
    for record in records:
        cached = cache / f"{record.artwork_id}.npz"
        if not cached.exists():
            if time.monotonic() - started > max_seconds:
                pending += 1
                continue
            result = painting_features(record, images, **settings)
            if result is None:
                np.savez(cached, n_patches=0)
            else:
                np.savez(cached, **result)
        with np.load(cached) as data:
            if int(data["n_patches"]) == 0:
                skipped.append(record.artwork_id)
                continue
            arrays = (data["pooled"], data["global_colour"], data["trivial"])
            rows.append((record, *arrays, int(data["n_patches"])))
    if pending:
        return pending
    np.savez(
        out,
        artwork_id=np.array([r.artwork_id for r, *_ in rows]),
        group_id=np.array([r.group_id for r, *_ in rows]),
        artist_key=np.array([r.artist_key for r, *_ in rows]),
        institution=np.array([r.institution for r, *_ in rows]),
        n_patches=np.array([n for *_, n in rows]),
        pooled=np.stack([row[1] for row in rows]),
        global_colour=np.stack([row[2] for row in rows]),
        trivial=np.stack([row[3] for row in rows]),
        trivial_names=np.array(TRIVIAL_NAMES),
        settings=np.array(json.dumps(settings, sort_keys=True)),
        pooled_names=np.array(POOLED_FEATURE_NAMES),
        global_colour_names=np.array(GLOBAL_COLOUR_NAMES),
        manifest_hash=np.array(manifest.content_hash()),
        skipped_too_few_patches=np.array(skipped),
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--images", type=Path, default=REPO_ROOT / "data" / "images")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--max-seconds", type=float, default=float("inf"))
    parser.add_argument("--scale", type=float, default=WORKING_SCALE_PX_PER_MM)
    parser.add_argument("--patch-size", type=int, default=PATCH_SIZE_PX)
    parser.add_argument("--reencode-quality", type=int)
    args = parser.parse_args(argv)
    pending = extract(
        args.manifest,
        args.images,
        args.out,
        args.max_seconds,
        scale_px_per_mm=args.scale,
        patch_size=args.patch_size,
        reencode_quality=args.reencode_quality,
    )
    print(f"{pending} painting(s) still to process" if pending else f"wrote {args.out}")
    return 1 if pending else 0


if __name__ == "__main__":
    raise SystemExit(main())
