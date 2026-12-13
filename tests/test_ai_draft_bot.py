import copy
import random

import pytest

from draft_fixtures import ScriptedRandom, make_jungle_dataset, make_slots
from model.ai_draft_bot import AIDraftBot
from model.ai_mode import AIMode
from model.current_draft_state import CurrentDraftState
from random_forest.feature_encoder import encode_slots
from random_forest.prediction_result import PredictionResult
from random_forest.random_forest import RandomForest
from random_forest.team_side import TeamSide

CANDIDATES = [99, 89, 201, 25]  # Lux, Leona, Braum, Morgana
UNAVAILABLE = list(range(1000, 1016))  # 16 IDs: 10 bans + 6 picks


class MockModel:
    """Maps the champion in Red Support (feature 45) to a RED win probability."""

    def __init__(self, red_probabilities: dict[int, float]):
        self.red_probabilities = red_probabilities
        self.calls = 0

    def predict(self, feature_vector):
        self.calls += 1
        red = self.red_probabilities[int(feature_vector.features[45])]
        return PredictionResult(
            TeamSide.RED if red > 0.5 else TeamSide.BLUE, max(red, 1 - red), 1 - red, red
        )


def make_d2() -> CurrentDraftState:
    blue, red = make_slots(last_pick=6)
    return CurrentDraftState(
        id=2, current_turn=7, red_team=red, blue_team=blue, unavailable=list(UNAVAILABLE)
    )


def red_support(draft):
    return next(s for s in draft.red_team if s.role == "Support")


def make_bot(probabilities, **kwargs):
    model = MockModel(probabilities)
    return AIDraftBot(AIMode.OPTIMAL, team=TeamSide.RED, model=model, **kwargs), model


CASE_A = {99: 0.47, 89: 0.53, 201: 0.51, 25: 0.44}
CASE_B = {99: 0.48, 89: 0.46, 201: 0.45, 25: 0.41}


def test_case_a_picks_highest_probability():
    """§3 Case A: returns 89 (Leona), the candidate with the highest RED win probability (0.53)."""
    bot, _ = make_bot(CASE_A)
    assert bot.choose_best_candidate(CANDIDATES, make_d2()) == 89


def test_case_b_returns_best_even_when_none_wins():
    """§3 Case B: no candidate reaches 0.50, so it still returns the best one, 99 (Lux, 0.48)."""
    bot, _ = make_bot(CASE_B)
    assert bot.choose_best_candidate(CANDIDATES, make_d2()) == 99


def test_result_is_not_unavailable():
    """§3: the chosen champion is not in the draft's unavailable list."""
    bot, _ = make_bot(CASE_A)
    d2 = make_d2()
    assert bot.choose_best_candidate(CANDIDATES, d2) not in d2.unavailable


def test_model_called_once_per_candidate():
    """§3: the model is called exactly 4 times for 4 candidates."""
    bot, model = make_bot(CASE_A)
    bot.choose_best_candidate(CANDIDATES, make_d2())
    assert model.calls == 4


def test_draft_is_not_mutated():
    """§3: D2 is unchanged afterwards (turn 7, Red Support still -1, unavailable still 16)."""
    bot, _ = make_bot(CASE_A)
    d2 = make_d2()
    snapshot = copy.deepcopy(d2)
    bot.choose_best_candidate(CANDIDATES, d2)
    assert d2 == snapshot
    assert d2.current_turn == 7
    assert red_support(d2).champion_id == -1
    assert len(d2.unavailable) == 16


def test_candidate_is_placed_in_the_turn_slot_of_the_encoded_copy():
    """Each candidate lands in the Red Support slot (feature 45) and the rest of the vector matches D2."""
    seen = []

    class Spy(MockModel):
        def predict(self, feature_vector):
            seen.append(feature_vector.features[:])
            return super().predict(feature_vector)

    bot = AIDraftBot(AIMode.OPTIMAL, team=TeamSide.RED, model=Spy(CASE_A))
    d2 = make_d2()
    bot.choose_best_candidate(CANDIDATES, d2)
    assert [v[45] for v in seen] == [99.0, 89.0, 201.0, 25.0]
    base = encode_slots(d2.blue_team, d2.red_team).features
    for vector in seen:
        assert vector[:45] == base[:45] and vector[50 - 4:] == base[46:]


def test_blue_bot_maximizes_blue_probability():
    """A BLUE bot picks by blue win probability, so it takes the candidate with the lowest red probability."""
    model = MockModel(CASE_A)
    bot = AIDraftBot(AIMode.OPTIMAL, team=TeamSide.BLUE, model=model)
    assert bot.choose_best_candidate(CANDIDATES, make_d2()) == 25  # lowest red = highest blue


def test_team_defaults_to_turn_slot_side():
    """With no team set, the bot uses the side of the slot being filled (RED here)."""
    bot = AIDraftBot(AIMode.OPTIMAL, model=MockModel(CASE_A))
    assert bot.choose_best_candidate(CANDIDATES, make_d2()) == 89


def test_tie_returns_first_candidate():
    """Equal probabilities return the first candidate, so the result is deterministic."""
    bot, _ = make_bot({99: 0.5, 89: 0.5, 201: 0.5, 25: 0.5})
    assert bot.choose_best_candidate(CANDIDATES, make_d2()) == 99


def test_single_candidate():
    """A one-candidate list returns that candidate after a single model call."""
    bot, model = make_bot(CASE_A)
    assert bot.choose_best_candidate([25], make_d2()) == 25
    assert model.calls == 1


def test_empty_candidates_raises():
    """An empty candidate list raises ValueError."""
    bot, _ = make_bot(CASE_A)
    with pytest.raises(ValueError):
        bot.choose_best_candidate([], make_d2())


def test_missing_model_raises():
    """OPTIMAL mode with no model raises ValueError."""
    bot = AIDraftBot(AIMode.OPTIMAL, team=TeamSide.RED)
    with pytest.raises(ValueError):
        bot.choose_best_candidate(CANDIDATES, make_d2())


def test_turn_without_slot_raises():
    """A turn with no matching pick slot raises ValueError."""
    bot, _ = make_bot(CASE_A)
    d2 = make_d2()
    d2.current_turn = 99
    with pytest.raises(ValueError):
        bot.choose_best_candidate(CANDIDATES, d2)


def test_random_candidate_uses_rng_and_stays_in_list():
    """The injected RNG's index selects the candidate (index 2 of 4 gives 201)."""
    rng = ScriptedRandom([2])
    bot = AIDraftBot(AIMode.RANDOM, rng=rng)
    assert bot.choose_random_valid_candidate(CANDIDATES) == 201
    assert rng.calls == [4]


def test_random_candidate_empty_raises():
    """Random choice from an empty list raises ValueError."""
    with pytest.raises(ValueError):
        AIDraftBot(AIMode.RANDOM).choose_random_valid_candidate([])


def test_request_random_mode_skips_unavailable():
    """RANDOM mode never returns a champion that is in draft.unavailable."""
    pool = [1000, 1001, 5, 6]
    bot = AIDraftBot(AIMode.RANDOM, champion_pool=pool, rng=random.Random(0))
    d2 = make_d2()
    for _ in range(20):
        assert bot.request_pick_or_ban(d2) in (5, 6)


def test_request_optimal_mode_uses_model():
    """OPTIMAL mode through request_pick_or_ban scores the valid champions and leaves the draft unchanged."""
    bot, model = make_bot(CASE_A, champion_pool=CANDIDATES + UNAVAILABLE[:3])
    d2 = make_d2()
    snapshot = copy.deepcopy(d2)
    assert bot.request_pick_or_ban(d2) == 89
    assert model.calls == 4
    assert d2 == snapshot


def test_request_with_nothing_available_raises():
    """If every pool champion is unavailable, request_pick_or_ban raises ValueError."""
    bot = AIDraftBot(AIMode.RANDOM, champion_pool=[1000])
    with pytest.raises(ValueError):
        bot.request_pick_or_ban(make_d2())


def test_request_optimal_on_ban_turn_falls_back_to_random():
    """On a turn with no pick slot (a ban), OPTIMAL falls back to random and never calls the model."""
    bot, model = make_bot(CASE_A, champion_pool=[5], rng=random.Random(0))
    d2 = make_d2()
    d2.current_turn = 99
    assert bot.request_pick_or_ban(d2) == 5
    assert model.calls == 0


def test_with_trained_forest():
    """End to end with a real RandomForest: a blue bot picks the high-ID jungler, a red bot the low one."""
    forest = RandomForest(
        model_version="test", tree_count=41, max_depth=8, min_samples_split=5, mask_rate=0.0
    )
    forest.train(make_jungle_dataset(1500), random.Random(1))

    blue, red = make_slots(last_pick=0)
    jungle = next(s for s in blue if s.role == "Jungle")
    jungle.pick_order = 1
    draft = CurrentDraftState(id=1, current_turn=1, red_team=red, blue_team=blue)
    snapshot = copy.deepcopy(draft)

    # Blue wins exactly when its jungler is above 200, so a blue bot must pick high.
    bot = AIDraftBot(AIMode.OPTIMAL, team=TeamSide.BLUE, model=forest)
    assert bot.choose_best_candidate([50, 350, 100], draft) == 350
    # A red bot wants the opposite.
    bot_red = AIDraftBot(AIMode.OPTIMAL, team=TeamSide.RED, model=forest)
    assert bot_red.choose_best_candidate([350, 50, 380], draft) == 50
    assert draft == snapshot


@pytest.mark.parametrize("seed", range(20))
def test_random_build_is_always_legal(seed: int):
    blue, red = make_slots()
    draft = CurrentDraftState(id=1, current_turn=0, red_team=red, blue_team=blue)
    bot = AIDraftBot(AIMode.RANDOM, rng=random.Random(seed))
    for slot in blue + red:
        draft.current_turn = slot.pick_order
        build = bot.choose_build(slot.champion_id, draft)
        assert build.primary_rune_id != build.secondary_rune_id
        assert build.spell1_id != build.spell2_id
        assert (11 in (build.spell1_id, build.spell2_id)) == (slot.role == "Jungle")
