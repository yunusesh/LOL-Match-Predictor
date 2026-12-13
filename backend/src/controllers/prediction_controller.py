from typing import Optional, Protocol

from model.current_draft_state import CurrentDraftState
from model.draft_slot import DraftSlot
from random_forest import feature_encoder
from random_forest.feature_vector import FeatureVector
from random_forest.prediction_result import PredictionResult


class Model(Protocol):
    """RandomForest, or a test double."""

    def predict(self, feature_vector: FeatureVector, /) -> PredictionResult: ...


class PredictionController:
    def __init__(self, model: Optional[Model] = None):
        self.model = model

    def predict_draft_outcome(self, draft: CurrentDraftState) -> PredictionResult:
        if self.model is None:
            raise ValueError("PredictionController has no model; pass a RandomForest to predict")
        return self.model.predict(self.encode_draft(draft))

    def refresh_prediction(self, draft: CurrentDraftState) -> PredictionResult:
        return self.predict_draft_outcome(draft)

    def encode_draft(self, draft: CurrentDraftState) -> FeatureVector:
        return self.encode_slots(draft.blue_team, draft.red_team)

    def encode_slots(self, blue: list[DraftSlot], red: list[DraftSlot]) -> FeatureVector:
        return feature_encoder.encode_slots(blue, red)
