from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from .feature_vector import FeatureVector
from .team_side import TeamSide
from .tree_node import TreeNode

if TYPE_CHECKING:
    from .historical_dataset import HistoricalDataset


@dataclass
class DecisionTree:
    tree_id: int
    max_depth: int
    is_trained: bool = False
    root: Optional[TreeNode] = None

    def predict(self, features: FeatureVector) -> TeamSide:
        if self.root is None:
            raise ValueError(f"Tree {self.tree_id} has no root; train or load it first")
        node = self.root
        while not node.is_leaf():
            node = node.evaluate(features)
        if node.predicted_class is None:
            raise ValueError(f"Tree {self.tree_id} reached a leaf with no predicted_class")
        return node.predicted_class


    def train(self, data: HistoricalDataset) -> None:
        raise NotImplementedError

    def get_root(self) -> Optional[TreeNode]:
        return self.root
