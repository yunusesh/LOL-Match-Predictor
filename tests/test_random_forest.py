import pytest

from random_forest.decision_tree import DecisionTree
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


@pytest.mark.skip(reason="Needs a trained model (treeCount=101, maxDepth=12); enable after RandomForest.train")
def test_case_b_trained_model(d1_vector):
    pass
