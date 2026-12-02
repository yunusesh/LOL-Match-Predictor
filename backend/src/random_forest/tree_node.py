from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .feature_vector import FeatureVector
from .team_side import TeamSide


@dataclass
class TreeNode:
    """A node in a decision tree. Internal nodes split on feature_id/threshold;
    leaf nodes (no children) carry predicted_class."""

    feature_id: int = -1
    threshold: float = 0.0
    predicted_class: Optional[TeamSide] = None
    left: Optional[TreeNode] = None
    right: Optional[TreeNode] = None
    blue_count: int = 0
    red_count: int = 0

    def is_leaf(self) -> bool:
        return self.left is None and self.right is None

    def evaluate(self, features: FeatureVector) -> TreeNode:
        if self.is_leaf():
            return self
        value = features.get_feature(self.feature_id)
        if value <= self.threshold:
            child = self.left
        else:
            child = self.right
        if child is None:
            raise ValueError(f"Internal node on feature {self.feature_id} is missing a child")
        return child


    def get_class_probabilities(self) -> list[float]:
        if not self.is_leaf():
            raise ValueError("Class probabilities are only defined at leaf nodes")
        total = self.blue_count + self.red_count
        if total == 0:
            return [0.5, 0.5]
        return [self.blue_count / total, self.red_count / total]
