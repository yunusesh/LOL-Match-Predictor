from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Optional, Protocol, Sequence

from controllers.prediction_controller import PredictionController
from model.build import DEFAULT_RUNE_TREE_IDS, DEFAULT_SPELL_IDS, SMITE_ID, Build
from model.current_draft_state import CurrentDraftState
from model.draft_adjustment import BuildField, DraftAdjustment
from model.draft_slot import DraftSlot
from model.recommendation_type import RecommendationType
from model.recovery_plan import RecoveryPlan
from random_forest.feature_encoder import normalize_role
from random_forest.feature_vector import FeatureVector
from random_forest.prediction_result import PredictionResult
from random_forest.team_side import TeamSide

WIN_THRESHOLD = 0.50
JUNGLE = "Jungle"

# Lower number = easier to change.
_EASE = {
    RecommendationType.RUNE_SWAP: 0,
    RecommendationType.SPELL_SWAP: 1,
    RecommendationType.CHAMPION_SWAP: 2,
}


class PredictionModel(Protocol):
    """Anything that scores a feature vector (RandomForest, or a test double)."""

    def predict(self, feature_vector: FeatureVector, /) -> PredictionResult: ...


class DraftCatalog(Protocol):
    """The pool of alternatives a recommendation may draw from."""

    @property
    def champion_ids(self) -> Sequence[int]: ...

    @property
    def rune_tree_ids(self) -> Sequence[int]: ...

    @property
    def spell_ids(self) -> Sequence[int]: ...


@dataclass(frozen=True)
class StaticCatalog:
    champion_ids: Sequence[int]
    rune_tree_ids: Sequence[int] = DEFAULT_RUNE_TREE_IDS
    spell_ids: Sequence[int] = DEFAULT_SPELL_IDS


class RecommendationController:
    def __init__(
        self,
        model: PredictionModel,
        catalog: DraftCatalog,
        team: TeamSide = TeamSide.BLUE,
    ) -> None:
        # The UML stub has no constructor; the model/catalog are injected so the
        # controller is testable, and `team` is the requesting side (CurrentDraftState
        # does not record it).
        self.predictor = PredictionController(model)
        self.catalog = catalog
        self.team = team

    # ------------------------------------------------------------------ public

    def generate_recommendations(self, draft: CurrentDraftState) -> RecoveryPlan:
        current = self._win_probability(draft)
        session_id = str(draft.id)
        if current >= WIN_THRESHOLD:
            # Precondition (a predicted loss) is not met: nothing to recover.
            return RecoveryPlan(session_id, current, False, [])

        scored: list[tuple[DraftAdjustment, float]] = []
        for candidate in self.evaluate_draft_changes(draft):
            trial = copy.deepcopy(draft)
            self._mutate(trial, candidate)
            probability = self._win_probability(trial)
            if probability >= WIN_THRESHOLD:
                scored.append((candidate, probability))

        # sorted() is stable, so equal (ease, probability) keeps generation order.
        scored.sort(key=lambda pair: (_EASE[pair[0].type], -pair[1]))
        recommendations = []
        for rank, (candidate, _) in enumerate(scored, start=1):
            candidate.rank = rank
            recommendations.append(candidate)
        return RecoveryPlan(session_id, current, bool(recommendations), recommendations)

    def evaluate_draft_changes(self, draft: CurrentDraftState) -> list[DraftAdjustment]:
        candidates: list[DraftAdjustment] = []
        for slot in sorted(self._team_slots(draft), key=lambda s: s.slot_id):
            if slot.is_ban or slot.champion_id == -1 or slot.build is None:
                continue  # nothing picked yet, so nothing to change
            build = slot.build
            for champion_id in self.catalog.champion_ids:
                candidates.append(self._candidate(
                    RecommendationType.CHAMPION_SWAP, slot, slot.champion_id, champion_id))
            spell_fields: list[tuple[BuildField, int]] = [
                ("spell1", build.spell1_id), ("spell2", build.spell2_id)]
            for spell_field, current in spell_fields:
                for spell_id in self.catalog.spell_ids:
                    candidates.append(self._candidate(
                        RecommendationType.SPELL_SWAP, slot, current, spell_id, spell_field))
            rune_fields: list[tuple[BuildField, int]] = [
                ("primary_rune", build.primary_rune_id),
                ("secondary_rune", build.secondary_rune_id)]
            for rune_field, current in rune_fields:
                for tree_id in self.catalog.rune_tree_ids:
                    candidates.append(self._candidate(
                        RecommendationType.RUNE_SWAP, slot, current, tree_id, rune_field))
        return [c for c in candidates if self._problem(draft, c) is None]

    def apply_recommendation(
        self, draft: CurrentDraftState, adjustment: DraftAdjustment
    ) -> CurrentDraftState:
        """Return a new draft with the adjustment applied; raise ValueError if invalid."""
        problem = self._problem(draft, adjustment)
        if problem is not None:
            raise ValueError(f"Cannot apply recommendation: {problem}")
        updated = copy.deepcopy(draft)
        self._mutate(updated, adjustment)
        return updated

    def get_recovery_plan(self, draft: CurrentDraftState) -> RecoveryPlan:
        return self.generate_recommendations(draft)

    # ----------------------------------------------------------------- helpers

    def _team_slots(self, draft: CurrentDraftState) -> list[DraftSlot]:
        return draft.blue_team if self.team == TeamSide.BLUE else draft.red_team

    def _win_probability(self, draft: CurrentDraftState) -> float:
        result = self.predictor.predict_draft_outcome(draft)
        if self.team == TeamSide.BLUE:
            return result.blue_win_probability
        return result.red_win_probability

    @staticmethod
    def _candidate(
        kind: RecommendationType,
        slot: DraftSlot,
        original: int,
        recommended: int,
        build_field: Optional[BuildField] = None,
    ) -> DraftAdjustment:
        # rank 0 = not ranked yet; generate_recommendations assigns 1..n.
        return DraftAdjustment(0, kind, slot.slot_id, str(original), str(recommended), build_field)

    def _find_slot(self, draft: CurrentDraftState, slot_id: int) -> Optional[DraftSlot]:
        for slot in self._team_slots(draft):
            if slot.slot_id == slot_id:
                return slot
        return None

    @staticmethod
    def _resolve_field(adjustment: DraftAdjustment, build: Build) -> Optional[BuildField]:
        if adjustment.build_field is not None:
            return adjustment.build_field
        if adjustment.type == RecommendationType.RUNE_SWAP:
            options: list[tuple[BuildField, int]] = [
                ("primary_rune", build.primary_rune_id), ("secondary_rune", build.secondary_rune_id)]
        else:
            options = [("spell1", build.spell1_id), ("spell2", build.spell2_id)]
        for name, value in options:
            if str(value) == adjustment.original_value:
                return name
        return None

    def _problem(self, draft: CurrentDraftState, adjustment: DraftAdjustment) -> Optional[str]:
        """Why the adjustment is invalid for this draft, or None if it is valid."""
        slot = self._find_slot(draft, adjustment.target_slot_id)
        if slot is None:
            return f"no slot {adjustment.target_slot_id} on the {self.team.value} team"
        if slot.is_ban or slot.champion_id == -1 or slot.build is None:
            return "slot has no pick to change"
        try:
            new = int(adjustment.recommended_value)
        except ValueError:
            return "recommended value is not an ID"

        if adjustment.type == RecommendationType.CHAMPION_SWAP:
            if adjustment.original_value != str(slot.champion_id):
                return "original champion does not match the draft"
            if slot.is_locked:
                return "slot is locked"
            if new == slot.champion_id:
                return "no change"
            on_board = {s.champion_id for s in draft.blue_team + draft.red_team}
            if new in draft.unavailable or new in on_board:
                return f"champion {new} is unavailable"
            return None

        build = slot.build
        field_name = self._resolve_field(adjustment, build)
        if field_name is None:
            return "original value does not match the draft"
        current = {
            "primary_rune": build.primary_rune_id,
            "secondary_rune": build.secondary_rune_id,
            "spell1": build.spell1_id,
            "spell2": build.spell2_id,
        }[field_name]
        if adjustment.original_value != str(current):
            return "original value does not match the draft"
        if current == -1:
            return "nothing selected yet, so nothing to change"
        if new == current:
            return "no change"

        if adjustment.type == RecommendationType.RUNE_SWAP:
            if field_name not in ("primary_rune", "secondary_rune"):
                return "rune swap must target a rune"
            other = build.secondary_rune_id if field_name == "primary_rune" else build.primary_rune_id
            if new == other:
                return "primary and secondary rune trees must differ"
            return None

        if field_name not in ("spell1", "spell2"):
            return "spell swap must target a spell"
        other = build.spell2_id if field_name == "spell1" else build.spell1_id
        if new == other:
            return "duplicate summoner spells"
        is_jungle = normalize_role(slot.role) == JUNGLE
        if new == SMITE_ID and not is_jungle:
            return "Smite is only allowed in Jungle"
        if is_jungle and SMITE_ID not in (new, other):
            return "Jungle must keep Smite"
        return None

    def _mutate(self, draft: CurrentDraftState, adjustment: DraftAdjustment) -> None:
        """Apply an already-validated adjustment in place (callers pass a copy)."""
        slot = self._find_slot(draft, adjustment.target_slot_id)
        assert slot is not None and slot.build is not None
        new = int(adjustment.recommended_value)
        if adjustment.type == RecommendationType.CHAMPION_SWAP:
            old = slot.champion_id
            slot.champion_id = new
            # Keep unavailable == bans + current picks.
            if old not in draft.bans and old in draft.unavailable:
                draft.unavailable.remove(old)
            if new not in draft.unavailable:
                draft.unavailable.append(new)
            return
        field_name = self._resolve_field(adjustment, slot.build)
        if field_name == "primary_rune":
            slot.build.set_primary_rune_id(new)
        elif field_name == "secondary_rune":
            slot.build.set_secondary_rune_id(new)
        elif field_name == "spell1":
            slot.build.set_spell1_id(new)
        elif field_name == "spell2":
            slot.build.set_spell2_id(new)
