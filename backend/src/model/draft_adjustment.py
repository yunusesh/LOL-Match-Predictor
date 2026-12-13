from dataclasses import dataclass
from typing import Literal, Optional

from .recommendation_type import RecommendationType

BuildField = Literal["primary_rune", "secondary_rune", "spell1", "spell2"]


@dataclass
class DraftAdjustment:
    rank: int
    type: RecommendationType
    target_slot_id: int
    original_value: str
    recommended_value: str
    # Not in the UML stub. A rune/spell swap is only a pair of IDs ("12" -> "14"),
    # which cannot say whether it targets primary/secondary rune or spell 1/2.
    # apply_recommendation needs that. None for champion swaps and hand-built
    # adjustments (the controller then infers the field from original_value).
    build_field: Optional[BuildField] = None
