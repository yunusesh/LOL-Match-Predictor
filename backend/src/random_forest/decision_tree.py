from __future__ import annotations

import random
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, Optional

import numpy as np

from .feature_encoder import encode_match
from .feature_vector import FeatureVector
from .team_side import TeamSide
from .tree_node import TreeNode

if TYPE_CHECKING:
    from .historical_dataset import HistoricalDataset
    from .historical_match import HistoricalMatch


@dataclass
class DecisionTree:
    tree_id: int
    max_depth: int
    is_trained: bool = False
    root: Optional[TreeNode] = None
    min_samples_split: int = 20

    def predict(self, features: FeatureVector) -> TeamSide:
        if self.root is None:
            raise ValueError(f"Tree {self.tree_id} has no root; train or load it first")
        node = self.root
        while not node.is_leaf():
            node = node.evaluate(features)
        if node.predicted_class is None:
            raise ValueError(f"Tree {self.tree_id} reached a leaf with no predicted_class")
        return node.predicted_class

    def train(
        self,
        data: HistoricalDataset,
        rng: Optional[random.Random] = None,
        encode: Callable[[HistoricalMatch], FeatureVector] = encode_match,
    ) -> None:
        if not data.records:
            raise ValueError("Cannot train on an empty dataset")
        features = np.array([encode(match).features for match in data.records])
        if features.shape[1] != data.feature_count:
            raise ValueError(
                f"Dataset has feature_count {data.feature_count}, "
                f"but its vectors have {features.shape[1]} features"
            )
        blue_won = np.array([match.winner == TeamSide.BLUE for match in data.records])
        self.root = self._build_node(features, blue_won, 0, data, rng)
        self.is_trained = True

    def _build_node(
        self,
        features: np.ndarray,
        blue_won: np.ndarray,
        depth: int,
        data: HistoricalDataset,
        rng: Optional[random.Random],
    ) -> TreeNode:
        total = len(blue_won)
        blue_count = int(blue_won.sum())
        is_pure = blue_count in (0, total)
        if depth >= self.max_depth or is_pure or total < self.min_samples_split:
            return _make_leaf(blue_count, total)

        split = _find_best_split(features, blue_won, data.get_feature_subset(rng))
        if split is None:
            return _make_leaf(blue_count, total)

        feature_id, threshold = split
        goes_left = features[:, feature_id] <= threshold
        return TreeNode(
            feature_id=feature_id,
            threshold=threshold,
            left=self._build_node(
                features[goes_left], blue_won[goes_left], depth + 1, data, rng
            ),
            right=self._build_node(
                features[~goes_left], blue_won[~goes_left], depth + 1, data, rng
            ),
        )

    def get_root(self) -> Optional[TreeNode]:
        return self.root


def _make_leaf(blue_count: int, total: int) -> TreeNode:
    red_count = total - blue_count
    return TreeNode(
        predicted_class=TeamSide.BLUE if blue_count > red_count else TeamSide.RED,
        blue_count=blue_count,
        red_count=red_count,
    )


def _gini(blue_count, total):
    blue_share = blue_count / total
    return 2.0 * blue_share * (1.0 - blue_share)


def _find_best_split(
    features: np.ndarray, blue_won: np.ndarray, feature_ids: list[int]
) -> Optional[tuple[int, float]]:
    total = len(blue_won)
    total_blue = int(blue_won.sum())
    best_impurity = _gini(total_blue, total) - 1e-12
    best_split = None

    for feature_id in feature_ids:
        order = np.argsort(features[:, feature_id])
        values = features[order, feature_id]
        # A threshold can only sit between two different values.
        cuts = np.flatnonzero(values[1:] > values[:-1])
        if len(cuts) == 0:
            continue

        left_total = cuts + 1
        left_blue = np.cumsum(blue_won[order])[cuts]
        right_total = total - left_total
        right_blue = total_blue - left_blue
        impurity = (
            left_total * _gini(left_blue, left_total)
            + right_total * _gini(right_blue, right_total)
        ) / total

        best = int(np.argmin(impurity))
        if impurity[best] < best_impurity:
            cut = cuts[best]
            best_impurity = impurity[best]
            best_split = (feature_id, float((values[cut] + values[cut + 1]) / 2))

    return best_split
