import copy
import random
from dataclasses import dataclass, field
from itertools import combinations
from typing import Optional, Protocol, Sequence

from random_forest.feature_encoder import encode_slots, normalize_role
from random_forest.feature_vector import FeatureVector
from random_forest.prediction_result import PredictionResult
from random_forest.team_side import TeamSide

from .ai_mode import AIMode
from .build import DEFAULT_RUNE_TREE_IDS, DEFAULT_SPELL_IDS, SMITE_ID, Build
from .current_draft_state import CurrentDraftState
from .draft_slot import DraftSlot


class Predictor(Protocol):
    def predict(self, feature_vector: FeatureVector) -> PredictionResult: ...


class IndexPicker(Protocol):
    def randrange(self, n: int, /) -> int: ...


@dataclass
class AIDraftBot:
    mode: AIMode
    # The fields below are optional and keyword-friendly because the UML only gives the bot a
    # `mode`, but the design needs more to work: OPTIMAL mode has to score drafts with the
    # model, RANDOM mode needs a pool of champions to pick from, and neither can find those
    # through CurrentDraftState. Defaults keep `AIDraftBot(mode)` valid.
    # team: which side the bot drafts for; if unset, the side of the slot being filled.
    team: Optional[TeamSide] = None
    # model: scores candidate drafts; only OPTIMAL mode needs it.
    model: Optional[Predictor] = None
    # champion_pool: every champion ID the bot may choose from (minus draft.unavailable).
    champion_pool: list[int] = field(default_factory=list)
    # rng: injectable so tests can script random choices.
    rng: IndexPicker = field(default_factory=random.Random)
    # rune_tree_ids / spell_ids: what choose_build may choose from.
    rune_tree_ids: Sequence[int] = DEFAULT_RUNE_TREE_IDS
    spell_ids: Sequence[int] = DEFAULT_SPELL_IDS

    def request_pick_or_ban(self, draft: CurrentDraftState) -> int:
        valid = [c for c in self.champion_pool if c not in set(draft.unavailable)]
        if not valid:
            raise ValueError("No valid champions are left to choose from")
        # Ban turns have no draft slot to evaluate, so they are always random.
        if self.mode == AIMode.OPTIMAL and self._turn_slot(draft) is not None:
            return self.choose_best_candidate(valid, draft)
        return self.choose_random_valid_candidate(valid)

    def choose_random_valid_candidate(self, valid: list) -> int:
        if not valid:
            raise ValueError("No valid candidates to choose from")
        return valid[self.rng.randrange(len(valid))]

    def choose_best_candidate(self, candidates: list, draft: CurrentDraftState) -> int:
        if not candidates:
            raise ValueError("No candidates to choose from")
        if self.model is None:
            raise ValueError("OPTIMAL mode needs a prediction model")
        if self._turn_slot(draft) is None:
            raise ValueError(f"No draft slot to fill on turn {draft.current_turn}")

        best, best_probability = candidates[0], float("-inf")
        for champion_id in candidates:
            probability = self._win_probability(champion_id, draft, self.model)
            if probability > best_probability:  # strict: the first best candidate wins ties
                best, best_probability = champion_id, probability
        return best

    def choose_build(self, champion_id: int, draft: CurrentDraftState) -> Build:
        """Runes and spells for the champion filling the current turn's slot.

        RANDOM picks any legal build. OPTIMAL picks the best rune pair, then the best
        spell pair with those runes. Not in the UML: request_pick_or_ban can only
        return a champion ID, so the build is asked for separately.
        """
        slot = self._turn_slot(draft)
        if slot is None:
            raise ValueError(f"No draft slot to fill on turn {draft.current_turn}")
        runes = [(a, b) for a in self.rune_tree_ids for b in self.rune_tree_ids if a != b]
        others = [spell for spell in self.spell_ids if spell != SMITE_ID]
        if normalize_role(slot.role) == "Jungle":  # the jungler must take Smite
            spells = [(spell, SMITE_ID) for spell in others]
        else:  # spell order is only a key binding, so each pair once
            spells = list(combinations(others, 2))

        if self.mode == AIMode.RANDOM:
            primary, secondary = runes[self.rng.randrange(len(runes))]
            spell1, spell2 = spells[self.rng.randrange(len(spells))]
            return Build(primary, secondary, spell1, spell2)

        model = self.model
        if model is None:
            raise ValueError("OPTIMAL mode needs a prediction model")

        def probability(build: Build) -> float:
            return self._win_probability(champion_id, draft, model, build)

        best_runes = max(runes, key=lambda pair: probability(Build(*pair, -1, -1)))
        best_spells = max(spells, key=lambda pair: probability(Build(*best_runes, *pair)))
        return Build(*best_runes, *best_spells)

    @staticmethod
    def _turn_slot(draft: CurrentDraftState) -> Optional[DraftSlot]:
        return _find_slot(draft.blue_team + draft.red_team, draft.current_turn)

    def _win_probability(
        self,
        champion_id: int,
        draft: CurrentDraftState,
        model: Predictor,
        build: Optional[Build] = None,
    ) -> float:
        # Work on copies of the slots so the real draft is never touched.
        blue = copy.deepcopy(draft.blue_team)
        red = copy.deepcopy(draft.red_team)
        slot = _find_slot(blue + red, draft.current_turn)
        if slot is None:
            raise ValueError(f"No draft slot to fill on turn {draft.current_turn}")
        slot.champion_id = champion_id
        if build is not None:
            slot.build = build
        side = self.team or slot.team
        result = model.predict(encode_slots(blue, red))
        return (
            result.blue_win_probability
            if side == TeamSide.BLUE
            else result.red_win_probability
        )


def _find_slot(slots: list[DraftSlot], turn: int) -> Optional[DraftSlot]:
    for slot in slots:
        if not slot.is_ban and slot.pick_order == turn:
            return slot
    return None
