"""Physical scale of a digital image of a painting.

Patches from different images are only comparable at a common physical scale.
These helpers derive pixels per millimetre from documented dimensions and
refuse the two shortcuts the research protocol rules out: trusting dimensions
that do not match the image, and upsampling to reach a target scale.
"""

from __future__ import annotations


class ScaleError(ValueError):
    """Raised when a trustworthy physical scale cannot be established."""


def pixels_per_mm(
    width_px: int,
    height_px: int,
    width_mm: float,
    height_mm: float,
    *,
    aspect_tolerance: float = 0.03,
) -> float:
    """Return pixels per millimetre for an image of a painted surface.

    The image is assumed to show the whole painted surface and nothing else.
    If the pixel and physical aspect ratios disagree by more than
    ``aspect_tolerance`` (relative), the image is probably cropped, framed or
    paired with the wrong dimensions, and a ScaleError is raised.
    """
    if min(width_px, height_px) <= 0 or min(width_mm, height_mm) <= 0:
        raise ScaleError("pixel and physical dimensions must be positive")
    pixel_aspect = width_px / height_px
    physical_aspect = width_mm / height_mm
    mismatch = abs(pixel_aspect - physical_aspect) / physical_aspect
    if mismatch > aspect_tolerance:
        raise ScaleError(
            f"aspect ratio mismatch of {mismatch:.1%}: image {width_px}x{height_px} px "
            f"against {width_mm}x{height_mm} mm"
        )
    return ((width_px / width_mm) + (height_px / height_mm)) / 2.0


def downsample_factor(native_px_per_mm: float, target_px_per_mm: float) -> float:
    """Return the resize factor (<= 1) that brings an image to the working scale.

    Raises ScaleError if the image is coarser than the target: such images are
    excluded from the feature family, never upsampled.
    """
    if native_px_per_mm <= 0 or target_px_per_mm <= 0:
        raise ScaleError("scales must be positive")
    if native_px_per_mm < target_px_per_mm:
        raise ScaleError(
            f"native scale {native_px_per_mm:.2f} px/mm is below the working scale "
            f"{target_px_per_mm:.2f} px/mm; exclude rather than upsample"
        )
    return target_px_per_mm / native_px_per_mm
