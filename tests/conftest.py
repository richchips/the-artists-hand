"""Shared fixtures.

Every record built here is SYNTHETIC: invented artists, institutions, URLs and
hashes used only to exercise validation and lock logic. None describes a real
artwork, and none may be used as data.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from artist_hand.datasets.lock import ChallengeRegistry
from artist_hand.datasets.manifest import (
    ArtworkRecord,
    AttributionStatus,
    DatasetManifest,
    DimensionBasis,
    ImageRecord,
    StudyRole,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
CHALLENGE_FILE = REPO_ROOT / "case_studies" / "vermeer" / "challenge_works.json"


def make_image(seed: str, *, width_px: int = 4000, height_px: int = 5000, whole: bool = True):
    return ImageRecord(
        image_url=f"https://synthetic.example/images/{seed}.jpg",
        rights_statement="SYNTHETIC FIXTURE - not a real image",
        retrieved_on="2026-01-01",
        width_px=width_px,
        height_px=height_px,
        sha256=hashlib.sha256(seed.encode()).hexdigest(),
        shows_whole_painted_surface=whole,
    )


def make_record(
    artwork_id: str,
    *,
    role: StudyRole = StudyRole.REFERENCE,
    status: AttributionStatus = AttributionStatus.ACCEPTED,
    accession_id: str | None = None,
    duplicate_group: str | None = None,
    images: tuple[ImageRecord, ...] | None = None,
    **overrides,
) -> ArtworkRecord:
    fields = dict(
        artwork_id=artwork_id,
        artist_key="synthetic-a",
        artist_as_catalogued="SYNTHETIC Painter A",
        attribution_status=status,
        role=role,
        title=f"SYNTHETIC work {artwork_id}",
        height_mm=500.0,
        width_mm=400.0,
        dimension_basis=DimensionBasis.PAINTED_SURFACE,
        institution="SYNTHETIC Museum",
        accession_id=accession_id or f"SYN-{artwork_id}",
        object_url=f"https://synthetic.example/objects/{artwork_id}",
        duplicate_group=duplicate_group,
        inclusion_reason="synthetic test fixture",
        images=images if images is not None else (make_image(artwork_id),),
    )
    fields.update(overrides)
    return ArtworkRecord(**fields)


@pytest.fixture
def registry() -> ChallengeRegistry:
    return ChallengeRegistry.from_json(CHALLENGE_FILE)


@pytest.fixture
def manifest() -> DatasetManifest:
    return DatasetManifest(
        dataset_version="synthetic-0",
        description="SYNTHETIC manifest for tests",
        records=(
            make_record("ref-1"),
            make_record("ref-2"),
            make_record(
                "dev-1", role=StudyRole.DEVELOPMENT, status=AttributionStatus.STUDIO
            ),
            make_record(
                "locked-1",
                role=StudyRole.CHALLENGE,
                status=AttributionStatus.DISPUTED,
                accession_id="SK-A-1595",
            ),
            make_record(
                "out-1", role=StudyRole.EXCLUDED, status=AttributionStatus.UNKNOWN
            ),
        ),
    )
