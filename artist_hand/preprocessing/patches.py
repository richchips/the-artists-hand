"""Bring an image to the working scale and cut it into patches (decision 0003)."""

from __future__ import annotations

import hashlib
import io

import numpy as np
from PIL import Image

from artist_hand.preprocessing.scale import downsample_factor

WORKING_SCALE_PX_PER_MM = 4.0
MARGIN_FRACTION = 0.03
PATCH_SIZE_PX = 128
MAX_PATCHES = 32
MIN_PATCHES = 4

Image.MAX_IMAGE_PIXELS = 400_000_000


def to_working_scale(
    image: Image.Image,
    native_px_per_mm: float,
    target: float = WORKING_SCALE_PX_PER_MM,
    reencode_quality: int | None = None,
) -> np.ndarray:
    """Return an 8-bit RGB array at ``target`` px/mm with the margin removed.

    With ``reencode_quality`` the resampled image is passed through one JPEG
    encode and decode at that quality, so that every image shares an identical
    final codec stage (decision 0005). Raises ScaleError if the image is
    coarser than the target.
    """
    factor = downsample_factor(native_px_per_mm, target)
    rgb = image.convert("RGB")
    size = (max(1, round(rgb.width * factor)), max(1, round(rgb.height * factor)))
    if size != rgb.size:
        rgb = rgb.resize(size, Image.Resampling.LANCZOS)
    if reencode_quality is not None:
        buffer = io.BytesIO()
        rgb.save(buffer, format="JPEG", quality=reencode_quality, subsampling=0)
        buffer.seek(0)
        rgb = Image.open(buffer).convert("RGB")
    array = np.asarray(rgb, dtype=np.uint8)
    margin_y = round(array.shape[0] * MARGIN_FRACTION)
    margin_x = round(array.shape[1] * MARGIN_FRACTION)
    return array[margin_y : array.shape[0] - margin_y, margin_x : array.shape[1] - margin_x]


def patch_origins(
    height: int,
    width: int,
    artwork_id: str,
    *,
    size: int = PATCH_SIZE_PX,
    max_patches: int = MAX_PATCHES,
) -> list[tuple[int, int]]:
    """Top-left corners of non-overlapping patches on a centred grid.

    If the grid holds more than ``max_patches``, a subset is drawn with a
    generator seeded from the artwork ID, so it does not depend on run order.
    """
    rows, cols = height // size, width // size
    offset_y, offset_x = (height - rows * size) // 2, (width - cols * size) // 2
    origins = [(offset_y + r * size, offset_x + c * size) for r in range(rows) for c in range(cols)]
    if len(origins) > max_patches:
        seed = int.from_bytes(hashlib.sha256(artwork_id.encode("utf-8")).digest()[:8], "big")
        chosen = np.random.default_rng(seed).choice(len(origins), size=max_patches, replace=False)
        origins = [origins[i] for i in sorted(chosen.tolist())]
    return origins


def cut_patches(
    array: np.ndarray, artwork_id: str, size: int = PATCH_SIZE_PX
) -> list[np.ndarray]:
    return [
        array[y : y + size, x : x + size]
        for y, x in patch_origins(array.shape[0], array.shape[1], artwork_id, size=size)
    ]
