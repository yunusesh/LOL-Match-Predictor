from __future__ import annotations

import copy
import csv
import math
import random
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable, Optional

from .feature_encoder import FEATURE_COUNT, ROLES, SLOTS_PER_TEAM, normalize_role
from .historical_match import HistoricalMatch
from .team_side import TeamSide

if TYPE_CHECKING:
    from model.draft_slot import DraftSlot

    from .data_split import DataSplit

PARTICIPANTS = 10
REMAKE_MAX_SECONDS = 300
EMPTY_ID = -1

TEAM_ID_TO_SIDE = {"100": TeamSide.BLUE, "200": TeamSide.RED}
POSITION_TO_ROLE = {
    "TOP": "Top",
    "JUNGLE": "Jungle",
    "MIDDLE": "Middle",
    "BOTTOM": "Bottom",
    "UTILITY": "Support",
}
PARTICIPANT_FIELDS = [
    "ChampionId",
    "TeamId",
    "TeamPosition",
    "Summoner1Id",
    "Summoner2Id",
    "PrimaryStyle",
    "SubStyle",
    "TeamEarlySurrendered",
]
REQUIRED_COLUMNS = {
    "gameId",
    "endOfGameResult",
    "gameDuration",
    "team0TeamId",
    "team0Win",
    "team1TeamId",
    "team1Win",
} | {f"participant{p}{name}" for p in range(PARTICIPANTS) for name in PARTICIPANT_FIELDS}


@dataclass
class HistoricalDataset:
    records: list[HistoricalMatch] = field(default_factory=list)
    feature_count: int = 0

    def load_historical_matches(self, path: str) -> bool:
        try:
            file = open(path, newline="", encoding="utf-8")
        except OSError:
            return False

        csv.field_size_limit(2**31 - 1)
        records: list[HistoricalMatch] = []
        seen_ids: set[int] = set()
        with file:
            reader = csv.reader(file)
            header = next(reader, None)
            if header is None:
                return False
            columns = {name: index for index, name in enumerate(header)}
            if not REQUIRED_COLUMNS <= columns.keys():
                return False
            for row in reader:
                match = _parse_row(row, columns)
                if match is None or match.match_id in seen_ids:
                    continue
                seen_ids.add(match.match_id)
                records.append(match)

        if not records:
            return False
        self.records = records
        self.feature_count = FEATURE_COUNT
        return True

    def get_bootstrap_sample(
        self, sample_size: Optional[int] = None, rng: Optional[random.Random] = None
    ) -> HistoricalDataset:
        if not self.records:
            raise ValueError("Cannot sample from an empty dataset")
        rng = rng or random
        size = len(self.records) if sample_size is None else sample_size
        sample = [self.records[rng.randrange(len(self.records))] for _ in range(size)]
        return HistoricalDataset(records=sample, feature_count=self.feature_count)

    def mask_draft(
        self,
        match: HistoricalMatch,
        slots_to_blank: int,
        rng: Optional[random.Random] = None,
    ) -> HistoricalMatch:
        total_slots = 2 * SLOTS_PER_TEAM
        if not 0 <= slots_to_blank <= total_slots:
            raise ValueError(f"slots_to_blank must be between 0 and {total_slots}")
        rng = rng or random

        chosen: set[int] = set()
        while len(chosen) < slots_to_blank:
            chosen.add(rng.randrange(total_slots))

        masked = copy.deepcopy(match)
        for position in chosen:
            team = masked.blue if position < SLOTS_PER_TEAM else masked.red
            role = ROLES[position % SLOTS_PER_TEAM]
            for slot in team:
                if normalize_role(slot.role) == role:
                    slot.champion_id = EMPTY_ID
                    slot.build = None
        return masked

    def get_feature_subset(self, rng: Optional[random.Random] = None) -> list[int]:
        if self.feature_count <= 0:
            raise ValueError("feature_count must be positive")
        rng = rng or random
        subset_size = max(1, int(math.sqrt(self.feature_count)))
        return rng.sample(range(self.feature_count), subset_size)

    def split_data(
        self, train_ratio: float = 0.8, rng: Optional[random.Random] = None
    ) -> DataSplit:
        from .data_split import DataSplit

        if not self.records:
            raise ValueError("Cannot split an empty dataset")
        if not 0.0 < train_ratio < 1.0:
            raise ValueError("train_ratio must be between 0 and 1")
        rng = rng or random

        shuffled = list(self.records)
        rng.shuffle(shuffled)
        train_size = math.floor(train_ratio * len(shuffled))
        return DataSplit(
            training_data=HistoricalDataset(shuffled[:train_size], self.feature_count),
            testing_data=HistoricalDataset(shuffled[train_size:], self.feature_count),
        )


def _to_int(value: str) -> Optional[int]:
    value = value.strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        try:
            return int(float(value))
        except ValueError:
            return None


def _id_or_empty(value: str) -> int:
    parsed = _to_int(value)
    return EMPTY_ID if parsed is None or parsed <= 0 else parsed


def _winner(get: Callable[[str], str]) -> Optional[TeamSide]:
    winners = [
        TEAM_ID_TO_SIDE.get(get(f"team{t}TeamId"))
        for t in range(2)
        if get(f"team{t}Win") == "True"
    ]
    if len(winners) != 1:
        return None
    return winners[0]


def _parse_row(row: list[str], columns: dict[str, int]) -> Optional[HistoricalMatch]:
    from model.build import Build
    from model.draft_slot import DraftSlot

    if len(row) != len(columns):
        return None

    def get(name: str) -> str:
        return row[columns[name]].strip()

    if get("endOfGameResult") != "GameComplete":
        return None
    duration = _to_int(get("gameDuration"))
    if duration is None or duration < REMAKE_MAX_SECONDS:
        return None
    match_id = _to_int(get("gameId"))
    winner = _winner(get)
    if match_id is None or winner is None:
        return None

    teams: dict[TeamSide, list[DraftSlot]] = {TeamSide.BLUE: [], TeamSide.RED: []}
    for p in range(PARTICIPANTS):
        prefix = f"participant{p}"
        if get(prefix + "TeamEarlySurrendered") == "True":
            return None
        side = TEAM_ID_TO_SIDE.get(get(prefix + "TeamId"))
        role = POSITION_TO_ROLE.get(get(prefix + "TeamPosition").upper())
        champion_id = _to_int(get(prefix + "ChampionId"))
        if side is None or role is None or champion_id is None or champion_id <= 0:
            return None
        build = Build(
            primary_rune_id=_id_or_empty(get(prefix + "PrimaryStyle")),
            secondary_rune_id=_id_or_empty(get(prefix + "SubStyle")),
            spell1_id=_id_or_empty(get(prefix + "Summoner1Id")),
            spell2_id=_id_or_empty(get(prefix + "Summoner2Id")),
        )
        teams[side].append(
            DraftSlot(
                slot_id=ROLES.index(role) + 1,
                team=side,
                role=role,
                champion_id=champion_id,
                build=build,
                is_ban=False,
                is_locked=True,
                pick_order=-1,
            )
        )

    for slots in teams.values():
        if len({slot.role for slot in slots}) != SLOTS_PER_TEAM or len(slots) != SLOTS_PER_TEAM:
            return None
        slots.sort(key=lambda slot: slot.slot_id)

    return HistoricalMatch(
        match_id=match_id,
        winner=winner,
        blue=teams[TeamSide.BLUE],
        red=teams[TeamSide.RED],
    )
