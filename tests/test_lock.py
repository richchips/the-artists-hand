import json

import pytest
from conftest import CHALLENGE_FILE, make_record

from artist_hand.datasets.lock import (
    ChallengeLockError,
    Purpose,
    UnlockRecord,
    assert_no_challenge,
    is_challenge,
    select_records,
)
from artist_hand.datasets.manifest import AttributionStatus, DatasetManifest, StudyRole

DEVELOPMENT_PURPOSES = [p for p in Purpose if p is not Purpose.CONFIRMATORY_EVALUATION]


def ids(records):
    return {record.artwork_id for record in records}


def valid_unlock(manifest):
    return UnlockRecord(
        preregistration_url="https://synthetic.example/prereg",
        frozen_commit="a" * 40,
        manifest_hash=manifest.content_hash(),
    )


def test_registry_file_lists_the_three_challenge_works():
    works = json.loads(CHALLENGE_FILE.read_text(encoding="utf-8"))["works"]
    assert {work["accession_id"] for work in works} == {"912C", "SK-A-1595", "1942.9.98"}


@pytest.mark.parametrize("purpose", DEVELOPMENT_PURPOSES)
def test_challenge_and_excluded_works_are_withheld(manifest, registry, purpose):
    assert ids(select_records(manifest, purpose, registry)) == {"ref-1", "ref-2", "dev-1"}


@pytest.mark.parametrize("variant", ["sk-a-1595", "SK A 1595", "SKA1595", "912c", "1942-9-98"])
def test_registry_matches_accession_variants(registry, variant):
    record = make_record(
        "v", role=StudyRole.CHALLENGE, status=AttributionStatus.DISPUTED, accession_id=variant
    )
    assert registry.contains(record)


@pytest.mark.parametrize("purpose", list(Purpose))
def test_registered_work_with_wrong_role_raises(registry, purpose):
    sneaky = DatasetManifest(
        dataset_version="s",
        records=(make_record("sneaky", accession_id="912C"),),
    )
    with pytest.raises(ChallengeLockError, match="another role"):
        select_records(sneaky, purpose, registry)


def test_role_alone_locks_a_work_not_in_the_registry(registry):
    record = make_record("c", role=StudyRole.CHALLENGE, status=AttributionStatus.DISPUTED)
    assert not registry.contains(record)
    assert is_challenge(record, registry)
    manifest = DatasetManifest(dataset_version="s", records=(record, make_record("r")))
    assert ids(select_records(manifest, Purpose.TRAINING, registry)) == {"r"}


def test_confirmatory_requires_unlock(manifest, registry):
    with pytest.raises(ChallengeLockError, match="requires an UnlockRecord"):
        select_records(manifest, Purpose.CONFIRMATORY_EVALUATION, registry)


def test_confirmatory_with_valid_unlock_returns_all_but_excluded(manifest, registry):
    records = select_records(
        manifest, Purpose.CONFIRMATORY_EVALUATION, registry, valid_unlock(manifest)
    )
    assert ids(records) == {"ref-1", "ref-2", "dev-1", "locked-1"}


def test_unlock_is_void_if_manifest_changed(manifest, registry):
    unlock = valid_unlock(manifest)
    changed = manifest.model_copy(update={"dataset_version": "synthetic-1"})
    with pytest.raises(ChallengeLockError, match="manifest has changed"):
        select_records(changed, Purpose.CONFIRMATORY_EVALUATION, registry, unlock)


@pytest.mark.parametrize(
    "field, value",
    [("preregistration_url", "http://synthetic.example"), ("frozen_commit", "abc123")],
)
def test_incomplete_unlock_is_rejected(manifest, registry, field, value):
    unlock = valid_unlock(manifest)
    bad = UnlockRecord(**{**unlock.__dict__, field: value})
    with pytest.raises(ChallengeLockError):
        select_records(manifest, Purpose.CONFIRMATORY_EVALUATION, registry, bad)


@pytest.mark.parametrize("purpose", DEVELOPMENT_PURPOSES)
def test_unlock_cannot_be_used_for_development(manifest, registry, purpose):
    with pytest.raises(ChallengeLockError, match="must not be supplied"):
        select_records(manifest, purpose, registry, valid_unlock(manifest))


def test_assert_no_challenge(manifest, registry):
    assert_no_challenge(select_records(manifest, Purpose.TRAINING, registry), registry)
    with pytest.raises(ChallengeLockError, match="locked-1"):
        assert_no_challenge(manifest.records, registry)
