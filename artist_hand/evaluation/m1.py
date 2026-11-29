"""Run the prespecified M1 evaluation and write a reproducible JSON report.

    python -m artist_hand.evaluation.m1 --features data/features/pilot-v1.npz \\
        --manifest datasets/pilot-v1/manifest.json --out experiments/m1-baseline/report.json

Every number in the report is computed here from the feature file. Nothing is
hard-coded, and an analysis the data cannot support is recorded as such.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import time
from collections import Counter
from importlib.metadata import version
from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix, recall_score

from artist_hand.datasets.manifest import DatasetManifest
from artist_hand.evaluation.nested import (
    Incomplete,
    InsufficientDataError,
    bootstrap_intervals,
    choose_c,
    filter_classes,
    make_model,
    nested_predict,
    permutation_scores,
    scores,
)
from artist_hand.features.handcrafted import COLOUR, TEXTURE

REPO_ROOT = Path(__file__).resolve().parents[2]


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def _columns(names: list[str], family: tuple[str, ...]) -> list[int]:
    wanted = {f"{n}__mean" for n in family} | {f"{n}__std" for n in family}
    return [i for i, name in enumerate(names) if name in wanted]


def classification_task(
    x,
    labels,
    groups,
    ids,
    config,
    *,
    permute: bool,
    n_jobs: int,
    cache=None,
    deadline=None,
    factory=make_model,
) -> dict:
    """One prespecified analysis: class filter, nested CV, intervals, optional permutation."""
    mask, dropped = filter_classes(labels, config["min_paintings_per_class"])
    x, y, groups, ids = x[mask], labels[mask], groups[mask], ids[mask]
    result: dict = {
        "n_paintings": int(len(y)),
        "n_independent_groups": int(len(np.unique(groups))),
        "classes": {str(k): int(v) for k, v in sorted(Counter(y.tolist()).items())},
        "classes_dropped_too_few_paintings": dropped,
    }
    settings = dict(grid=config["c_grid"], outer=config["outer_folds"], inner=config["inner_folds"])
    if permute and factory is not make_model:
        raise NotImplementedError("permutation tests use the default model")
    if factory is not make_model:
        settings["factory"] = factory
    try:
        primary = nested_predict(x, y, groups, seed=config["primary_seed"], **settings)
    except InsufficientDataError as error:
        result["status"] = "insufficient_data"
        result["reason"] = str(error)
        return result
    names = sorted(result["classes"])
    result["status"] = "computed"
    result["chance_balanced_accuracy"] = 1.0 / len(names)
    result["primary"] = {
        "seed": config["primary_seed"],
        **scores(y, primary.predictions),
        "interval_95": bootstrap_intervals(
            y,
            primary.predictions,
            resamples=config["bootstrap_resamples"],
            seed=config["bootstrap_seed"],
        ),
        "per_class_recall": dict(
            zip(
                names,
                recall_score(y, primary.predictions, labels=names, average=None).tolist(),
                strict=True,
            )
        ),
        "confusion_matrix": {
            "labels": names,
            "rows_true_columns_predicted": confusion_matrix(
                y, primary.predictions, labels=names
            ).tolist(),
        },
        "chosen_c_per_fold": primary.chosen_c,
        "fold_of_each_painting": dict(zip(ids.tolist(), primary.fold.tolist(), strict=True)),
    }
    repeats = []
    for seed in config["repeat_seeds"]:
        run = nested_predict(x, y, groups, seed=seed, **settings)
        repeats.append({"seed": seed, **scores(y, run.predictions)})
    result["repeats"] = repeats
    every = [result["primary"]["balanced_accuracy"]] + [r["balanced_accuracy"] for r in repeats]
    result["balanced_accuracy_over_seeds"] = {
        "mean": float(np.mean(every)),
        "min": float(np.min(every)),
        "max": float(np.max(every)),
    }
    if permute:
        null = permutation_scores(
            x,
            y,
            groups,
            seed=config["primary_seed"],
            permutations=config["permutations"],
            rng_seed=config["permutation_seed"],
            n_jobs=n_jobs,
            cache=cache,
            deadline=deadline,
            **settings,
        )
        observed = result["primary"]["balanced_accuracy"]
        result["permutation_test"] = {
            "permutations": len(null),
            "null_mean": float(np.mean(null)),
            "null_95th_percentile": float(np.percentile(null, 95)),
            "p_value": float((1 + sum(v >= observed for v in null)) / (len(null) + 1)),
            "smallest_attainable_p": 1.0 / (len(null) + 1),
        }
    return result


def cross_institution(x, artists, institutions, groups, config) -> dict:
    """Train on one institution, test on the other. Descriptive only."""
    train = institutions == config["train_institution"]
    test = institutions == config["test_institution"]
    keep, dropped = filter_classes(artists[train], config["min_paintings_per_class"])
    x_train, y_train, g_train = x[train][keep], artists[train][keep], groups[train][keep]
    classes = np.unique(y_train)
    in_scope = test & np.isin(artists, classes)
    result = {
        "train_institution": config["train_institution"],
        "test_institution": config["test_institution"],
        "train_classes": {str(k): int(v) for k, v in sorted(Counter(y_train.tolist()).items())},
        "train_classes_dropped": dropped,
        "test_classes": {
            str(k): int(v) for k, v in sorted(Counter(artists[in_scope].tolist()).items())
        },
        "n_test_paintings": int(in_scope.sum()),
    }
    if len(classes) < 2 or in_scope.sum() == 0:
        result["status"] = "insufficient_data"
        return result
    if set(groups[train]) & set(groups[in_scope]):
        raise AssertionError("group leakage between institutions")
    c = choose_c(
        x_train, y_train, g_train, config["c_grid"], config["inner_folds"], config["primary_seed"]
    )
    predicted = make_model(c).fit(x_train, y_train).predict(x[in_scope])
    truth = artists[in_scope]
    result.update(
        status="computed",
        chosen_c=c,
        chance_balanced_accuracy=1.0 / len(classes),
        n_correct=int((predicted == truth).sum()),
        accuracy=float((predicted == truth).mean()),
        note=(
            "Too few test paintings for an interval-based claim. Balanced accuracy is over "
            "the classes present in the test set."
        ),
        **scores(truth, predicted),
    )
    return result


def run(
    features_path: Path,
    manifest_path: Path,
    config: dict,
    n_jobs: int,
    cache_dir: Path | None = None,
    deadline: float | None = None,
) -> dict:
    manifest = DatasetManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
    data = np.load(features_path)
    if str(data["manifest_hash"]) != manifest.content_hash():
        raise RuntimeError("feature file was not extracted from this manifest")
    pooled, colour = data["pooled"], data["global_colour"]
    artists = data["artist_key"].astype(str)
    institutions = data["institution"].astype(str)
    groups, ids = data["group_id"].astype(str), data["artwork_id"].astype(str)
    names = data["pooled_names"].astype(str).tolist()
    texture, colour_columns = _columns(names, TEXTURE), _columns(names, COLOUR)
    rijks = institutions == config["train_institution"]

    def task(x, labels, mask=None, permute=None):
        if mask is None:
            mask = np.ones(len(labels), dtype=bool)
        cache = cache_dir / f"{permute}.json" if permute and cache_dir else None
        return classification_task(
            x[mask],
            labels[mask],
            groups[mask],
            ids[mask],
            config,
            permute=bool(permute),
            n_jobs=n_jobs,
            cache=cache,
            deadline=deadline,
        )

    # Resumable permutation tests run first, so a time limit stops before anything is reported.
    permuted = {
        "artist_all_features": task(pooled, artists, permute="artist_all_features"),
        "artist_within_rijksmuseum": task(
            pooled, artists, mask=rijks, permute="artist_within_rijksmuseum"
        ),
    }

    table: dict[str, dict[str, int]] = {}
    for artist, institution in zip(artists.tolist(), institutions.tolist(), strict=True):
        table.setdefault(artist, {}).setdefault(institution, 0)
        table[artist][institution] += 1

    return {
        "experiment": config["experiment"],
        "provenance": {
            "git_commit": _git("rev-parse", "HEAD"),
            "git_worktree_clean": _git("status", "--porcelain") == "",
            "manifest_hash": manifest.content_hash(),
            "dataset_version": manifest.dataset_version,
            "features_sha256": hashlib.sha256(features_path.read_bytes()).hexdigest(),
            "python": platform.python_version(),
            "packages": {
                name: version(name)
                for name in ("numpy", "scipy", "scikit-learn", "scikit-image", "pillow")
            },
        },
        "config": config,
        "corpus": {
            "paintings_with_features": int(len(ids)),
            "skipped_too_few_patches": data["skipped_too_few_patches"].astype(str).tolist(),
            "paintings_by_artist_and_institution": dict(sorted(table.items())),
            "patches_per_painting": {
                "min": int(data["n_patches"].min()),
                "median": float(np.median(data["n_patches"])),
                "max": int(data["n_patches"].max()),
            },
        },
        "analyses": {
            "artist_all_features": permuted["artist_all_features"],
            "artist_global_colour_baseline": task(colour, artists),
            "artist_texture_only": task(pooled[:, texture], artists),
            "artist_colour_only": task(pooled[:, colour_columns], artists),
            "institution_from_all_features": task(pooled, institutions),
            "artist_within_rijksmuseum": permuted["artist_within_rijksmuseum"],
            "cross_institution": cross_institution(pooled, artists, institutions, groups, config),
        },
        "caveats": [
            "Research output, not an attribution or authentication result.",
            "Classes are small; read the intervals, not the point estimates.",
            "Source institutions differ in image processing and compression.",
            "Features describe texture at 1 to 4 mm and colour, not individual brush marks.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "configs" / "m1_baseline.json")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--cache", type=Path, help="directory for resumable permutation tests")
    parser.add_argument("--max-seconds", type=float, help="stop cleanly and resume on rerun")
    args = parser.parse_args(argv)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    deadline = time.monotonic() + args.max_seconds if args.max_seconds else None
    try:
        report = run(args.features, args.manifest, config, args.jobs, args.cache, deadline)
    except Incomplete as progress:
        print(f"not finished ({progress}); rerun to continue")
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    for name, analysis in report["analyses"].items():
        if analysis.get("status") != "computed":
            print(f"{name}: {analysis.get('status')}")
        elif "primary" in analysis:
            p = analysis["primary"]
            low, high = p["interval_95"]["balanced_accuracy"]
            print(
                f"{name}: balanced accuracy {p['balanced_accuracy']:.3f} "
                f"[{low:.3f}, {high:.3f}], chance {analysis['chance_balanced_accuracy']:.3f}"
            )
        else:
            print(f"{name}: {analysis['n_correct']}/{analysis['n_test_paintings']} correct")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
