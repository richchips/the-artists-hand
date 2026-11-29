"""Code-enforced lock on challenge works.

Every part of the project that needs artwork records for modelling obtains
them through :func:`select_records`. Challenge works are returned only for a
confirmatory evaluation, and only with an :class:`UnlockRecord` that ties the
run to a preregistration, a frozen commit and the exact manifest.

A work is treated as a challenge work if its manifest role says so *or* its
accession ID is in the challenge registry. Matching is on accession ID alone,
so a mislabelled institution name cannot open the lock; the cost is that an
unrelated work sharing an accession ID would also be locked, which is the
safe direction to fail in.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from artist_hand.datasets.manifest import ArtworkRecord, DatasetManifest, StudyRole


class Purpose(str, Enum):
    TRAINING = "training"
    TUNING = "tuning"
    CALIBRATION = "calibration"
    DEVELOPMENT_EVALUATION = "development_evaluation"
    EXPLORATION = "exploration"
    CONFIRMATORY_EVALUATION = "confirmatory_evaluation"


class ChallengeLockError(RuntimeError):
    """Raised when challenge works would reach a purpose they are locked out of."""


def _normalise(accession_id: str) -> str:
    return re.sub(r"[\s._\-/]", "", accession_id).casefold()


@dataclass(frozen=True)
class ChallengeRegistry:
    """Accession IDs of locked works, independent of any manifest."""

    accession_keys: frozenset[str]

    @classmethod
    def from_accession_ids(cls, accession_ids: Iterable[str]) -> ChallengeRegistry:
        return cls(frozenset(_normalise(value) for value in accession_ids))

    @classmethod
    def from_json(cls, path: Path) -> ChallengeRegistry:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_accession_ids(work["accession_id"] for work in data["works"])

    def contains(self, record: ArtworkRecord) -> bool:
        return _normalise(record.accession_id) in self.accession_keys


@dataclass(frozen=True)
class UnlockRecord:
    """Evidence that the confirmatory analysis was fixed before the lock opened."""

    preregistration_url: str
    frozen_commit: str
    manifest_hash: str

    def validate_for(self, manifest: DatasetManifest) -> None:
        if not self.preregistration_url.startswith("https://"):
            raise ChallengeLockError("unlock requires an https preregistration URL")
        if not re.fullmatch(r"[0-9a-f]{40}", self.frozen_commit):
            raise ChallengeLockError("unlock requires a full 40-character commit hash")
        if self.manifest_hash != manifest.content_hash():
            raise ChallengeLockError(
                "manifest has changed since preregistration; the unlock record does not apply"
            )


def is_challenge(record: ArtworkRecord, registry: ChallengeRegistry) -> bool:
    return record.role is StudyRole.CHALLENGE or registry.contains(record)


def assert_no_challenge(records: Iterable[ArtworkRecord], registry: ChallengeRegistry) -> None:
    """Raise if any record is a challenge work. Call at the top of fitting code."""
    locked = [record.artwork_id for record in records if is_challenge(record, registry)]
    if locked:
        raise ChallengeLockError(f"challenge works present: {', '.join(sorted(locked))}")


def select_records(
    manifest: DatasetManifest,
    purpose: Purpose,
    registry: ChallengeRegistry,
    unlock: UnlockRecord | None = None,
) -> tuple[ArtworkRecord, ...]:
    """Return the records a given purpose is allowed to see.

    - Excluded works are never returned.
    - Training, tuning and calibration see reference and development works.
    - Development evaluation and exploration see the same; challenge works are withheld.
    - Confirmatory evaluation sees everything except excluded works, and requires
      a valid ``unlock``.

    A work listed in the registry whose manifest role is not ``challenge`` is a
    labelling error and raises, whatever the purpose.
    """
    mislabelled = [
        record.artwork_id
        for record in manifest.records
        if registry.contains(record) and record.role is not StudyRole.CHALLENGE
    ]
    if mislabelled:
        raise ChallengeLockError(
            "registered challenge works carry another role in the manifest: "
            + ", ".join(sorted(mislabelled))
        )

    usable = tuple(record for record in manifest.records if record.role is not StudyRole.EXCLUDED)

    if purpose is Purpose.CONFIRMATORY_EVALUATION:
        if unlock is None:
            raise ChallengeLockError("confirmatory evaluation requires an UnlockRecord")
        unlock.validate_for(manifest)
        return usable

    if unlock is not None:
        raise ChallengeLockError(
            f"an UnlockRecord must not be supplied for purpose {purpose.value!r}"
        )
    return tuple(record for record in usable if not is_challenge(record, registry))
