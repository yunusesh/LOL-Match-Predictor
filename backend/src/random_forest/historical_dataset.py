from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .historical_match import HistoricalMatch

if TYPE_CHECKING:
    from .data_split import DataSplit


@dataclass
class HistoricalDataset:
    records: list[HistoricalMatch] = field(default_factory=list)
    feature_count: int = 0

    def load_historical_matches(self, path: str) -> bool:
        raise NotImplementedError

    def get_bootstrap_sample(self) -> HistoricalDataset:
        """Sample len(records) matches with replacement."""
        raise NotImplementedError


    def mask_draft(self, match: HistoricalMatch) -> HistoricalMatch:
        raise NotImplementedError

    def get_feature_subset(self) -> list[int]:
        """Random subset of sqrt(feature_count) feature indices."""
        raise NotImplementedError


    def split_data(self, train_ratio: float = 0.8) -> DataSplit:
        raise NotImplementedError

