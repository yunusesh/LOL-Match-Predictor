import copy
from typing import Optional

import pytest

from controllers.recommendation_controller import (
    PredictionModel,
    RecommendationController,
    StaticCatalog,
)
from draft_fixtures import D1_VECTOR, make_slots
from model.current_draft_state import CurrentDraftState
from model.draft_adjustment import DraftAdjustment
from model.recommendation_type import RecommendationType as RT
from model.recovery_plan import RecoveryPlan
from random_forest.feature_encoder import encode_slots
from random_forest.feature_vector import FeatureVector
from random_forest.prediction_result import PredictionResult
from random_forest.team_side import TeamSide

BLUE_BANS = [157, 238, 234, 145, 111]
RED_BANS = [799, 59, 134, 110, 526]

# Feature indices into D1_VECTOR
TOP_SPELL2, MID_SPELL2, BOT_SECONDARY, SUPPORT_CHAMPION = 4, 14, 17, 20

CATALOG = StaticCatalog(
    champion_ids=[412, 201, 89, 111],
    rune_tree_ids=[8000, 8100, 8200, 8300, 8400],
    spell_ids=[3, 4, 7, 11, 12, 14],
)

# Mock scores from Test Plan §5, keyed by the features that differ from D3.
SCORES: dict[tuple[tuple[int, float], ...], float] = {
    ((BOT_SECONDARY, 8300.0),): 0.49,  # RUNE_SWAP slot 4
    ((TOP_SPELL2, 14.0),): 0.51,  # SPELL_SWAP slot 1
    ((MID_SPELL2, 14.0),): 0.52,  # SPELL_SWAP slot 3
    ((SUPPORT_CHAMPION, 201.0),): 0.55,  # CHAMPION_SWAP slot 5
}


class MockModel:
    """Scores a vector by its diff from D1; counts calls."""

    def __init__(self, scores: dict[tuple[tuple[int, float], ...], float], default: float = 0.46):
        self.scores = scores
        self.default = default
        self.calls = 0

    def predict(self, feature_vector: FeatureVector, /) -> PredictionResult:
        self.calls += 1
        diff = tuple(
            (i, v) for i, (v, base) in enumerate(zip(feature_vector.features, D1_VECTOR)) if v != base
        )
        blue = self.scores.get(diff, self.default)
        return PredictionResult(
            TeamSide.BLUE if blue >= 0.5 else TeamSide.RED, max(blue, 1 - blue), blue, 1 - blue)


def make_d3() -> CurrentDraftState:
    blue, red = make_slots()
    for slot in blue:
        slot.is_locked = slot.role != "Support"
    picks = [s.champion_id for s in blue + red]
    return CurrentDraftState(
        id=7, current_turn=11, red_team=red, blue_team=blue,
        unavailable=BLUE_BANS + RED_BANS + picks, bans=BLUE_BANS + RED_BANS, is_complete=True,
    )


def make_controller(
    model: Optional[PredictionModel] = None, team: TeamSide = TeamSide.BLUE
) -> RecommendationController:
    return RecommendationController(model or MockModel(SCORES), CATALOG, team)


def count(candidates: list[DraftAdjustment], kind: RT) -> int:
    return sum(c.type == kind for c in candidates)


def blue_slot(draft: CurrentDraftState, slot_id: int):
    return next(s for s in draft.blue_team if s.slot_id == slot_id)


# ---------------------------------------------------------------- §6 candidates


def test_candidate_counts_60():
    d3 = make_d3()
    snapshot = copy.deepcopy(d3)
    candidates = make_controller().evaluate_draft_changes(d3)
    assert len(candidates) == 60
    assert count(candidates, RT.CHAMPION_SWAP) == 2
    assert count(candidates, RT.SPELL_SWAP) == 28
    assert count(candidates, RT.RUNE_SWAP) == 30
    assert d3 == snapshot


def test_champion_swaps_are_braum_and_leona_only():
    candidates = make_controller().evaluate_draft_changes(make_d3())
    swaps = [c for c in candidates if c.type == RT.CHAMPION_SWAP]
    assert {(c.target_slot_id, c.original_value, c.recommended_value) for c in swaps} == {
        (5, "412", "201"), (5, "412", "89")}


def test_no_candidate_uses_unavailable_champion():
    d3 = make_d3()
    for c in make_controller().evaluate_draft_changes(d3):
        if c.type == RT.CHAMPION_SWAP:
            assert int(c.recommended_value) not in d3.unavailable
            assert c.recommended_value != "111"


def test_candidates_are_single_valid_blue_changes():
    d3 = make_d3()
    controller = make_controller()
    base = encode_slots(d3.blue_team, d3.red_team).features
    for c in controller.evaluate_draft_changes(d3):
        assert 1 <= c.target_slot_id <= 5
        trial = controller.apply_recommendation(d3, c)
        features = encode_slots(trial.blue_team, trial.red_team).features
        changed = [i for i, (a, b) in enumerate(zip(base, features)) if a != b]
        assert len(changed) == 1 and changed[0] < 25  # one change, Blue only
        for slot in trial.blue_team:
            assert slot.build is not None
            b = slot.build
            assert b.primary_rune_id != b.secondary_rune_id
            assert b.spell1_id != b.spell2_id
            assert (11 in (b.spell1_id, b.spell2_id)) == (slot.role == "Jungle")


def test_jungle_only_changes_non_smite_spell():
    jungle = [c for c in make_controller().evaluate_draft_changes(make_d3())
              if c.target_slot_id == 2 and c.type == RT.SPELL_SWAP]
    assert len(jungle) == 4
    assert {c.original_value for c in jungle} == {"4"}
    assert {c.recommended_value for c in jungle} == {"3", "7", "12", "14"}


def test_champion_swaps_only_in_unlocked_slots():
    d3 = make_d3()
    controller = make_controller()
    assert {c.target_slot_id for c in controller.evaluate_draft_changes(d3)
            if c.type == RT.CHAMPION_SWAP} == {5}
    for slot in d3.blue_team:
        slot.is_locked = True
    assert count(controller.evaluate_draft_changes(d3), RT.CHAMPION_SWAP) == 0


def test_empty_slots_are_skipped():
    blue, red = make_slots(last_pick=6)  # D2: Blue Top/Support empty
    d2 = CurrentDraftState(id=1, current_turn=7, red_team=red, blue_team=blue)
    slots = {c.target_slot_id for c in make_controller().evaluate_draft_changes(d2)}
    assert slots == {2, 3, 4}


# ----------------------------------------------------- §5 ranking & recovery


def test_ranked_recovery_plan():
    d3 = make_d3()
    snapshot = copy.deepcopy(d3)
    model = MockModel(SCORES)
    plan = make_controller(model).generate_recommendations(d3)

    assert isinstance(plan, RecoveryPlan)
    assert plan.recovery_found
    assert plan.current_outcome == 0.46
    assert len(plan.recommendations) == 3
    assert [r.rank for r in plan.recommendations] == [1, 2, 3]
    assert [r.target_slot_id for r in plan.recommendations] == [3, 1, 5]
    assert [(r.type, r.original_value, r.recommended_value) for r in plan.recommendations] == [
        (RT.SPELL_SWAP, "12", "14"), (RT.SPELL_SWAP, "12", "14"), (RT.CHAMPION_SWAP, "412", "201")]
    assert all(r.type != RT.RUNE_SWAP for r in plan.recommendations)  # 0.49 left out
    assert d3 == snapshot  # input never mutated
    assert model.calls == 61  # baseline + 60 candidates


def test_apply_rank_one():
    d3 = make_d3()
    controller = make_controller()
    best = controller.generate_recommendations(d3).recommendations[0]
    new = controller.apply_recommendation(d3, best)

    orianna = blue_slot(new, 3)
    assert orianna.build is not None and orianna.build.spell2_id == 14
    result = MockModel(SCORES).predict(encode_slots(new.blue_team, new.red_team))
    assert result.predicted_outcome == TeamSide.BLUE
    assert result.blue_win_probability == 0.52
    original = blue_slot(d3, 3).build
    assert original is not None and original.spell2_id == 12  # input untouched


def test_tie_broken_by_higher_win_probability():
    scores = {((TOP_SPELL2, 14.0),): 0.51, ((MID_SPELL2, 14.0),): 0.52}
    plan = make_controller(MockModel(scores)).generate_recommendations(make_d3())
    assert [r.target_slot_id for r in plan.recommendations] == [3, 1]


def test_rune_swap_ranks_before_spell_and_champion():
    scores = dict(SCORES)
    scores[((BOT_SECONDARY, 8300.0),)] = 0.50  # exactly the threshold counts
    plan = make_controller(MockModel(scores)).generate_recommendations(make_d3())
    assert [r.type for r in plan.recommendations] == [
        RT.RUNE_SWAP, RT.SPELL_SWAP, RT.SPELL_SWAP, RT.CHAMPION_SWAP]


def test_case_b_no_recovery():
    scores = {k: 0.49 for k in SCORES}
    plan = make_controller(MockModel(scores)).generate_recommendations(make_d3())
    assert not plan.recovery_found
    assert plan.recommendations == []
    assert plan.current_outcome == 0.46


def test_already_winning_skips_search():
    model = MockModel({}, default=0.60)
    plan = make_controller(model).get_recovery_plan(make_d3())
    assert not plan.recovery_found and plan.recommendations == []
    assert plan.current_outcome == 0.60
    assert model.calls == 1


def test_red_team_uses_red_probability():
    d3 = make_d3()
    red_support = next(s for s in d3.red_team if s.role == "Support")
    red_support.is_locked = False
    for slot in d3.blue_team:
        slot.is_locked = True
    # Baseline blue 0.70 means red 0.30; the one scored change makes blue 0.30 (red 0.70).
    model = MockModel({((SUPPORT_CHAMPION + 25, 201.0),): 0.30}, default=0.70)
    plan = make_controller(model, TeamSide.RED).generate_recommendations(d3)
    assert plan.current_outcome == pytest.approx(0.30)
    assert plan.recovery_found
    assert [(r.type, r.target_slot_id) for r in plan.recommendations] == [(RT.CHAMPION_SWAP, 5)]


# ------------------------------------------------------------ apply validation


def test_apply_rejects_unavailable_champion():
    d3 = make_d3()
    bad = DraftAdjustment(1, RT.CHAMPION_SWAP, 5, "412", "111")
    with pytest.raises(ValueError):
        make_controller().apply_recommendation(d3, bad)
    assert d3 == make_d3()


@pytest.mark.parametrize("adjustment", [
    DraftAdjustment(1, RT.CHAMPION_SWAP, 1, "897", "201"),  # locked slot
    DraftAdjustment(1, RT.SPELL_SWAP, 3, "12", "4"),  # duplicate spell
    DraftAdjustment(1, RT.SPELL_SWAP, 3, "12", "11"),  # Smite outside Jungle
    DraftAdjustment(1, RT.SPELL_SWAP, 2, "11", "3"),  # Jungle loses Smite
    DraftAdjustment(1, RT.RUNE_SWAP, 4, "8200", "8000"),  # primary == secondary
    DraftAdjustment(1, RT.SPELL_SWAP, 3, "99", "14"),  # stale original value
    DraftAdjustment(1, RT.SPELL_SWAP, 9, "12", "14"),  # no such slot
])
def test_apply_rejects_invalid(adjustment: DraftAdjustment):
    with pytest.raises(ValueError):
        make_controller().apply_recommendation(make_d3(), adjustment)


def test_apply_champion_swap_updates_unavailable():
    d3 = make_d3()
    adjustment = DraftAdjustment(1, RT.CHAMPION_SWAP, 5, "412", "201")
    new = make_controller().apply_recommendation(d3, adjustment)
    assert blue_slot(new, 5).champion_id == 201
    assert 201 in new.unavailable and 412 not in new.unavailable
    assert len(new.unavailable) == len(d3.unavailable)
    assert blue_slot(d3, 5).champion_id == 412 and 412 in d3.unavailable


def test_apply_infers_field_when_not_given():
    new = make_controller().apply_recommendation(
        make_d3(), DraftAdjustment(1, RT.RUNE_SWAP, 4, "8200", "8300"))
    build = blue_slot(new, 4).build
    assert build is not None and (build.primary_rune_id, build.secondary_rune_id) == (8000, 8300)


def test_unselected_runes_and_spells_are_not_swapped():
    d3 = make_d3()
    build = blue_slot(d3, 5).build
    assert build is not None
    build.primary_rune_id = build.secondary_rune_id = build.spell1_id = build.spell2_id = -1
    candidates = make_controller().evaluate_draft_changes(d3)
    assert {c.type for c in candidates if c.target_slot_id == 5} == {RT.CHAMPION_SWAP}
