from dataclasses import dataclass

from .recommendation_type import RecommendationType


@dataclass
class DraftAdjustment:
    rank: int
    type: RecommendationType
    target_slot_id: int
    original_value: str
    recommended_value: str
