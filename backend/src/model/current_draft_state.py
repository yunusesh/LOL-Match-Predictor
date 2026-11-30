from dataclasses import dataclass, field

from .draft_slot import DraftSlot


@dataclass
class CurrentDraftState:
    id: int
    current_turn: int
    red_team: list[DraftSlot] = field(default_factory=list)
    blue_team: list[DraftSlot] = field(default_factory=list)
    unavailable: list = field(default_factory=list)
    bans: list = field(default_factory=list)
    is_complete: bool = False
