from model.current_draft_state import CurrentDraftState
from model.draft_adjustment import DraftAdjustment
from model.recovery_plan import RecoveryPlan


class RecommendationController:
    def generate_recommendations(self, draft: CurrentDraftState) -> RecoveryPlan:
        raise NotImplementedError

    def evaluate_draft_changes(self, draft: CurrentDraftState) -> list[DraftAdjustment]:
        raise NotImplementedError

    def apply_recommendation(
        self, draft: CurrentDraftState, adjustment: DraftAdjustment
    ) -> CurrentDraftState:
        raise NotImplementedError

    def get_recovery_plan(self, draft: CurrentDraftState) -> RecoveryPlan:
        raise NotImplementedError
