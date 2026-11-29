import pytest

from artist_hand.preprocessing.scale import ScaleError, downsample_factor, pixels_per_mm


def test_pixels_per_mm_matches_hand_calculation():
    assert pixels_per_mm(4000, 5000, 400.0, 500.0) == pytest.approx(10.0)


def test_small_aspect_difference_is_averaged():
    value = pixels_per_mm(4000, 5050, 400.0, 500.0)
    assert value == pytest.approx((10.0 + 10.1) / 2)


def test_aspect_mismatch_is_rejected():
    with pytest.raises(ScaleError, match="aspect ratio mismatch"):
        pixels_per_mm(4000, 4000, 400.0, 500.0)


@pytest.mark.parametrize("args", [(0, 10, 1.0, 1.0), (10, 10, -1.0, 1.0)])
def test_non_positive_dimensions_are_rejected(args):
    with pytest.raises(ScaleError):
        pixels_per_mm(*args)


def test_downsample_factor():
    assert downsample_factor(10.0, 4.0) == pytest.approx(0.4)
    assert downsample_factor(4.0, 4.0) == pytest.approx(1.0)


def test_upsampling_is_refused():
    with pytest.raises(ScaleError, match="exclude rather than upsample"):
        downsample_factor(3.0, 4.0)
