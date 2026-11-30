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

    def is_leaf(self) -> bool:
        return self.left is None and self.right is None

    def evaluate(self, features: FeatureVector) -> TreeNode:
        raise NotImplementedError


    def get_class_probabilities(self) -> list[float]:
        raise NotImplementedError
