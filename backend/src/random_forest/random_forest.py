from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .decision_tree import DecisionTree
from .feature_vector import FeatureVector
from .prediction_result import PredictionResult
from .team_side import TeamSide

if TYPE_CHECKING:
    from .historical_dataset import HistoricalDataset


@dataclass
class RandomForest:
    model_version: str
    tree_count: int
    is_model_loaded: bool = False
    trees: list[DecisionTree] = field(default_factory=list)

    def load_model(self, path: str) -> bool:
        raise NotImplementedError

    def predict(self, feature_vector: FeatureVector) -> PredictionResult:
        if not self.is_model_loaded or not self.trees:
            raise ValueError("Model is not loaded; train or load it before predicting")

        votes = Counter(tree.predict(feature_vector) for tree in self.trees)
        total = len(self.trees)
        blue_probability = votes[TeamSide.BLUE] / total
        red_probability = votes[TeamSide.RED] / total

        predicted = TeamSide.BLUE if blue_probability > 0.5 else TeamSide.RED
        return PredictionResult(
            predicted_outcome=predicted,
            confidence_score=max(blue_probability, red_probability),
            blue_win_probability=blue_probability,
            red_win_probability=red_probability,
        )


    def train(self, data: HistoricalDataset) -> None:
        raise NotImplementedError
