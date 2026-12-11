import math
import random

import pytest

from draft_fixtures import E2_VECTOR
from random_forest.decision_tree import DecisionTree
from random_forest.evaluation import accuracy, evaluate, k_fold_accuracy
from random_forest.feature_vector import FeatureVector
from random_forest.historical_dataset import HistoricalDataset
from random_forest.random_forest import RandomForest
from random_forest.team_side import TeamSide
from random_forest.tree_node import TreeNode


def stub_tree(tree_id: int, vote: TeamSide) -> DecisionTree:
    return DecisionTree(
        tree_id=tree_id,
        max_depth=0,
        is_trained=True,
        root=TreeNode(predicted_class=vote),
    )


def make_case_a_forest() -> RandomForest:
    votes = [TeamSide.BLUE, TeamSide.BLUE, TeamSide.RED, TeamSide.BLUE, TeamSide.BLUE]
    return RandomForest(
        model_version="test",
        tree_count=5,
        is_model_loaded=True,
        trees=[stub_tree(i, vote) for i, vote in enumerate(votes)],
    )


def test_case_a_vote_share_becomes_probabilities(d1_vector):
    result = make_case_a_forest().predict(d1_vector)
    assert result.predicted_outcome == TeamSide.BLUE
    assert result.blue_win_probability == pytest.approx(0.80)
    assert result.red_win_probability == pytest.approx(0.20)
    assert result.confidence_score == pytest.approx(0.80)


def test_case_a_probabilities_sum_to_one(d1_vector):
    result = make_case_a_forest().predict(d1_vector)
    assert result.blue_win_probability + result.red_win_probability == pytest.approx(1.0)


def test_case_a_repeated_calls_are_identical(d1_vector):
    forest = make_case_a_forest()
    assert forest.predict(d1_vector) == forest.predict(d1_vector)


def test_case_b_trained_model(d1_vector, jungle_dataset):
    forest = RandomForest(model_version="test", tree_count=101, max_depth=12)
    forest.train(jungle_dataset, random.Random(42))
    r1 = forest.predict(d1_vector)
    r2 = forest.predict(d1_vector)

    assert len(forest.trees) == 101
    assert 0.0 <= r1.blue_win_probability <= 1.0
    assert 0.0 <= r1.red_win_probability <= 1.0
    assert r1.blue_win_probability + r1.red_win_probability == pytest.approx(1.0)
    expected = TeamSide.BLUE if r1.blue_win_probability > 0.5 else TeamSide.RED
    assert r1.predicted_outcome == expected
    assert r1 == r2


def test_train_learns_a_clear_pattern(jungle_dataset):
    split = jungle_dataset.split_data(0.8, random.Random(1))
    forest = RandomForest(model_version="test", tree_count=25)
    forest.train(split.training_data, random.Random(42))
    assert accuracy(forest, split.testing_data) >= 0.9


def test_k_fold_returns_one_score_per_fold(jungle_dataset):
    scores = k_fold_accuracy(
        jungle_dataset,
        lambda: RandomForest(model_version="test", tree_count=5),
        folds=4,
        rng=random.Random(42),
    )
    assert len(scores) == 4
    assert all(0.0 <= score <= 1.0 for score in scores)


def test_train_on_empty_dataset_raises():
    forest = RandomForest(model_version="test", tree_count=5)
    with pytest.raises(ValueError):
        forest.train(HistoricalDataset(feature_count=50))
    assert not forest.is_model_loaded


def test_saved_model_predicts_the_same_after_loading(tmp_path, d1_vector):
    forest = make_case_a_forest()
    path = str(tmp_path / "model.pkl")
    forest.save_model(path)
    loaded = RandomForest(model_version="", tree_count=0)
    assert loaded.load_model(path)
    assert loaded == forest
    assert loaded.predict(d1_vector) == forest.predict(d1_vector)


def test_load_missing_or_corrupt_model_returns_false(tmp_path):
    forest = RandomForest(model_version="test", tree_count=5)
    corrupt = tmp_path / "corrupt.pkl"
    corrupt.write_bytes(b"not a model")
    assert not forest.load_model(str(tmp_path / "missing.pkl"))
    assert not forest.load_model(str(corrupt))
    assert not forest.is_model_loaded


def test_calibration_shrinks_the_lead_by_picks_known(d1_vector):
    forest = make_case_a_forest()
    forest.calibration_scale = 0.2
    complete = forest.predict(d1_vector)
    six_picks = forest.predict(FeatureVector(list(E2_VECTOR)))
    empty = forest.predict(FeatureVector([-1.0] * 50))

    assert complete.blue_win_probability == pytest.approx(0.56)
    assert complete.red_win_probability == pytest.approx(0.44)
    assert six_picks.blue_win_probability == pytest.approx(0.536)
    assert empty.blue_win_probability == pytest.approx(0.5)
    assert complete.predicted_outcome == six_picks.predicted_outcome == TeamSide.BLUE


def test_calibrate_improves_log_loss_and_keeps_winners(m20):
    forest = make_case_a_forest()
    before = evaluate(forest, m20)
    forest.calibrate(m20, random.Random(42))
    after = evaluate(forest, m20)
    assert 0.0 < forest.calibration_scale < 1.0
    assert after.log_loss < before.log_loss
    assert after.accuracy == before.accuracy


def test_evaluate_reports_log_loss_and_calibration(m20):
    result = evaluate(make_case_a_forest(), m20, groups=1)
    assert result.accuracy == pytest.approx(11 / 20)
    assert result.log_loss == pytest.approx(-(11 * math.log(0.8) + 9 * math.log(0.2)) / 20)
    assert len(result.calibration) == 1
    assert result.calibration[0].matches == 20
    assert result.calibration[0].average_confidence == pytest.approx(0.8)
    assert result.calibration[0].accuracy == pytest.approx(11 / 20)
