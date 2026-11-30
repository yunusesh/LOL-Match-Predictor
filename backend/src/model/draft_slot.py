from dataclasses import dataclass

from random_forest.team_side import TeamSide

from .build import Build


@dataclass
class DraftSlot:
    slot_id: int
    team: TeamSide
    role: str
    champion_id: int
    build: Build
    is_ban: bool
    is_locked: bool
    pick_order: int
