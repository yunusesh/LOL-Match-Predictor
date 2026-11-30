from dataclasses import dataclass

from .team_side import TeamSide


@dataclass
class PredictionResult:
    predicted_outcome: TeamSide
    confidence_score: float
    blue_win_probability: float
    red_win_probability: float

    def get_outcome(self) -> str:
        return self.predicted_outcome.value
