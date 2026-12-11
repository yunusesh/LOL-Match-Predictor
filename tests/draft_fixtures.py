import random

from model.build import Build
from model.draft_slot import DraftSlot
from random_forest.historical_dataset import HistoricalDataset
from random_forest.historical_match import HistoricalMatch
from random_forest.team_side import TeamSide

D1_MATCH_ID = 5328471187

D1_PICKS = [
    (1, TeamSide.BLUE, 2, "Jungle", 254, 8000, 8100, 4, 11),
    (2, TeamSide.RED, 2, "Jungle", 64, 8000, 8100, 4, 11),
    (3, TeamSide.RED, 3, "Middle", 103, 8100, 8200, 4, 14),
    (4, TeamSide.BLUE, 3, "Middle", 61, 8200, 8300, 4, 12),
    (5, TeamSide.BLUE, 4, "Bottom", 222, 8000, 8200, 4, 7),
    (6, TeamSide.RED, 4, "Bottom", 81, 8000, 8300, 4, 7),
    (7, TeamSide.RED, 5, "Support", 99, 8200, 8300, 4, 14),
    (8, TeamSide.BLUE, 5, "Support", 412, 8400, 8300, 4, 14),
    (9, TeamSide.BLUE, 1, "Top", 897, 8400, 8300, 4, 12),
    (10, TeamSide.RED, 1, "Top", 122, 8000, 8400, 4, 6),
]

D1_VECTOR = [
    897.0, 8400.0, 8300.0, 4.0, 12.0,
    254.0, 8000.0, 8100.0, 4.0, 11.0,
    61.0, 8200.0, 8300.0, 4.0, 12.0,
    222.0, 8000.0, 8200.0, 4.0, 7.0,
    412.0, 8400.0, 8300.0, 4.0, 14.0,
    122.0, 8000.0, 8400.0, 4.0, 6.0,
    64.0, 8000.0, 8100.0, 4.0, 11.0,
    103.0, 8100.0, 8200.0, 4.0, 14.0,
    81.0, 8000.0, 8300.0, 4.0, 7.0,
    99.0, 8200.0, 8300.0, 4.0, 14.0,
]

E2_VECTOR = (
    [-1.0] * 5
    + [254.0, 8000.0, 8100.0, 4.0, 11.0]
    + [61.0, 8200.0, 8300.0, 4.0, 12.0]
    + [222.0, 8000.0, 8200.0, 4.0, 7.0]
    + [-1.0] * 5
    + [-1.0] * 5
    + [64.0, 8000.0, 8100.0, 4.0, 11.0]
    + [103.0, 8100.0, 8200.0, 4.0, 14.0]
    + [81.0, 8000.0, 8300.0, 4.0, 7.0]
    + [-1.0] * 5
)

M20_FIRST_ID = 5300000001
M20_BLUE_WINS = 11


def make_slots(last_pick: int = 10) -> tuple[list[DraftSlot], list[DraftSlot]]:
    blue: list[DraftSlot] = []
    red: list[DraftSlot] = []
    for pick, team, slot_id, role, champion, primary, secondary, spell1, spell2 in D1_PICKS:
        picked = pick <= last_pick
        slot = DraftSlot(
            slot_id=slot_id,
            team=team,
            role=role,
            champion_id=champion if picked else -1,
            build=Build(primary, secondary, spell1, spell2) if picked else None,
            is_ban=False,
            is_locked=picked,
            pick_order=pick,
        )
        (blue if team == TeamSide.BLUE else red).append(slot)
    blue.sort(key=lambda s: s.slot_id)
    red.sort(key=lambda s: s.slot_id)
    return blue, red


def make_d1_match() -> HistoricalMatch:
    blue, red = make_slots()
    return HistoricalMatch(match_id=D1_MATCH_ID, winner=TeamSide.BLUE, blue=blue, red=red)


def make_m20() -> HistoricalDataset:
    records = []
    for i in range(20):
        blue, red = make_slots()
        winner = TeamSide.BLUE if i < M20_BLUE_WINS else TeamSide.RED
        records.append(HistoricalMatch(M20_FIRST_ID + i, winner, blue, red))
    return HistoricalDataset(records=records, feature_count=50)


def make_jungle_dataset(size: int = 400) -> HistoricalDataset:
    """Blue wins exactly when its jungler's champion ID is above 200."""
    rng = random.Random(7)
    records = []
    for i in range(size):
        blue, red = make_slots()
        for slot in blue + red:
            slot.champion_id = rng.randint(1, 400)
        winner = TeamSide.BLUE if blue[1].champion_id > 200 else TeamSide.RED
        records.append(HistoricalMatch(i + 1, winner, blue, red))
    return HistoricalDataset(records=records, feature_count=50)


class ScriptedRandom:
    def __init__(self, values: list[int]):
        self.values = list(values)
        self.calls: list[int] = []

    def randrange(self, n: int) -> int:
        self.calls.append(n)
        value = self.values.pop(0)
        assert 0 <= value < n
        return value
