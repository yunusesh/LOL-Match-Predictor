import copy
import random

import pytest

from controllers.prediction_controller import PredictionController
from draft_fixtures import D1_VECTOR, E2_VECTOR, make_slots
from model.current_draft_state import CurrentDraftState
from random_forest.decision_tree import DecisionTree
from random_forest.random_forest import RandomForest
from random_forest.team_side import TeamSide
from random_forest.tree_node import TreeNode

BANS = [157, 238, 234, 145, 111, 799, 59, 134, 110, 526]


def make_draft(last_pick: int) -> CurrentDraftState:
    blue, red = make_slots(last_pick=last_pick)
    picks = [s.champion_id for s in blue + red if s.champion_id != -1]
    return CurrentDraftState(
        id=1,
        current_turn=last_pick + 1,
        blue_team=blue,
        red_team=red,
        unavailable=BANS + picks,
        bans=list(BANS),
        is_complete=last_pick == 10,
    )


def stub_tree(tree_id: int, vote: TeamSide) -> DecisionTree:
    return DecisionTree(
        tree_id=tree_id,
        max_depth=0,
        is_trained=True,
        root=TreeNode(predicted_class=vote),
    )


def split_tree(feature_id: int) -> DecisionTree:
    root = TreeNode(
        feature_id=feature_id,
        threshold=0.0,
        left=TreeNode(predicted_class=TeamSide.BLUE),
        right=TreeNode(predicted_class=TeamSide.RED),
    )
    return DecisionTree(tree_id=0, max_depth=1, is_trained=True, root=root)


def make_forest(trees: list[DecisionTree]) -> RandomForest:
    return RandomForest(
        model_version="test",
        tree_count=len(trees),
        is_model_loaded=True,
        trees=trees,
    )


def make_case_a_forest() -> RandomForest:
    votes = [TeamSide.BLUE, TeamSide.BLUE, TeamSide.RED, TeamSide.BLUE, TeamSide.BLUE]
    return make_forest([stub_tree(i, vote) for i, vote in enumerate(votes)])


def test_d2_encodes_to_e2():
    fv = PredictionController().encode_draft(make_draft(last_pick=6))
    assert len(fv.features) == 50
    assert fv.features == E2_VECTOR
    assert fv.features.count(-1.0) == 20
    assert fv.get_feature(5) == 254.0
    assert fv.get_feature(20) == -1.0


def test_bans_do_not_appear_in_vector():
    fv = PredictionController().encode_draft(make_draft(last_pick=6))
    assert not set(BANS) & set(fv.features)


def test_encoding_does_not_modify_draft():
    d2 = make_draft(last_pick=6)
    before = copy.deepcopy(d2)
    PredictionController().encode_draft(d2)
    assert d2 == before


def test_d1_encodes_with_no_empty_values():
    fv = PredictionController().encode_draft(make_draft(last_pick=10))
    assert fv.features == D1_VECTOR
    assert fv.features.count(-1.0) == 0


def test_encode_slots_matches_encode_draft():
    d2 = make_draft(last_pick=6)
    pc = PredictionController()
    assert pc.encode_slots(d2.blue_team, d2.red_team) == pc.encode_draft(d2)


def test_predict_draft_outcome_uses_vote_share():
    result = PredictionController(make_case_a_forest()).predict_draft_outcome(make_draft(last_pick=10))
    assert result.predicted_outcome == TeamSide.BLUE
    assert result.blue_win_probability == pytest.approx(0.80)
    assert result.red_win_probability == pytest.approx(0.20)
    assert result.confidence_score == pytest.approx(0.80)


def test_predict_draft_outcome_reads_encoded_draft():
    pc = PredictionController(make_forest([split_tree(feature_id=0)]))
    assert pc.predict_draft_outcome(make_draft(last_pick=6)).predicted_outcome == TeamSide.BLUE
    assert pc.predict_draft_outcome(make_draft(last_pick=10)).predicted_outcome == TeamSide.RED


def test_refresh_prediction_tracks_draft_changes():
    d2 = make_draft(last_pick=6)
    pc = PredictionController(make_forest([split_tree(feature_id=45)]))
    assert pc.refresh_prediction(d2).predicted_outcome == TeamSide.BLUE
    d2.red_team[4].champion_id = 99
    assert pc.refresh_prediction(d2).predicted_outcome == TeamSide.RED


def test_predict_without_model_raises():
    with pytest.raises(ValueError):
        PredictionController().predict_draft_outcome(make_draft(last_pick=6))


def test_predict_with_unloaded_model_raises():
    forest = RandomForest(model_version="test", tree_count=5)
    with pytest.raises(ValueError):
        PredictionController(forest).refresh_prediction(make_draft(last_pick=6))


def test_controller_predicts_with_trained_forest(jungle_dataset):
    forest = RandomForest(model_version="test", tree_count=25)
    forest.train(jungle_dataset, random.Random(42))
    pc = PredictionController(forest)

    strong_jungle = make_draft(last_pick=10)
    strong_jungle.blue_team[1].champion_id = 350
    weak_jungle = make_draft(last_pick=10)
    weak_jungle.blue_team[1].champion_id = 50

    blue_result = pc.predict_draft_outcome(strong_jungle)
    red_result = pc.refresh_prediction(weak_jungle)
    assert blue_result.predicted_outcome == TeamSide.BLUE
    assert red_result.predicted_outcome == TeamSide.RED
    assert blue_result.blue_win_probability + blue_result.red_win_probability == pytest.approx(1.0)
    assert blue_result == forest.predict(pc.encode_draft(strong_jungle))
