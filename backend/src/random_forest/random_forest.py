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
        raise NotImplementedError


    def train(self, data: HistoricalDataset) -> None:
        raise NotImplementedError
