import pytest
from conftest import make_image, make_record
from pydantic import ValidationError

from artist_hand.datasets.manifest import (
    AttributionStatus,
    DatasetManifest,
    DimensionBasis,
    ImageRecord,
    StudyRole,
)


def test_reference_role_requires_accepted_attribution():
    with pytest.raises(ValidationError, match="accepted attribution"):
        make_record("x", role=StudyRole.REFERENCE, status=AttributionStatus.DISPUTED)


def test_date_order_is_checked():
    with pytest.raises(ValidationError, match="date_earliest"):
        make_record("x", date_earliest=1670, date_latest=1660)


def test_unknown_fields_are_rejected():
    with pytest.raises(ValidationError):
        make_record("x", authenticity_probability=0.9)


def test_rights_statement_is_mandatory():
    fields = make_image("x").model_dump(mode="json")
    fields["rights_statement"] = ""
    with pytest.raises(ValidationError, match="rights_statement"):
        ImageRecord(**fields)


@pytest.mark.parametrize("basis", [DimensionBasis.PAINTED_SURFACE, DimensionBasis.SUPPORT])
def test_scale_is_derived_when_trustworthy(basis):
    record = make_record("x", dimension_basis=basis)
    assert record.image_pixels_per_mm(record.images[0]) == pytest.approx(10.0)


@pytest.mark.parametrize(
    "overrides",
    [
        {"dimension_basis": DimensionBasis.FRAMED},
        {"dimension_basis": DimensionBasis.UNKNOWN},
        {"height_mm": None},
        {"images": (make_image("detail", whole=False),)},
        {"images": (make_image("cropped", width_px=4000, height_px=4000),)},
    ],
)
def test_scale_is_withheld_when_not_trustworthy(overrides):
    record = make_record("x", **overrides)
    assert record.image_pixels_per_mm(record.images[0]) is None


def test_duplicate_artwork_ids_are_rejected():
    with pytest.raises(ValidationError, match="unique"):
        DatasetManifest(dataset_version="s", records=(make_record("a"), make_record("a")))


def test_same_image_under_two_groups_is_rejected():
    shared = make_image("shared")
    with pytest.raises(ValidationError, match="two groups"):
        DatasetManifest(
            dataset_version="s",
            records=(make_record("a", images=(shared,)), make_record("b", images=(shared,))),
        )


def test_same_image_within_one_duplicate_group_is_allowed():
    shared = make_image("shared")
    DatasetManifest(
        dataset_version="s",
        records=(
            make_record("a", images=(shared,), duplicate_group="g"),
            make_record("b", images=(shared,), duplicate_group="g"),
        ),
    )


def test_content_hash_is_stable_and_sensitive(manifest):
    same = DatasetManifest.model_validate(manifest.model_dump(mode="json"))
    assert same.content_hash() == manifest.content_hash()
    changed = manifest.model_copy(update={"dataset_version": "synthetic-1"})
    assert changed.content_hash() != manifest.content_hash()
