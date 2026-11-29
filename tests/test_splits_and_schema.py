import sys

import pytest
from conftest import REPO_ROOT, make_image, make_record

from artist_hand.datasets.splits import GroupLeakageError, assert_no_group_leakage


def test_disjoint_split_passes():
    assert_no_group_leakage([make_record("a")], [make_record("b")])


def test_same_painting_on_both_sides_is_leakage():
    with pytest.raises(GroupLeakageError, match="groups on both sides"):
        assert_no_group_leakage([make_record("a")], [make_record("a")])


def test_duplicate_group_on_both_sides_is_leakage():
    train = [make_record("a", duplicate_group="pendants")]
    test = [make_record("b", duplicate_group="pendants")]
    with pytest.raises(GroupLeakageError, match="pendants"):
        assert_no_group_leakage(train, test)


def test_shared_image_on_both_sides_is_leakage():
    shared = make_image("shared")
    with pytest.raises(GroupLeakageError, match="image"):
        assert_no_group_leakage(
            [make_record("a", images=(shared,))], [make_record("b", images=(shared,))]
        )


def test_committed_schema_matches_model():
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    try:
        import export_schema
    finally:
        sys.path.pop(0)
    committed = export_schema.SCHEMA_PATH.read_text(encoding="utf-8")
    assert committed == export_schema.render(), "run: python scripts/export_schema.py"
