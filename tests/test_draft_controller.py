import pytest

from controllers.draft_controller import DEFAULT_TURN_ORDER, DraftController, Turn
from draft_fixtures import D1_PICKS, make_slots
from model.ai_draft_bot import AIDraftBot
from model.ai_mode import AIMode
from model.current_draft_state import CurrentDraftState
from random_forest.feature_vector import FeatureVector
from random_forest.prediction_result import PredictionResult
from random_forest.team_side import TeamSide

BANS = [157, 799, 238, 59, 234, 134, 145, 110, 111, 526]


def slot(draft: CurrentDraftState, team: TeamSide, slot_id: int):
    slots = draft.blue_team if team == TeamSide.BLUE else draft.red_team
    return next(s for s in slots if s.slot_id == slot_id)


def banned(controller: DraftController) -> CurrentDraftState:
    draft = controller.initialize_draft()
    for champion in BANS:
        controller.process_pick_or_ban(draft, champion)
    return draft


def test_new_draft_is_empty():
    controller = DraftController()
    draft = controller.initialize_draft()
    assert (draft.current_turn, draft.is_complete, draft.bans, draft.unavailable) == (0, False, [], [])
    assert [s.role for s in draft.blue_team] == ["Top", "Jungle", "Middle", "Bottom", "Support"]
    assert all(s.champion_id == -1 and s.build is None for s in draft.blue_team + draft.red_team)
    assert controller.current_turn_of(draft) == Turn(TeamSide.BLUE, True)
    assert controller.initialize_draft().id != draft.id


def test_default_pick_order_matches_d1():
    picks = [turn.team for turn in DEFAULT_TURN_ORDER if not turn.is_ban]
    assert picks == [team for _, team, *_ in D1_PICKS]
    assert [t.is_ban for t in DEFAULT_TURN_ORDER] == [True] * 10 + [False] * 10


def test_full_d1_draft_with_chosen_roles():
    controller = DraftController()
    draft = banned(controller)
    assert draft.bans == BANS and draft.current_turn == 1
    for pick, team, slot_id, _, champion, *_ in D1_PICKS:
        assert draft.current_turn == pick
        controller.process_pick_or_ban(draft, champion, slot_id)
        assert slot(draft, team, slot_id).champion_id == champion
        assert slot(draft, team, slot_id).pick_order == pick
    assert draft.is_complete and draft.current_turn == 11
    assert len(draft.unavailable) == 20
    assert controller.current_turn_of(draft) is None
    assert controller.get_draft_state(draft.id) == draft
    with pytest.raises(ValueError):
        controller.process_pick_or_ban(draft, 1)


def test_role_defaults_to_first_open():
    controller = DraftController()
    draft = banned(controller)
    controller.process_pick_or_ban(draft, 254)
    assert slot(draft, TeamSide.BLUE, 1).champion_id == 254


@pytest.mark.parametrize(
    "champion, slot_id",
    [
        (157, 1),  # banned
        (254, 1),  # already picked
        (64, 3),  # Red's Middle is filled
        (-1, 1),
        (999999, 1),  # not in the champion list
        (64, 9),  # no such slot
    ],
)
def test_illegal_pick_leaves_draft_unchanged(champion: int, slot_id: int):
    controller = DraftController(champion_ids=BANS + [254, 64, 103])
    draft = banned(controller)
    controller.process_pick_or_ban(draft, 254, 2)  # Blue
    controller.process_pick_or_ban(draft, 103, 3)  # Red; Red picks again
    before = controller.get_draft_state(draft.id)
    with pytest.raises(ValueError):
        controller.process_pick_or_ban(draft, champion, slot_id)
    assert draft == before == controller.get_draft_state(draft.id)


def test_validate_selection():
    controller = DraftController()
    draft = banned(controller)
    assert controller.validate_selection(draft, 3)
    assert controller.validate_selection(draft, 3, 254)
    assert not controller.validate_selection(draft, 3, 157)  # banned
    assert not controller.validate_selection(draft, 6)


def test_free_editing_ignores_turn_order():
    controller = DraftController()
    draft = controller.initialize_draft()
    slot(draft, TeamSide.RED, 5).champion_id = 99
    controller.update_draft(draft)
    saved = controller.get_draft_state(draft.id)
    assert saved.unavailable == [99]
    assert controller.current_turn_of(saved) is None
    with pytest.raises(ValueError):
        controller.process_pick_or_ban(saved, 254)


def test_update_rejects_duplicates_and_keeps_saved_draft():
    controller = DraftController()
    draft = controller.initialize_draft()
    slot(draft, TeamSide.RED, 1).champion_id = 99
    slot(draft, TeamSide.BLUE, 1).champion_id = 99
    with pytest.raises(ValueError):
        controller.update_draft(draft)
    assert controller.get_draft_state(draft.id).unavailable == []


def test_d2_resumes_at_turn_seven():
    blue, red = make_slots(last_pick=6)
    d2 = CurrentDraftState(id=50, current_turn=0, red_team=red, blue_team=blue, bans=list(BANS))
    controller = DraftController()
    controller.update_draft(d2)
    assert d2.current_turn == 7 and len(d2.unavailable) == 16
    assert controller.current_turn_of(d2) == Turn(TeamSide.RED, False)


def test_unknown_draft_id():
    with pytest.raises(KeyError):
        DraftController().get_draft_state(404)


def test_turn_order_with_too_many_picks_is_rejected():
    with pytest.raises(ValueError):
        DraftController().initialize_draft([Turn(TeamSide.BLUE, False)] * 6)


class ChampionModel:
    """Blue's chance rises when champion 100 sits in the Blue Middle slot."""

    def __init__(self):
        self.calls = 0

    def predict(self, feature_vector: FeatureVector) -> PredictionResult:
        self.calls += 1
        blue = 0.7 if feature_vector.features[10] == 100.0 else 0.4
        return PredictionResult(TeamSide.BLUE, max(blue, 1 - blue), blue, 1 - blue)


def test_optimal_bot_uses_the_requested_role_without_changing_the_draft():
    controller = DraftController()
    draft = banned(controller)
    before = controller.get_draft_state(draft.id)
    bot = AIDraftBot(AIMode.OPTIMAL, model=ChampionModel(), champion_pool=[1, 100, 2])
    assert controller.request_pick_or_ban(draft, bot, slot_id=3) == 100
    assert draft == before


def test_optimal_bot_bans_at_random_without_the_model():
    controller = DraftController()
    draft = controller.initialize_draft()
    model = ChampionModel()
    bot = AIDraftBot(AIMode.OPTIMAL, model=model, champion_pool=[1, 100, 2])
    assert controller.request_pick_or_ban(draft, bot) in {1, 100, 2}
    assert model.calls == 0


def test_bot_cannot_act_on_the_other_teams_turn():
    controller = DraftController()
    bot = AIDraftBot(AIMode.RANDOM, team=TeamSide.RED, champion_pool=[1])
    with pytest.raises(ValueError):
        controller.request_pick_or_ban(controller.initialize_draft(), bot)


def test_bot_build_is_applied_to_its_pick():
    controller = DraftController()
    draft = banned(controller)
    bot = AIDraftBot(AIMode.RANDOM, champion_pool=[1])
    champion = controller.request_pick_or_ban(draft, bot, slot_id=2)
    build = controller.request_build(draft, bot, champion, slot_id=2)
    controller.process_pick_or_ban(draft, champion, 2, build)
    jungler = slot(draft, TeamSide.BLUE, 2)
    assert jungler.build == build and build is not None
    assert 11 in (build.spell1_id, build.spell2_id)
    assert controller.get_draft_state(draft.id) == draft
