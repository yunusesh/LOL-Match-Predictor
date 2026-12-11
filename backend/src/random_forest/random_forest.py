from __future__ import annotations

import pickle
import random
from collections import Counter
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Optional

from .champion_win_rates import WIN_RATE_COUNT, ChampionWinRates
from .decision_tree import DecisionTree
from .feature_encoder import SLOTS_PER_TEAM, count_picks, encode_match
from .feature_vector import FeatureVector
from .historical_dataset import HistoricalDataset
from .prediction_result import PredictionResult
from .team_side import TeamSide

WIN_RATE_FOLDS = 10


@dataclass
class RandomForest:
    model_version: str
    tree_count: int
    is_model_loaded: bool = False
    trees: list[DecisionTree] = field(default_factory=list)
    max_depth: int = 12
    min_samples_split: int = 20
    mask_rate: float = 0.5
    win_rates: Optional[ChampionWinRates] = None
    calibration_scale: Optional[float] = None

    def save_model(self, path: str) -> None:
        if not self.is_model_loaded:
            raise ValueError("Cannot save a model that has not been trained")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as file:
            pickle.dump(self, file)

    def load_model(self, path: str) -> bool:
        # Unpickling can run code, so only load model files you created.
        try:
            with open(path, "rb") as file:
                saved = pickle.load(file)
        except (OSError, EOFError, pickle.UnpicklingError, AttributeError, ImportError):
            return False
        if not isinstance(saved, RandomForest) or not saved.trees:
            return False
        for model_field in fields(self):
            setattr(self, model_field.name, getattr(saved, model_field.name))
        return True

    def predict(self, feature_vector: FeatureVector) -> PredictionResult:
        blue_share = self._blue_vote_share(feature_vector)
        blue_probability = blue_share
        if self.calibration_scale is not None:
            lead = _weighted_lead(blue_share, feature_vector)
            blue_probability = 0.5 + self.calibration_scale * lead
        red_probability = 1.0 - blue_probability

        # The votes pick the winner; calibration only adjusts the percentages.
        return PredictionResult(
            predicted_outcome=TeamSide.BLUE if blue_share > 0.5 else TeamSide.RED,
            confidence_score=max(blue_probability, red_probability),
            blue_win_probability=blue_probability,
            red_win_probability=red_probability,
        )

    def _blue_vote_share(self, feature_vector: FeatureVector) -> float:
        if not self.is_model_loaded or not self.trees:
            raise ValueError("Model is not loaded; train or load it before predicting")
        if self.win_rates is not None:
            feature_vector = self.win_rates.add_to(feature_vector)
        votes = Counter(tree.predict(feature_vector) for tree in self.trees)
        return votes[TeamSide.BLUE] / len(self.trees)

    def calibrate(self, data: HistoricalDataset, rng: Optional[random.Random] = None) -> None:
        """Learn how much of a vote lead is real, from matches not used in training.

        Least-squares fit of the result on the vote lead, using each match once as a
        complete draft and once as a partial one.
        """
        if not data.records:
            raise ValueError("Cannot calibrate on an empty dataset")
        rng = rng or random.Random()

        lead_times_result = 0.0
        lead_squared = 0.0
        for match in data.records:
            result = 0.5 if match.winner == TeamSide.BLUE else -0.5
            partial = data.mask_draft(match, rng.randint(1, 2 * SLOTS_PER_TEAM - 1), rng)
            for draft in (match, partial):
                vector = encode_match(draft)
                lead = _weighted_lead(self._blue_vote_share(vector), vector)
                lead_times_result += lead * result
                lead_squared += lead * lead

        scale = lead_times_result / lead_squared if lead_squared > 0 else 0.0
        self.calibration_scale = min(max(scale, 0.0), 1.0)

    def train(self, data: HistoricalDataset, rng: Optional[random.Random] = None) -> None:
        if not data.records:
            raise ValueError("Cannot train on an empty dataset")
        if self.tree_count < 1:
            raise ValueError("tree_count must be at least 1")
        rng = rng or random.Random()

        masked_data = self._mask_some_drafts(data, rng)
        vectors = _encode_out_of_fold(data, masked_data, rng)
        masked_data.feature_count += WIN_RATE_COUNT
        trees = []
        for tree_id in range(self.tree_count):
            tree = DecisionTree(
                tree_id=tree_id,
                max_depth=self.max_depth,
                min_samples_split=self.min_samples_split,
            )
            tree.train(
                masked_data.get_bootstrap_sample(rng=rng),
                rng,
                encode=lambda match: vectors[match.match_id],
            )
            trees.append(tree)

        self.trees = trees
        self.win_rates = ChampionWinRates.from_dataset(data)
        self.calibration_scale = None
        self.is_model_loaded = True

    def _mask_some_drafts(
        self, data: HistoricalDataset, rng: random.Random
    ) -> HistoricalDataset:
        records = [
            data.mask_draft(match, rng.randint(1, 2 * SLOTS_PER_TEAM - 1), rng)
            if rng.random() < self.mask_rate
            else match
            for match in data.records
        ]
        return HistoricalDataset(records=records, feature_count=data.feature_count)


def _weighted_lead(blue_share: float, vector: FeatureVector) -> float:
    """Blue's vote lead, scaled by how much of the draft is known."""
    return (blue_share - 0.5) * count_picks(vector) / (2 * SLOTS_PER_TEAM)


def _encode_out_of_fold(
    data: HistoricalDataset, masked_data: HistoricalDataset, rng: random.Random
) -> dict[int, FeatureVector]:
    """Encode each training match with win rates that leave out its own fold.

    Otherwise a rare setup's win rate would give away the result of the match
    it came from, and the trees would learn to read that instead.
    """
    fold_of = [rng.randrange(WIN_RATE_FOLDS) for _ in data.records]
    vectors = {}
    for fold in range(WIN_RATE_FOLDS):
        other_folds = [m for m, f in zip(data.records, fold_of) if f != fold]
        win_rates = ChampionWinRates.from_dataset(HistoricalDataset(other_folds))
        for match, match_fold in zip(masked_data.records, fold_of):
            if match_fold == fold:
                vectors[match.match_id] = win_rates.add_to(encode_match(match))
    return vectors
