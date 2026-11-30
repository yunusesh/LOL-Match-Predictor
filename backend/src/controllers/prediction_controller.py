from model.current_draft_state import CurrentDraftState
from model.draft_slot import DraftSlot
from random_forest.feature_vector import FeatureVector
from random_forest.prediction_result import PredictionResult


class PredictionController:
    def predict_draft_outcome(self, draft: CurrentDraftState) -> PredictionResult:
        raise NotImplementedError

    def refresh_prediction(self, draft: CurrentDraftState) -> PredictionResult:
        raise NotImplementedError

    def encode_draft(self, draft: CurrentDraftState) -> FeatureVector:
        raise NotImplementedError

    def encode_slots(self, blue: list[DraftSlot], red: list[DraftSlot]) -> FeatureVector:
        raise NotImplementedError
