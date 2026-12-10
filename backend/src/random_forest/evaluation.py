from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, Optional

from .feature_encoder import encode_match
from .historical_dataset import HistoricalDataset
from .random_forest import RandomForest
from .team_side import TeamSide


# Log loss of always answering 50%. A useful model scores below this.
COIN_FLIP_LOG_LOSS = math.log(2)


@dataclass
class CalibrationGroup:
    matches: int
    average_confidence: float
    accuracy: float


@dataclass
class Evaluation:
    accuracy: float
    log_loss: float
    calibration: list[CalibrationGroup]


def evaluate(forest: RandomForest, data: HistoricalDataset, groups: int = 5) -> Evaluation:
    if not data.records:
        raise ValueError("Cannot evaluate on an empty dataset")

    outcomes: list[tuple[float, bool]] = []
    total_loss = 0.0
    for match in data.records:
        result = forest.predict(encode_match(match))
        outcomes.append((result.confidence_score, result.predicted_outcome == match.winner))
        winner_probability = (
            result.blue_win_probability
            if match.winner == TeamSide.BLUE
            else result.red_win_probability
        )
        # A 0% chance for the actual winner would otherwise be an infinite penalty.
        total_loss -= math.log(max(winner_probability, 1e-6))

    return Evaluation(
        accuracy=sum(correct for _, correct in outcomes) / len(outcomes),
        log_loss=total_loss / len(outcomes),
        calibration=_calibration_groups(outcomes, groups),
    )


def _calibration_groups(
    outcomes: list[tuple[float, bool]], groups: int
) -> list[CalibrationGroup]:
    """Split predictions into equal-sized groups, from least to most confident."""
    ordered = sorted(outcomes, key=lambda outcome: outcome[0])
    groups = min(groups, len(ordered))
    result = []
    for i in range(groups):
        members = ordered[i * len(ordered) // groups:(i + 1) * len(ordered) // groups]
        result.append(CalibrationGroup(
            matches=len(members),
            average_confidence=sum(confidence for confidence, _ in members) / len(members),
            accuracy=sum(correct for _, correct in members) / len(members),
        ))
    return result


def accuracy(forest: RandomForest, data: HistoricalDataset) -> float:
    return evaluate(forest, data).accuracy


def k_fold_accuracy(
    data: HistoricalDataset,
    make_forest: Callable[[], RandomForest],
    folds: int = 5,
    rng: Optional[random.Random] = None,
) -> list[float]:
    if not 2 <= folds <= len(data.records):
        raise ValueError("folds must be between 2 and the number of matches")
    rng = rng or random.Random()
    shuffled = list(data.records)
    rng.shuffle(shuffled)

    scores = []
    for fold in range(folds):
        testing = shuffled[fold::folds]
        training = [match for i, match in enumerate(shuffled) if i % folds != fold]
        forest = make_forest()
        forest.train(HistoricalDataset(training, data.feature_count), rng)
        scores.append(accuracy(forest, HistoricalDataset(testing, data.feature_count)))
    return scores
