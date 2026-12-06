from random_forest.decision_tree import DecisionTree
from random_forest.feature_vector import FeatureVector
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
