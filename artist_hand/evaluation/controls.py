"""Photographic controls: harmonised images and residualisation (decision 0005).

    python -m artist_hand.evaluation.controls --manifest datasets/pilot-v2/manifest.json \\
        --features data/features/pilot-v2.npz --harmonised data/features/pilot-v2-harmonised.npz \\
        --out experiments/m2-photographic-controls/report.json --cache data/features/m2-controls
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import time
from importlib.metadata import version
from pathlib import Path

import numpy as np

from artist_hand.datasets.manifest import DatasetManifest
from artist_hand.evaluation.followup import leave_one_institution_out
from artist_hand.evaluation.m1 import REPO_ROOT, _git, classification_task
from artist_hand.evaluation.nested import make_model, residualised_model

VARIANTS = {
    "A": ("standard", False),
    "A+R": ("standard", True),
    "H": ("harmonised", False),
    "H+R": ("harmonised", True),
}


CLASSIFICATION_ANALYSES = (
    "artist_all_features",
    "institution_from_all_features",
    "artist_within_institution",
)


def run_variant(data, residualise: bool, config: dict) -> dict:
    """The four prespecified analyses for one feature file and one model."""
    artists = data["artist_key"].astype(str)
    institutions = data["institution"].astype(str)
    groups, ids = data["group_id"].astype(str), data["artwork_id"].astype(str)
    if residualise:
        x = np.hstack([data["pooled"], data["trivial"]])
        factory = residualised_model(data["trivial"].shape[1])
    else:
        x, factory = data["pooled"], make_model

    def task(labels, mask=None):
        if mask is None:
            mask = np.ones(len(labels), dtype=bool)
        return classification_task(
            x[mask], labels[mask], groups[mask], ids[mask], config,
            permute=False, n_jobs=1, factory=factory,
        )  # fmt: skip

    return {
        "paintings_with_features": int(len(ids)),
        "skipped_too_few_patches": data["skipped_too_few_patches"].astype(str).tolist(),
        "extraction_settings": json.loads(str(data["settings"])) if "settings" in data else {},
        "artist_all_features": task(artists),
        "institution_from_all_features": task(institutions),
        "artist_within_institution": task(artists, institutions == config["within_institution"]),
        "leave_one_institution_out": leave_one_institution_out(
            x, artists, institutions, groups, config, factory
        ),
    }


def run(manifest_path, feature_paths: dict, config, cache: Path | None, deadline) -> dict | None:
    """All variants, or None if the deadline passed first (finished variants stay cached)."""
    manifest = DatasetManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
    files = {}
    for kind, path in feature_paths.items():
        data = np.load(path)
        if str(data["manifest_hash"]) != manifest.content_hash():
            raise RuntimeError(f"{path} was not extracted from this manifest")
        files[kind] = data
    sha = {k: hashlib.sha256(Path(p).read_bytes()).hexdigest() for k, p in feature_paths.items()}
    key = hashlib.sha256(json.dumps([sha, config], sort_keys=True).encode()).hexdigest()[:16]
    variants = {}
    for label, (kind, residualise) in VARIANTS.items():
        stored = cache / f"{key}-{label.replace('+', '_')}.json" if cache else None
        if stored is not None and stored.exists():
            variants[label] = json.loads(stored.read_text(encoding="utf-8"))
            continue
        if deadline is not None and time.monotonic() > deadline:
            return None
        variants[label] = run_variant(files[kind], residualise, config)
        if stored is not None:
            stored.parent.mkdir(parents=True, exist_ok=True)
            stored.write_text(json.dumps(variants[label]), encoding="utf-8")
    return {
        "experiment": config["experiment"],
        "provenance": {
            "git_commit": _git("rev-parse", "HEAD"),
            "git_worktree_clean": _git("status", "--porcelain") == "",
            "manifest_hash": manifest.content_hash(),
            "dataset_version": manifest.dataset_version,
            "features_sha256": sha,
            "python": platform.python_version(),
            "packages": {
                name: version(name)
                for name in ("numpy", "scipy", "scikit-learn", "scikit-image", "pillow")
            },
        },
        "config": config,
        "variants": variants,
        "caveats": [
            "Research output, not an attribution or authentication result.",
            "Exploratory: planned after two earlier reports on largely the same paintings.",
            "Differences between variants inside overlapping intervals are not interpreted.",
        ],
    }


def summary_lines(report: dict) -> list[str]:
    lines = []
    for label, variant in report["variants"].items():
        for name in CLASSIFICATION_ANALYSES:
            analysis = variant[name]
            if analysis.get("status") != "computed":
                lines.append(f"{label} {name}: {analysis.get('status')}")
                continue
            p = analysis["primary"]
            low, high = p["interval_95"]["balanced_accuracy"]
            lines.append(
                f"{label} {name}: {p['balanced_accuracy']:.3f} [{low:.3f}, {high:.3f}] "
                f"chance {analysis['chance_balanced_accuracy']:.3f} n={analysis['n_paintings']}"
            )
        loio = variant["leave_one_institution_out"]
        counts = ", ".join(
            f"{name.split(',')[0]} {entry.get('n_correct', '-')}/{entry['n_test_paintings']}"
            for name, entry in loio["by_held_out_institution"].items()
        )
        p = loio["pooled"]
        low, high = p["interval_95"]["balanced_accuracy"]
        lines.append(
            f"{label} leave-one-institution-out: {p['balanced_accuracy']:.3f} "
            f"[{low:.3f}, {high:.3f}] n={p['n_paintings']} ({counts})"
        )
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--harmonised", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "configs" / "m2_controls.json")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--max-seconds", type=float)
    args = parser.parse_args(argv)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    deadline = time.monotonic() + args.max_seconds if args.max_seconds else None
    paths = {"standard": args.features, "harmonised": args.harmonised}
    report = run(args.manifest, paths, config, args.cache, deadline)
    if report is None:
        print("not finished; rerun to continue")
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print("\n".join(summary_lines(report)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
