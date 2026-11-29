"""The prespecified M1 feature set: 44 values per patch (decision 0003).

RGB descriptors are proxies for appearance. They do not measure brush
pressure, pigment or paint thickness.
"""

from __future__ import annotations

from functools import cache

import numpy as np
from scipy.signal import fftconvolve
from skimage.color import rgb2lab
from skimage.feature import local_binary_pattern
from skimage.filters import gabor_kernel

GABOR_WAVELENGTHS_PX = (4.0, 8.0, 16.0)
GABOR_ORIENTATIONS_DEG = (0, 45, 90, 135)
LBP_POINTS, LBP_RADIUS = 8, 1
ORIENTATION_BINS = 8


def _names() -> tuple[str, ...]:
    names = []
    for wavelength in GABOR_WAVELENGTHS_PX:
        for angle in GABOR_ORIENTATIONS_DEG:
            stem = f"gabor_w{int(wavelength)}_a{angle}"
            names += [f"{stem}_mean", f"{stem}_std"]
    names += [f"lbp_{i}" for i in range(LBP_POINTS + 2)]
    names += ["grad_mean", "grad_std", "coherence_mean", "orientation_entropy"]
    names += ["L_mean", "a_mean", "b_mean", "L_std", "a_std", "b_std"]
    return tuple(names)


PATCH_FEATURE_NAMES = _names()
COLOUR = PATCH_FEATURE_NAMES[-6:]
TEXTURE = PATCH_FEATURE_NAMES[:-6]


@cache
def _kernels() -> tuple[np.ndarray, ...]:
    return tuple(
        gabor_kernel(frequency=1.0 / wavelength, theta=np.deg2rad(angle))
        for wavelength in GABOR_WAVELENGTHS_PX
        for angle in GABOR_ORIENTATIONS_DEG
    )


def _box(values: np.ndarray, size: int = 7) -> np.ndarray:
    kernel = np.ones((size, size)) / (size * size)
    return fftconvolve(values, kernel, mode="same")


def patch_features(patch_rgb: np.ndarray) -> np.ndarray:
    """Return the 44 feature values for one 8-bit RGB patch."""
    if patch_rgb.ndim != 3 or patch_rgb.shape[2] != 3 or patch_rgb.dtype != np.uint8:
        raise ValueError("patch must be an 8-bit RGB array")
    lab = rgb2lab(patch_rgb)
    lightness = lab[..., 0] / 100.0
    values: list[float] = []

    centred = lightness - lightness.mean()
    for kernel in _kernels():
        real = fftconvolve(centred, kernel.real, mode="same")
        imaginary = fftconvolve(centred, kernel.imag, mode="same")
        magnitude = np.hypot(real, imaginary)
        values += [float(magnitude.mean()), float(magnitude.std())]

    codes = local_binary_pattern(
        np.round(lightness * 255).astype(np.uint8), LBP_POINTS, LBP_RADIUS, method="uniform"
    )
    histogram = np.bincount(codes.astype(int).ravel(), minlength=LBP_POINTS + 2)
    values += (histogram / histogram.sum()).tolist()

    gy, gx = np.gradient(lightness)
    magnitude = np.hypot(gx, gy)
    jxx, jyy, jxy = _box(gx * gx), _box(gy * gy), _box(gx * gy)
    coherence = np.sqrt((jxx - jyy) ** 2 + 4 * jxy**2) / (jxx + jyy + 1e-12)
    angles = np.mod(np.arctan2(gy, gx), np.pi)
    weights, _ = np.histogram(angles, bins=ORIENTATION_BINS, range=(0, np.pi), weights=magnitude)
    total = weights.sum()
    uniform = np.full(ORIENTATION_BINS, 1 / ORIENTATION_BINS)
    probabilities = weights / total if total > 0 else uniform
    entropy = -np.sum(probabilities * np.log(probabilities + 1e-12)) / np.log(ORIENTATION_BINS)
    values += [float(magnitude.mean()), float(magnitude.std())]
    values += [float(coherence.mean()), float(entropy)]

    flat = lab.reshape(-1, 3)
    values += flat.mean(axis=0).tolist() + flat.std(axis=0).tolist()
    return np.asarray(values, dtype=np.float64)


def pool(patch_matrix: np.ndarray) -> np.ndarray:
    """Painting-level representation: mean then standard deviation over patches."""
    return np.concatenate([patch_matrix.mean(axis=0), patch_matrix.std(axis=0)])


POOLED_FEATURE_NAMES = tuple(f"{n}__mean" for n in PATCH_FEATURE_NAMES) + tuple(
    f"{n}__std" for n in PATCH_FEATURE_NAMES
)

GLOBAL_COLOUR_NAMES = (
    "L_mean", "a_mean", "b_mean", "L_std", "a_std", "b_std",
    *(f"{c}_hist_{i}" for c in "Lab" for i in range(8)),
)
_RANGES = ((0.0, 100.0), (-60.0, 60.0), (-60.0, 60.0))


def global_colour(image_rgb: np.ndarray) -> np.ndarray:
    """Whole-image colour baseline: 30 values, no spatial information."""
    flat = rgb2lab(image_rgb).reshape(-1, 3)
    values = flat.mean(axis=0).tolist() + flat.std(axis=0).tolist()
    for channel, bounds in enumerate(_RANGES):
        histogram, _ = np.histogram(np.clip(flat[:, channel], *bounds), bins=8, range=bounds)
        values += (histogram / histogram.sum()).tolist()
    return np.asarray(values, dtype=np.float64)
