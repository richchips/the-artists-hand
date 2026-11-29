"""Cross-museum follow-up on a multi-institution corpus (decision 0004).

    python -m artist_hand.evaluation.followup --features data/features/pilot-v2.npz \\
        --manifest datasets/pilot-v2/manifest.json \\
        --out experiments/m2-cross-museum-followup/report.json --cache data/features/m2-permutations
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import time
from collections import Counter
from importlib.metadata import version
from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix

from artist_hand.datasets.manifest import DatasetManifest
from artist_hand.evaluation.m1 import REPO_ROOT, _columns, _git, classification_task
from artist_hand.evaluation.nested import (
    Incomplete,
    bootstrap_intervals,
    choose_c,
    filter_classes,
    make_model,
    scores,
)
from artist_hand.features.handcrafted import COLOUR, TEXTURE


def _counts(values) -> dict[str, int]:
    return {str(k): int(v) for k, v in sorted(Counter(np.asarray(values).tolist()).items())}


def leave_one_institution_out(
    x, artists, institutions, groups, config, factory=make_model
) -> dict:
    """Predict each institution's paintings from a model trained on the others."""
    held_out: dict[str, dict] = {}
    truth, predicted = [], []
    for name in sorted(set(institutions.tolist())):
        train = institutions != name
        keep, dropped = filter_classes(artists[train], config["min_paintings_per_class"])
        x_train, y_train, g_train = x[train][keep], artists[train][keep], groups[train][keep]
        classes = np.unique(y_train)
        test = (institutions == name) & np.isin(artists, classes)
        entry: dict = {
            "train_classes": _counts(y_train),
            "train_classes_dropped": dropped,
            "test_classes": _counts(artists[test]),
            "n_test_paintings": int(test.sum()),
        }
        if len(classes) < 2 or not test.any():
            entry["status"] = "insufficient_data"
            held_out[name] = entry
            continue
        if set(groups[train]) & set(groups[test]):
            raise AssertionError("group leakage between institutions")
        grid, inner, seed = config["c_grid"], config["inner_folds"], config["primary_seed"]
        c = choose_c(x_train, y_train, g_train, grid, inner, seed, factory)
        guess = factory(c).fit(x_train, y_train).predict(x[test])
        entry.update(
            status="computed",
            chosen_c=c,
            n_correct=int((guess == artists[test]).sum()),
            chance_accuracy=1.0 / len(classes),
            correct_by_artist={
                str(a): f"{int(((guess == a) & (artists[test] == a)).sum())}/"
                f"{int((artists[test] == a).sum())}"
                for a in np.unique(artists[test])
            },
        )
        held_out[name] = entry
        truth.append(artists[test])
        predicted.append(guess)
    result: dict = {"by_held_out_institution": held_out}
    if not truth:
        result["status"] = "insufficient_data"
        return result
    y, guess = np.concatenate(truth), np.concatenate(predicted)
    names = sorted(set(y.tolist()))
    result.update(
        status="computed",
        pooled={
            "n_paintings": int(len(y)),
            "classes": _counts(y),
            "chance_balanced_accuracy": 1.0 / len(names),
            "n_correct": int((guess == y).sum()),
            **scores(y, guess),
            "interval_95": bootstrap_intervals(
                y, guess, resamples=config["bootstrap_resamples"], seed=config["bootstrap_seed"]
            ),
            "confusion_matrix": {
                "labels": names,
                "rows_true_columns_predicted": confusion_matrix(y, guess, labels=names).tolist(),
            },
            "note": (
                "Each painting is predicted by a model that never saw its institution. The "
                "interval treats the three fitted models as fixed."
            ),
        },
    )
    return result


def run(features_path, manifest_path, config, n_jobs, cache_dir, deadline) -> dict:
    manifest = DatasetManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
    data = np.load(features_path)
    if str(data["manifest_hash"]) != manifest.content_hash():
        raise RuntimeError("feature file was not extracted from this manifest")
    pooled, colour, trivial = data["pooled"], data["global_colour"], data["trivial"]
    artists = data["artist_key"].astype(str)
    institutions = data["institution"].astype(str)
    groups, ids = data["group_id"].astype(str), data["artwork_id"].astype(str)
    names = data["pooled_names"].astype(str).tolist()

    def task(x, labels, mask=None, permute=None):
        if mask is None:
            mask = np.ones(len(labels), dtype=bool)
        cache = cache_dir / f"{permute}.json" if permute and cache_dir else None
        return classification_task(
            x[mask], labels[mask], groups[mask], ids[mask], config,
            permute=bool(permute), n_jobs=n_jobs, cache=cache, deadline=deadline,
        )  # fmt: skip

    # The resumable permutation test runs first, so a time limit stops before anything is reported.
    artist_all = task(pooled, artists, permute="artist_all_features")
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
            "features_sha256": hashlib.sha256(Path(features_path).read_bytes()).hexdigest(),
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
        },
        "analyses": {
            "artist_all_features": artist_all,
            "artist_global_colour_baseline": task(colour, artists),
            "artist_texture_only": task(pooled[:, _columns(names, TEXTURE)], artists),
            "artist_colour_only": task(pooled[:, _columns(names, COLOUR)], artists),
            "institution_from_all_features": task(pooled, institutions),
            "artist_from_trivial_values": task(trivial, artists),
            "institution_from_trivial_values": task(trivial, institutions),
            "artist_within_institution": {
                name: task(pooled, artists, mask=institutions == name)
                for name in sorted(set(institutions.tolist()))
            },
            "leave_one_institution_out": leave_one_institution_out(
                pooled, artists, institutions, groups, config
            ),
        },
        "caveats": [
            "Research output, not an attribution or authentication result.",
            "Follow-up planned after the M1 results were seen; 86 of these paintings were in M1.",
            "Classes are small; read the intervals, not the point estimates.",
            "Institutions differ in image processing; the Met images have no server-side resize.",
        ],
    }


def _line(name: str, analysis: dict) -> str:
    if analysis.get("status") != "computed":
        return f"{name}: {analysis.get('status')} ({analysis.get('reason', '')})"
    p = analysis["primary"]
    low, high = p["interval_95"]["balanced_accuracy"]
    return (
        f"{name}: balanced accuracy {p['balanced_accuracy']:.3f} [{low:.3f}, {high:.3f}], "
        f"chance {analysis['chance_balanced_accuracy']:.3f}, n={analysis['n_paintings']}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "configs" / "m2_followup.json")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--max-seconds", type=float)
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
        if name == "artist_within_institution":
            for institution, inner in analysis.items():
                print(_line(f"within {institution}", inner))
        elif name == "leave_one_institution_out":
            for institution, inner in analysis["by_held_out_institution"].items():
                print(
                    f"held out {institution}: "
                    f"{inner.get('n_correct', '-')}/{inner['n_test_paintings']} correct"
                )
            if analysis.get("status") == "computed":
                p = analysis["pooled"]
                low, high = p["interval_95"]["balanced_accuracy"]
                print(
                    f"leave-one-institution-out pooled: balanced accuracy "
                    f"{p['balanced_accuracy']:.3f} [{low:.3f}, {high:.3f}], "
                    f"chance {p['chance_balanced_accuracy']:.3f}, n={p['n_paintings']}"
                )
        else:
            print(_line(name, analysis))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
