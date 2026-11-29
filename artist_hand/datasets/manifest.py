"""Dataset manifest records.

One ArtworkRecord per original painting, holding one ImageRecord per digital
image of it. The painting is the independent unit of analysis: everything
derived from any of its images shares its ``artwork_id``.

The fields follow DATA_POLICY.md. ``schemas/artwork_record.schema.json`` is
generated from this module by ``scripts/export_schema.py``.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

from artist_hand.preprocessing.scale import ScaleError, pixels_per_mm


class AttributionStatus(str, Enum):
    """Attribution as stated by the holding institution, not a project judgement."""

    ACCEPTED = "accepted"
    ATTRIBUTED = "attributed"
    STUDIO = "studio"
    CIRCLE = "circle"
    FOLLOWER = "follower"
    COPY = "copy"
    DISPUTED = "disputed"
    UNKNOWN = "unknown"


class StudyRole(str, Enum):
    """How the artwork may be used in this project."""

    REFERENCE = "reference"
    DEVELOPMENT = "development"
    CHALLENGE = "challenge"
    EXCLUDED = "excluded"


class Modality(str, Enum):
    VISIBLE_RGB = "visible_rgb"
    INFRARED_REFLECTOGRAPHY = "infrared_reflectography"
    XRAY = "xray"
    XRF = "xrf"
    HYPERSPECTRAL = "hyperspectral"
    MICROSCOPY = "microscopy"
    TOPOGRAPHY = "topography"


class DimensionBasis(str, Enum):
    """What the documented dimensions measure."""

    PAINTED_SURFACE = "painted_surface"
    SUPPORT = "support"
    FRAMED = "framed"
    UNKNOWN = "unknown"


class _Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ImageRecord(_Record):
    """One digital image of an artwork, as retrieved from one source."""

    image_url: HttpUrl
    iiif_info_url: HttpUrl | None = None
    rights_statement: str = Field(min_length=1)
    licence_url: HttpUrl | None = None
    credit_line: str | None = None
    redistribution_permitted: bool = False
    retrieved_on: date
    modality: Modality = Modality.VISIBLE_RGB
    width_px: int = Field(gt=0)
    height_px: int = Field(gt=0)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    native_width_px: int | None = Field(
        default=None, gt=0, description="Full size offered by the source, if larger than retrieved."
    )
    native_height_px: int | None = Field(default=None, gt=0)
    shows_whole_painted_surface: bool = Field(
        description="False for details, framed views or images with colour bars."
    )
    photograph_date: str | None = Field(
        default=None, description="As stated by the source; free text such as '2021' or 'c. 1998'."
    )
    restoration_state: str | None = Field(
        default=None,
        description="For example 'before 2021 treatment'. None if the source is silent.",
    )


class ArtworkRecord(_Record):
    """One original painting and every digital image of it used by the project."""

    artwork_id: str = Field(min_length=1, description="Stable project ID; never reused.")
    artist_key: str = Field(
        min_length=1,
        pattern=r"^[a-z0-9-]+$",
        description="Project label for the artist the record was collected under.",
    )
    artist_as_catalogued: str = Field(min_length=1)
    attribution_status: AttributionStatus
    role: StudyRole
    title: str = Field(min_length=1)
    date_earliest: int | None = None
    date_latest: int | None = None
    medium: str | None = None
    support: str | None = None
    height_mm: float | None = Field(default=None, gt=0)
    width_mm: float | None = Field(default=None, gt=0)
    dimension_basis: DimensionBasis = DimensionBasis.UNKNOWN
    institution: str = Field(min_length=1)
    accession_id: str = Field(min_length=1)
    object_url: HttpUrl
    duplicate_group: str | None = Field(
        default=None,
        description="Shared by pendants, replicas and copies that must stay in one partition.",
    )
    inclusion_reason: str = Field(min_length=1)
    corrections: tuple[str, ...] = ()
    images: tuple[ImageRecord, ...] = ()

    @model_validator(mode="after")
    def _check(self) -> ArtworkRecord:
        if (
            self.date_earliest is not None
            and self.date_latest is not None
            and self.date_earliest > self.date_latest
        ):
            raise ValueError("date_earliest is after date_latest")
        if self.role is StudyRole.REFERENCE and self.attribution_status is not (
            AttributionStatus.ACCEPTED
        ):
            raise ValueError(
                "only works with accepted attribution may be reference works; "
                "use role 'development', 'challenge' or 'excluded'"
            )
        hashes = [image.sha256 for image in self.images]
        if len(hashes) != len(set(hashes)):
            raise ValueError("duplicate image sha256 within one artwork")
        return self

    @property
    def group_id(self) -> str:
        """Identifier that must not straddle a train/test boundary."""
        return self.duplicate_group or self.artwork_id

    def image_pixels_per_mm(self, image: ImageRecord) -> float | None:
        """Scale of ``image`` in pixels per millimetre, or None if it cannot be trusted.

        None is returned unless the dimensions describe the painted surface or
        the unframed support, the image shows all of it and nothing else, and the
        aspect ratios agree. Support dimensions are accepted because most
        institutions publish only those; see docs/decisions/0002.
        """
        if (
            self.dimension_basis
            not in (DimensionBasis.PAINTED_SURFACE, DimensionBasis.SUPPORT)
            or self.height_mm is None
            or self.width_mm is None
            or not image.shows_whole_painted_surface
        ):
            return None
        try:
            return pixels_per_mm(image.width_px, image.height_px, self.width_mm, self.height_mm)
        except ScaleError:
            return None


class DatasetManifest(_Record):
    """An immutable, versioned list of artwork records."""

    dataset_version: str = Field(min_length=1)
    description: str = ""
    records: tuple[ArtworkRecord, ...]

    @model_validator(mode="after")
    def _check(self) -> DatasetManifest:
        ids = [record.artwork_id for record in self.records]
        if len(ids) != len(set(ids)):
            raise ValueError("artwork_id values must be unique")
        seen: dict[str, str] = {}
        for record in self.records:
            for image in record.images:
                owner = seen.setdefault(image.sha256, record.group_id)
                if owner != record.group_id:
                    raise ValueError(
                        f"image {image.sha256[:12]} appears under two groups "
                        f"({owner!r} and {record.group_id!r}); give them one duplicate_group"
                    )
        return self

    def content_hash(self) -> str:
        """SHA-256 of the canonical JSON form; recorded with every experiment."""
        canonical = json.dumps(
            self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
