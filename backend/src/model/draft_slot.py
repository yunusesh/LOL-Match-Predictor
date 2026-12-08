from dataclasses import dataclass
from typing import Optional

from random_forest.team_side import TeamSide

from .build import Build


@dataclass(slots=True)
class DraftSlot:
    slot_id: int
    team: TeamSide
    role: str
    champion_id: int
    build: Optional[Build]
    is_ban: bool
    is_locked: bool
    pick_order: int
