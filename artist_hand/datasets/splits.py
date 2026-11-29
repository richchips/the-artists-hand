"""Checks that data partitions respect the painting as the independent unit."""

from __future__ import annotations

from collections.abc import Iterable

from artist_hand.datasets.manifest import ArtworkRecord


class GroupLeakageError(ValueError):
    """Raised when one painting (or duplicate group) appears on both sides of a split."""


def assert_no_group_leakage(
    train: Iterable[ArtworkRecord], test: Iterable[ArtworkRecord]
) -> None:
    """Raise if any group ID or image hash is shared between ``train`` and ``test``."""
    train, test = tuple(train), tuple(test)
    shared_groups = {r.group_id for r in train} & {r.group_id for r in test}
    if shared_groups:
        raise GroupLeakageError(f"groups on both sides: {', '.join(sorted(shared_groups))}")
    train_hashes = {image.sha256 for r in train for image in r.images}
    test_hashes = {image.sha256 for r in test for image in r.images}
    shared_images = train_hashes & test_hashes
    if shared_images:
        raise GroupLeakageError(f"{len(shared_images)} image(s) on both sides of the split")
