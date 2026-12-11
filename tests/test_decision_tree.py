import random

import numpy as np
import pytest

from random_forest.decision_tree import DecisionTree, _find_best_split
from random_forest.feature_vector import FeatureVector
from random_forest.historical_dataset import HistoricalDataset
from random_forest.team_side import TeamSide
from random_forest.tree_node import TreeNode


def make_t1() -> DecisionTree:
    right = TreeNode(
        feature_id=35,
        threshold=110.0,
        left=TreeNode(predicted_class=TeamSide.BLUE),
        right=TreeNode(predicted_class=TeamSide.RED),
    )
    root = TreeNode(
        feature_id=5,
        threshold=200.0,
        left=TreeNode(predicted_class=TeamSide.RED),
        right=right,
    )
    return DecisionTree(tree_id=1, max_depth=2, is_trained=True, root=root)


def with_feature(vector: FeatureVector, index: int, value: float) -> FeatureVector:
    features = list(vector.features)
    features[index] = value
    return FeatureVector(features)


def test_v1_goes_right_then_left_to_blue(d1_vector):
    assert make_t1().predict(d1_vector) == TeamSide.BLUE


def test_v2_goes_left_to_red(d1_vector):
    assert make_t1().predict(with_feature(d1_vector, 5, 64.0)) == TeamSide.RED


def test_v3_goes_right_then_right_to_red(d1_vector):
    assert make_t1().predict(with_feature(d1_vector, 35, 268.0)) == TeamSide.RED


def test_v4_on_threshold_goes_left_to_red(d1_vector):
    assert make_t1().predict(with_feature(d1_vector, 5, 200.0)) == TeamSide.RED


def test_predict_does_not_modify_vector(d1_vector):
    before = list(d1_vector.features)
    make_t1().predict(d1_vector)
    assert d1_vector.features == before


def leaves_with_depth(node: TreeNode, depth: int = 0) -> list[tuple[TreeNode, int]]:
    if node.is_leaf():
        return [(node, depth)]
    return leaves_with_depth(node.left, depth + 1) + leaves_with_depth(node.right, depth + 1)


def test_train_respects_max_depth_and_stores_leaf_counts(jungle_dataset):
    tree = DecisionTree(tree_id=1, max_depth=3, min_samples_split=2)
    tree.train(jungle_dataset, random.Random(42))
    leaves = leaves_with_depth(tree.get_root())

    assert tree.is_trained
    assert len(leaves) > 1
    assert max(depth for _, depth in leaves) <= 3
    assert sum(leaf.blue_count + leaf.red_count for leaf, _ in leaves) == len(jungle_dataset.records)
    for leaf, _ in leaves:
        blue_leads = leaf.blue_count > leaf.red_count
        assert leaf.predicted_class == (TeamSide.BLUE if blue_leads else TeamSide.RED)


def test_best_split_separates_the_classes():
    features = np.array([[7.0, 10.0], [7.0, 20.0], [7.0, 30.0], [7.0, 40.0]])
    blue_won = np.array([True, True, False, False])
    assert _find_best_split(features, blue_won, [0, 1]) == (1, 25.0)
    assert _find_best_split(features, blue_won, [0]) is None


def test_train_on_empty_dataset_raises():
    with pytest.raises(ValueError):
        DecisionTree(tree_id=1, max_depth=3).train(HistoricalDataset(feature_count=50))
