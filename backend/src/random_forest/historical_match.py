from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .team_side import TeamSide

if TYPE_CHECKING:
    from model.draft_slot import DraftSlot


@dataclass
class HistoricalMatch:
    match_id: int
    winner: TeamSide
    blue: list[DraftSlot] = field(default_factory=list)
    red: list[DraftSlot] = field(default_factory=list)

    def get_historical_match(self, match_id: int) -> HistoricalMatch:
        raise NotImplementedError
