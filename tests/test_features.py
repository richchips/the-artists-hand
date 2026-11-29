"""Feature tests on SYNTHETIC images only (gratings, noise, flat colour)."""

import numpy as np
import pytest
from PIL import Image

from artist_hand.features import handcrafted as h
from artist_hand.preprocessing import patches as p
from artist_hand.preprocessing.scale import ScaleError

NAMES = h.PATCH_FEATURE_NAMES


def grating(angle_deg: float, wavelength: float, size: int = 128) -> np.ndarray:
    """Sinusoidal grating whose intensity varies along ``angle_deg``."""
    y, x = np.mgrid[0:size, 0:size]
    t = np.deg2rad(angle_deg)
    wave = np.sin(2 * np.pi * (x * np.cos(t) + y * np.sin(t)) / wavelength)
    grey = np.round(127.5 + 100 * wave).astype(np.uint8)
    return np.stack([grey] * 3, axis=-1)


def value(features, name):
    return features[NAMES.index(name)]


def test_feature_counts_match_the_decision_record():
    assert len(NAMES) == 44 and len(set(NAMES)) == 44
    assert len(h.TEXTURE) == 38 and len(h.COLOUR) == 6
    assert len(h.POOLED_FEATURE_NAMES) == 88 and len(h.GLOBAL_COLOUR_NAMES) == 30


def test_extraction_is_deterministic():
    patch = np.random.default_rng(0).integers(0, 256, (128, 128, 3), dtype=np.uint8)
    assert np.array_equal(h.patch_features(patch), h.patch_features(patch.copy()))


@pytest.mark.parametrize("wavelength", [4, 8, 16])
def test_gabor_energy_peaks_at_the_matching_wavelength(wavelength):
    features = h.patch_features(grating(0, wavelength))
    energies = {w: value(features, f"gabor_w{w}_a0_mean") for w in (4, 8, 16)}
    assert max(energies, key=energies.get) == wavelength


@pytest.mark.parametrize("angle", [0, 45, 90, 135])
def test_gabor_energy_peaks_at_the_matching_orientation(angle):
    features = h.patch_features(grating(angle, 8))
    energies = {a: value(features, f"gabor_w8_a{a}_mean") for a in (0, 45, 90, 135)}
    assert max(energies, key=energies.get) == angle


def test_grating_is_coherent_and_noise_is_not():
    noise = np.random.default_rng(1).integers(0, 256, (128, 128, 3), dtype=np.uint8)
    oriented, random = h.patch_features(grating(30, 12)), h.patch_features(noise)
    assert value(oriented, "coherence_mean") > 0.9 > value(random, "coherence_mean")
    assert value(oriented, "orientation_entropy") < value(random, "orientation_entropy")


def test_flat_patch_has_no_texture_and_known_colour():
    flat = np.full((128, 128, 3), (200, 30, 30), dtype=np.uint8)
    features = h.patch_features(flat)
    assert value(features, "grad_mean") == 0 and value(features, "L_std") == pytest.approx(0, abs=1e-9)
    assert value(features, "a_mean") > 40  # red is strongly positive on a*
    lbp = features[NAMES.index("lbp_0") : NAMES.index("lbp_9") + 1]
    assert lbp.sum() == pytest.approx(1.0)
    assert np.all(np.isfinite(features))


def test_colour_features_ignore_texture_and_texture_ignores_hue():
    grey = grating(0, 8)
    tinted = grey.copy()
    tinted[..., 2] = (tinted[..., 2] * 0.5).astype(np.uint8)
    a, b = h.patch_features(grey), h.patch_features(tinted)
    assert abs(value(a, "b_mean")) < 1 < abs(value(b, "b_mean"))
    assert max(("a0", "a45", "a90", "a135"), key=lambda k: value(b, f"gabor_w8_{k}_mean")) == "a0"


def test_rejects_wrong_input():
    with pytest.raises(ValueError):
        h.patch_features(np.zeros((128, 128), dtype=np.uint8))
    with pytest.raises(ValueError):
        h.patch_features(np.zeros((128, 128, 3), dtype=np.float64))


def test_pool_is_mean_then_std():
    matrix = np.array([[1.0, 10.0], [3.0, 10.0]])
    assert h.pool(matrix).tolist() == [2.0, 10.0, 1.0, 0.0]


def test_global_colour_histograms_sum_to_one():
    image = np.random.default_rng(2).integers(0, 256, (64, 64, 3), dtype=np.uint8)
    values = h.global_colour(image)
    assert values.shape == (30,)
    for start in (6, 14, 22):
        assert values[start : start + 8].sum() == pytest.approx(1.0)


def test_working_scale_resamples_and_trims_margin():
    image = Image.fromarray(np.zeros((1000, 800, 3), dtype=np.uint8))
    array = p.to_working_scale(image, native_px_per_mm=8.0)
    assert array.shape == (500 - 2 * 15, 400 - 2 * 12, 3)


def test_working_scale_never_upsamples():
    image = Image.fromarray(np.zeros((100, 100, 3), dtype=np.uint8))
    with pytest.raises(ScaleError):
        p.to_working_scale(image, native_px_per_mm=3.9)


def test_patch_grid_is_centred_and_non_overlapping():
    origins = p.patch_origins(300, 400, "x")
    assert origins == [(22, 8), (22, 136), (22, 264), (150, 8), (150, 136), (150, 264)]


def test_patch_cap_is_reproducible_and_depends_only_on_artwork_id():
    first = p.patch_origins(128 * 10, 128 * 10, "painting-a")
    assert len(first) == p.MAX_PATCHES == len(set(first))
    assert first == p.patch_origins(128 * 10, 128 * 10, "painting-a")
    assert first != p.patch_origins(128 * 10, 128 * 10, "painting-b")


def test_image_smaller_than_a_patch_yields_none():
    assert p.patch_origins(100, 500, "x") == []


def test_harmonised_path_changes_scale_and_reencodes():
    rng = np.random.default_rng(3)
    image = Image.fromarray(rng.integers(0, 256, (800, 800, 3), dtype=np.uint8))
    plain = p.to_working_scale(image, native_px_per_mm=4.0, target=2.0)
    coded = p.to_working_scale(image, native_px_per_mm=4.0, target=2.0, reencode_quality=85)
    assert plain.shape == coded.shape == (400 - 24, 400 - 24, 3)
    assert not np.array_equal(plain, coded)
    assert np.array_equal(coded, p.to_working_scale(image, 4.0, 2.0, 85))
    assert len(p.cut_patches(coded, "x", size=64)) == 25
