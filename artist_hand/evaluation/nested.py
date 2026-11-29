"""Nested, grouped, stratified cross-validation with painting-level statistics."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


class InsufficientDataError(ValueError):
    """The data cannot support the requested validation. Report it; do not work around it."""


def make_model(c: float):
    """Scaler and classifier in one pipeline, so both are fitted on training folds only."""
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(C=c, class_weight="balanced", max_iter=5000),
    )


class Residualise(BaseEstimator, TransformerMixin):
    """Remove what the last ``n_covariates`` columns linearly explain in the others.

    Fitted on training rows only (it is a pipeline step); the covariate columns
    are dropped from the output (decision 0005).
    """

    def __init__(self, n_covariates: int) -> None:
        self.n_covariates = n_covariates

    def _split(self, x):
        k = self.n_covariates
        design = np.column_stack([np.ones(len(x)), x[:, -k:]])
        return x[:, :-k], design

    def fit(self, x, y=None):
        features, design = self._split(np.asarray(x, dtype=float))
        self.coef_, *_ = np.linalg.lstsq(design, features, rcond=None)
        return self

    def transform(self, x):
        features, design = self._split(np.asarray(x, dtype=float))
        return features - design @ self.coef_


def residualised_model(n_covariates: int):
    """Model factory whose input carries ``n_covariates`` trailing covariate columns."""

    def factory(c: float):
        return make_pipeline(
            Residualise(n_covariates),
            StandardScaler(),
            LogisticRegression(C=c, class_weight="balanced", max_iter=5000),
        )

    return factory


def filter_classes(labels: np.ndarray, minimum: int) -> tuple[np.ndarray, dict[str, int]]:
    """Boolean mask of rows whose class has at least ``minimum`` members, and what was dropped."""
    names, counts = np.unique(labels, return_counts=True)
    keep = {str(n) for n, c in zip(names, counts, strict=True) if c >= minimum}
    dropped = {str(n): int(c) for n, c in zip(names, counts, strict=True) if c < minimum}
    return np.isin(labels, sorted(keep)), dropped


def check_sufficient(labels: np.ndarray, groups: np.ndarray, folds: int) -> None:
    names = np.unique(labels)
    if len(names) < 2:
        raise InsufficientDataError("fewer than two classes have enough paintings")
    for name in names:
        independent = len(np.unique(groups[labels == name]))
        if independent < folds:
            raise InsufficientDataError(
                f"class {str(name)!r} has {independent} independent paintings, "
                f"fewer than {folds} folds"
            )


def stratified_group_folds(
    y: np.ndarray, groups: np.ndarray, n_splits: int, seed: int
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Exactly stratified grouped folds, as (train, test) index pairs.

    Each class's groups are shuffled and dealt round-robin, so every fold holds
    either floor(n/k) or ceil(n/k) groups of a class with n groups. scikit-learn's
    StratifiedGroupKFold only approximates this and can leave a fold with no
    member of a small class (see the amendment in decision 0003).
    """
    rng = np.random.default_rng(seed)
    unique_groups, first, inverse = np.unique(groups, return_index=True, return_inverse=True)
    group_label = y[first]
    if np.any(y != group_label[inverse]):
        raise ValueError("every group must carry a single label")
    group_fold = np.empty(len(unique_groups), dtype=int)
    sizes = np.zeros(n_splits, dtype=int)
    for label in np.unique(group_label):
        members = rng.permutation(np.flatnonzero(group_label == label))
        order = sorted(range(n_splits), key=lambda fold: (sizes[fold], rng.random()))
        for position, member in enumerate(members):
            fold = order[position % n_splits]
            group_fold[member] = fold
            sizes[fold] += 1
    row_fold = group_fold[inverse]
    rows = np.arange(len(y))
    return [(rows[row_fold != fold], rows[row_fold == fold]) for fold in range(n_splits)]


def _assert_disjoint(groups: np.ndarray, train: np.ndarray, test: np.ndarray) -> None:
    shared = set(groups[train]) & set(groups[test])
    if shared:
        raise AssertionError(f"group leakage across folds: {sorted(shared)[:3]}")


def choose_c(x, y, groups, grid, folds: int, seed: int, factory=make_model) -> float:
    """Pick C by inner grouped CV on balanced accuracy; ties go to the stronger penalty."""
    check_sufficient(y, groups, folds)
    splits = stratified_group_folds(y, groups, folds, seed)
    best_c, best_score = None, -np.inf
    for c in sorted(grid):
        predicted = np.empty(len(y), dtype=y.dtype)
        for train, test in splits:
            _assert_disjoint(groups, train, test)
            predicted[test] = factory(c).fit(x[train], y[train]).predict(x[test])
        score = balanced_accuracy_score(y, predicted)
        if score > best_score + 1e-12:
            best_c, best_score = c, score
    return float(best_c)


@dataclass
class NestedResult:
    predictions: np.ndarray
    fold: np.ndarray
    chosen_c: list[float]


def nested_predict(
    x, y, groups, *, grid, outer: int, inner: int, seed: int, factory=make_model
) -> NestedResult:
    """Out-of-fold predictions. Every fitted quantity comes from training paintings only."""
    check_sufficient(y, groups, outer)
    predictions = np.empty(len(y), dtype=y.dtype)
    fold = np.full(len(y), -1)
    chosen = []
    for index, (train, test) in enumerate(stratified_group_folds(y, groups, outer, seed)):
        _assert_disjoint(groups, train, test)
        c = choose_c(x[train], y[train], groups[train], grid, inner, seed * 1000 + index, factory)
        predictions[test] = factory(c).fit(x[train], y[train]).predict(x[test])
        fold[test] = index
        chosen.append(c)
    return NestedResult(predictions, fold, chosen)


def scores(y: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    return {
        "balanced_accuracy": float(balanced_accuracy_score(y, predicted)),
        "macro_f1": float(f1_score(y, predicted, average="macro", zero_division=0)),
    }


def bootstrap_intervals(y, predicted, *, resamples: int, seed: int) -> dict[str, list[float]]:
    """95% percentile intervals, resampling paintings with replacement within each class."""
    rng = np.random.default_rng(seed)
    by_class = [np.flatnonzero(y == name) for name in np.unique(y)]
    draws = {"balanced_accuracy": [], "macro_f1": []}
    for _ in range(resamples):
        index = np.concatenate([rng.choice(rows, size=len(rows)) for rows in by_class])
        for key, value in scores(y[index], predicted[index]).items():
            draws[key].append(value)
    return {key: np.percentile(values, [2.5, 97.5]).tolist() for key, values in draws.items()}


def _permuted_run(x, shuffled, groups, grid, outer, inner, seed) -> float:
    run = nested_predict(x, shuffled, groups, grid=grid, outer=outer, inner=inner, seed=seed)
    return float(balanced_accuracy_score(shuffled, run.predictions))


class Incomplete(RuntimeError):
    """A resumable computation ran out of time. Rerun to continue from its cache."""


def permutation_scores(
    x,
    y,
    groups,
    *,
    grid,
    outer,
    inner,
    seed,
    permutations,
    rng_seed,
    n_jobs=1,
    cache: Path | None = None,
    deadline: float | None = None,
) -> list[float]:
    """Balanced accuracy of the full nested procedure under permuted labels.

    Labels are permuted between groups, so a group's paintings keep a common
    label. All permutations are drawn first from one generator, so the result
    does not depend on ``n_jobs`` or on how many runs it took. With ``cache``,
    finished permutations are stored and reused; the cache is tied to the exact
    inputs by a fingerprint. Raises Incomplete when ``deadline`` (a
    ``time.monotonic`` value) passes first.
    """
    rng = np.random.default_rng(rng_seed)
    unique_groups, first = np.unique(groups, return_index=True)
    group_label = y[first]
    position = {g: i for i, g in enumerate(unique_groups)}
    rows = np.array([position[g] for g in groups])
    shuffles = [rng.permutation(group_label)[rows] for _ in range(permutations)]

    digest = hashlib.sha256()
    for part in (np.ascontiguousarray(x).tobytes(), "|".join(y), "|".join(groups)):
        digest.update(part if isinstance(part, bytes) else part.encode("utf-8"))
    digest.update(json.dumps([sorted(grid), outer, inner, seed, permutations, rng_seed]).encode())
    fingerprint = digest.hexdigest()

    done: list[float] = []
    if cache is not None and cache.exists():
        stored = json.loads(cache.read_text(encoding="utf-8"))
        if stored.get("fingerprint") == fingerprint:
            done = stored["scores"]
    step = max(1, n_jobs) * 4
    while len(done) < permutations:
        if deadline is not None and time.monotonic() > deadline:
            raise Incomplete(f"{len(done)} of {permutations} permutations done")
        batch = shuffles[len(done) : len(done) + step]
        done += Parallel(n_jobs=n_jobs)(
            delayed(_permuted_run)(x, shuffled, groups, grid, outer, inner, seed)
            for shuffled in batch
        )
        if cache is not None:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(
                json.dumps({"fingerprint": fingerprint, "scores": done}), encoding="utf-8"
            )
    return done
