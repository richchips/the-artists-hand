"""Evaluation tests on SYNTHETIC feature tables (Gaussian blobs and noise)."""

import numpy as np
import pytest

from artist_hand.evaluation import nested as n

GRID = [0.1, 1.0]


def blobs(per_class=12, classes=3, separation=6.0, seed=0, per_group=1):
    rng = np.random.default_rng(seed)
    x, y, g = [], [], []
    for c in range(classes):
        centre = np.zeros(5)
        centre[c] = separation
        for i in range(per_class):
            for _ in range(per_group):
                x.append(centre + rng.normal(size=5))
                y.append(f"artist-{c}")
                g.append(f"painting-{c}-{i}")
    return np.array(x), np.array(y), np.array(g)


def test_separable_classes_are_recovered():
    x, y, g = blobs()
    run = n.nested_predict(x, y, g, grid=GRID, outer=4, inner=3, seed=0)
    assert n.scores(y, run.predictions)["balanced_accuracy"] > 0.95
    assert set(run.fold) == {0, 1, 2, 3} and len(run.chosen_c) == 4


def test_noise_gives_chance_level_and_a_large_p_value():
    x, y, g = blobs(separation=0.0)
    run = n.nested_predict(x, y, g, grid=GRID, outer=4, inner=3, seed=0)
    observed = n.scores(y, run.predictions)["balanced_accuracy"]
    assert observed < 0.6
    null = n.permutation_scores(
        x, y, g, grid=GRID, outer=4, inner=3, seed=0, permutations=20, rng_seed=0
    )
    assert (1 + sum(v >= observed for v in null)) / 21 > 0.05


def test_results_are_deterministic_and_independent_of_parallelism():
    x, y, g = blobs(separation=1.0)
    a = n.nested_predict(x, y, g, grid=GRID, outer=4, inner=3, seed=3)
    b = n.nested_predict(x, y, g, grid=GRID, outer=4, inner=3, seed=3)
    assert np.array_equal(a.predictions, b.predictions) and np.array_equal(a.fold, b.fold)
    kwargs = dict(grid=GRID, outer=4, inner=3, seed=0, permutations=6, rng_seed=1)
    assert n.permutation_scores(x, y, g, **kwargs) == n.permutation_scores(x, y, g, n_jobs=2, **kwargs)


def test_images_of_one_painting_never_straddle_a_fold():
    x, y, g = blobs(per_class=8, per_group=3)
    run = n.nested_predict(x, y, g, grid=GRID, outer=4, inner=3, seed=0)
    for group in np.unique(g):
        assert len(set(run.fold[g == group])) == 1


def test_leakage_inflates_only_when_grouping_is_ignored():
    """Duplicated rows with random labels: grouped CV stays at chance, ungrouped does not."""
    rng = np.random.default_rng(5)
    base = rng.normal(size=(36, 40))
    labels = np.repeat(np.array(["a", "b", "c"]), 12)
    x, y = np.vstack([base, base, base]), np.tile(labels, 3)
    grouped = np.tile(np.array([f"p{i}" for i in range(36)]), 3)
    ungrouped = np.array([f"row{i}" for i in range(108)])
    honest = n.nested_predict(x, y, grouped, grid=[10.0], outer=4, inner=3, seed=0)
    leaky = n.nested_predict(x, y, ungrouped, grid=[10.0], outer=4, inner=3, seed=0)
    assert n.scores(y, honest.predictions)["balanced_accuracy"] < 0.6
    assert n.scores(y, leaky.predictions)["balanced_accuracy"] > 0.9


def test_small_classes_are_dropped_and_reported():
    labels = np.array(["a"] * 6 + ["b"] * 5 + ["c"] * 2)
    mask, dropped = n.filter_classes(labels, 5)
    assert mask.sum() == 11 and dropped == {"c": 2}


def test_insufficient_data_is_an_error_not_a_number():
    x, y, g = blobs(per_class=3, classes=2)
    with pytest.raises(n.InsufficientDataError, match="fewer than 5 folds"):
        n.nested_predict(x, y, g, grid=GRID, outer=5, inner=3, seed=0)
    with pytest.raises(n.InsufficientDataError, match="fewer than two classes"):
        n.check_sufficient(np.array(["a"] * 9), np.arange(9), 3)


def test_independent_units_are_counted_by_group_not_row():
    x, y, g = blobs(per_class=2, classes=2, per_group=10)
    with pytest.raises(n.InsufficientDataError):
        n.nested_predict(x, y, g, grid=GRID, outer=4, inner=3, seed=0)


def test_bootstrap_interval_brackets_the_estimate():
    x, y, g = blobs(separation=1.5)
    run = n.nested_predict(x, y, g, grid=GRID, outer=4, inner=3, seed=0)
    estimate = n.scores(y, run.predictions)["balanced_accuracy"]
    low, high = n.bootstrap_intervals(y, run.predictions, resamples=300, seed=0)["balanced_accuracy"]
    assert low <= estimate <= high and high - low > 0


def test_scaler_is_inside_the_pipeline():
    model = n.make_model(1.0)
    assert [name for name, _ in model.steps] == ["standardscaler", "logisticregression"]


@pytest.mark.parametrize("seed", range(5))
def test_folds_are_exactly_stratified_even_for_the_smallest_class(seed):
    y = np.array(["a"] * 5 + ["b"] * 18 + ["c"] * 9)
    g = np.array([f"p{i}" for i in range(len(y))])
    folds = n.stratified_group_folds(y, g, 5, seed)
    seen = np.concatenate([test for _, test in folds])
    assert sorted(seen.tolist()) == list(range(len(y)))
    for train, test in folds:
        assert not set(g[train]) & set(g[test])
        assert (y[test] == "a").sum() == 1 and (y[train] == "a").sum() == 4
        assert (y[test] == "b").sum() in (3, 4) and (y[test] == "c").sum() in (1, 2)
        assert 6 <= len(test) <= 7


def test_minimum_class_size_supports_the_prespecified_design():
    """Five paintings per class is enough for 5 outer and 4 inner folds."""
    x, y, g = blobs(per_class=5, classes=3)
    run = n.nested_predict(x, y, g, grid=GRID, outer=5, inner=4, seed=0)
    assert set(run.fold) == {0, 1, 2, 3, 4}


def test_a_group_with_two_labels_is_rejected():
    with pytest.raises(ValueError, match="single label"):
        n.stratified_group_folds(np.array(["a", "b"]), np.array(["p", "p"]), 2, 0)


def test_permutation_test_resumes_from_cache_with_identical_result(tmp_path):
    x, y, g = blobs(separation=1.0)
    kwargs = dict(grid=GRID, outer=4, inner=3, seed=0, permutations=6, rng_seed=1)
    whole = n.permutation_scores(x, y, g, **kwargs)
    cache = tmp_path / "null.json"
    with pytest.raises(n.Incomplete):
        n.permutation_scores(x, y, g, cache=cache, deadline=0.0, **kwargs)
    assert n.permutation_scores(x, y, g, cache=cache, **kwargs) == whole
    # Complete cache: returned without computing, even with the deadline already passed.
    assert n.permutation_scores(x, y, g, cache=cache, deadline=0.0, **kwargs) == whole
    # A cache made from different inputs is ignored, so it is recomputed (and times out here).
    other_x, _, _ = blobs(separation=1.0, seed=9)
    with pytest.raises(n.Incomplete):
        n.permutation_scores(other_x, y, g, cache=cache, deadline=0.0, **kwargs)


CONFIG = {"min_paintings_per_class": 5, "c_grid": GRID, "inner_folds": 3, "primary_seed": 0,
          "bootstrap_resamples": 200, "bootstrap_seed": 0}


def _three_museums(shift):
    """Blobs split over three synthetic institutions; ``shift`` moves one of them."""
    x, y, g = blobs(per_class=18, classes=3, separation=5.0)
    institutions = np.array([f"museum-{i % 3}" for i in range(len(y))])
    x = x.copy()
    x[institutions == "museum-2", 3] += shift
    return x, y, institutions, g


def test_leave_one_institution_out_recovers_artists_when_museums_agree():
    from artist_hand.evaluation.followup import leave_one_institution_out

    result = leave_one_institution_out(*_three_museums(0.0), CONFIG)
    assert result["status"] == "computed" and result["pooled"]["n_paintings"] == 54
    assert result["pooled"]["balanced_accuracy"] > 0.95
    assert set(result["by_held_out_institution"]) == {"museum-0", "museum-1", "museum-2"}


def test_leave_one_institution_out_reports_insufficient_training_data():
    from artist_hand.evaluation.followup import leave_one_institution_out

    x, y, institutions, g = _three_museums(0.0)
    few = np.concatenate([np.flatnonzero(institutions == "museum-0"),
                          np.flatnonzero(institutions != "museum-0")[:3]])
    result = leave_one_institution_out(x[few], y[few], institutions[few], g[few], CONFIG)
    held = result["by_held_out_institution"]
    assert held["museum-0"]["status"] == "insufficient_data"


def test_residualise_removes_linear_dependence_and_drops_covariates():
    rng = np.random.default_rng(0)
    z = rng.normal(size=(60, 2))
    signal = rng.normal(size=(60, 3))
    features = signal + z @ np.array([[2.0, -1.0, 0.5], [0.0, 3.0, 1.0]]) + 7.0
    step = n.Residualise(2).fit(np.hstack([features, z]))
    out = step.transform(np.hstack([features, z]))
    assert out.shape == (60, 3)
    assert np.abs(np.corrcoef(np.hstack([out, z]).T)[:3, 3:]).max() < 1e-8
    assert np.abs(out.mean(axis=0)).max() < 1e-8


def test_residualise_is_fitted_on_training_rows_only():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(40, 4))
    step = n.Residualise(1).fit(x[:20])
    before = step.coef_.copy()
    step.transform(x[20:])
    assert np.array_equal(before, step.coef_)


def test_residualised_model_defeats_a_label_carried_only_by_a_covariate():
    """Labels predictable from the covariate alone: plain model wins, residualised does not."""
    rng = np.random.default_rng(2)
    y = np.repeat(np.array(["a", "b", "c"]), 16)
    g = np.array([f"p{i}" for i in range(len(y))])
    covariate = (np.repeat(np.arange(3.0), 16) * 4 + rng.normal(size=len(y)))[:, None]
    features = covariate @ rng.normal(size=(1, 6)) + rng.normal(size=(len(y), 6)) * 0.3
    x = np.hstack([features, covariate])
    plain = n.nested_predict(features, y, g, grid=GRID, outer=4, inner=3, seed=0)
    controlled = n.nested_predict(
        x, y, g, grid=GRID, outer=4, inner=3, seed=0, factory=n.residualised_model(1)
    )
    assert n.scores(y, plain.predictions)["balanced_accuracy"] > 0.8
    assert n.scores(y, controlled.predictions)["balanced_accuracy"] < 0.6
