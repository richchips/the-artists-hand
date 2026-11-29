"""Metadata-only description of an artwork, before any image is downloaded."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from artist_hand.datasets.manifest import AttributionStatus, DimensionBasis
from artist_hand.preprocessing.scale import ScaleError, pixels_per_mm

_QUALIFIERS: tuple[tuple[str, AttributionStatus], ...] = (
    (r"\b(copy after|copy of|after)\b", AttributionStatus.COPY),
    (r"\b(studio of|workshop of|workshop)\b", AttributionStatus.STUDIO),
    (r"\b(circle of|school of)\b", AttributionStatus.CIRCLE),
    (r"\b(follower of|manner of|imitator of|style of)\b", AttributionStatus.FOLLOWER),
    (r"\b(attributed to|possibly|probably|rejected attribution)\b", AttributionStatus.ATTRIBUTED),
)


def classify_attribution(statement: str, accepted_statements: frozenset[str]) -> AttributionStatus:
    """Map an institution's attribution statement onto AttributionStatus.

    ``ACCEPTED`` is returned only for an exact match with a statement listed in
    the corpus configuration. Qualified statements map to their qualifier.
    Anything else (several hands, unrecognised wording) is ``UNKNOWN`` so that
    it is excluded and reviewed rather than guessed.
    """
    text = " ".join(statement.split())
    if text in accepted_statements:
        return AttributionStatus.ACCEPTED
    lowered = text.lower()
    for pattern, status in _QUALIFIERS:
        if re.search(pattern, lowered):
            return status
    return AttributionStatus.UNKNOWN


@dataclass
class Candidate:
    """One painting as described by its holding institution, plus its IIIF image service."""

    artwork_id: str
    artist_key: str
    artist_as_catalogued: str
    attribution_status: AttributionStatus
    title: str
    institution: str
    accession_id: str
    object_url: str
    date_earliest: int | None
    date_latest: int | None
    medium: str | None
    support: str | None
    height_mm: float | None
    width_mm: float | None
    dimension_basis: DimensionBasis
    iiif_base: str | None
    iiif_version: int | None
    native_width_px: int | None
    native_height_px: int | None
    rights_statement: str | None
    licence_url: str | None
    credit_line: str | None
    retrieved_on: str
    source_record: str
    notes: list[str] = field(default_factory=list)
    image_url: str | None = None  # direct image, for sources without IIIF

    def native_pixels_per_mm(self) -> float | None:
        """Native scale, or None when dimensions are missing, framed or inconsistent."""
        if (
            self.dimension_basis not in (DimensionBasis.PAINTED_SURFACE, DimensionBasis.SUPPORT)
            or None in (self.height_mm, self.width_mm, self.native_width_px, self.native_height_px)
        ):
            return None
        try:
            return pixels_per_mm(
                self.native_width_px, self.native_height_px, self.width_mm, self.height_mm
            )
        except ScaleError:
            return None

    def exclusion_reason(self) -> str | None:
        """Why this candidate cannot be a reference work, or None if it can."""
        if self.attribution_status is not AttributionStatus.ACCEPTED:
            return f"attribution is '{self.artist_as_catalogued}' ({self.attribution_status.value})"
        if not self.iiif_base and not self.image_url:
            return "no openly available image"
        if not self.rights_statement:
            return "no rights statement for the image"
        if self.height_mm is None or self.width_mm is None:
            return "no documented dimensions"
        if self.native_pixels_per_mm() is None:
            return "image aspect ratio does not match documented dimensions"
        return None

    def to_json(self) -> dict:
        data = asdict(self)
        data["attribution_status"] = self.attribution_status.value
        data["dimension_basis"] = self.dimension_basis.value
        data["native_pixels_per_mm"] = self.native_pixels_per_mm()
        data["exclusion_reason"] = self.exclusion_reason()
        return data
