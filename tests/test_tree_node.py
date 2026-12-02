from random_forest.feature_vector import FeatureVector
from random_forest.team_side import TeamSide
from random_forest.tree_node import TreeNode


def make_n1():
    left = TreeNode(predicted_class=TeamSide.RED)
    right = TreeNode(predicted_class=TeamSide.BLUE)
    n1 = TreeNode(feature_id=30, threshold=100.0, left=left, right=right)
    return n1, left, right


def with_feature(vector: FeatureVector, index: int, value: float) -> FeatureVector:
    features = list(vector.features)
    features[index] = value
    return FeatureVector(features)


def test_value_below_threshold_goes_left(d1_vector):
    n1, left, _ = make_n1()
    assert n1.evaluate(d1_vector) is left


def test_value_above_threshold_goes_right(d1_vector):
    n1, _, right = make_n1()
    assert n1.evaluate(with_feature(d1_vector, 30, 104.0)) is right


def test_value_equal_to_threshold_goes_left(d1_vector):
    n1, left, _ = make_n1()
    assert n1.evaluate(with_feature(d1_vector, 30, 100.0)) is left


def test_leaf_returns_itself(d1_vector):
    _, left, _ = make_n1()
    assert left.evaluate(d1_vector) is left
