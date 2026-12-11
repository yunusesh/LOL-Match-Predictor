from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from .feature_vector import FeatureVector

if TYPE_CHECKING:
    from model.draft_slot import DraftSlot

    from .historical_match import HistoricalMatch

ROLES = ["Top", "Jungle", "Middle", "Bottom", "Support"]
FIELDS_PER_SLOT = 5
SLOTS_PER_TEAM = len(ROLES)
FEATURE_COUNT = 2 * SLOTS_PER_TEAM * FIELDS_PER_SLOT
EMPTY = -1.0

_ROLE_LOOKUP = {role.upper(): role for role in ROLES}


def normalize_role(role: Optional[str]) -> Optional[str]:
    if not role:
        return None
    return _ROLE_LOOKUP.get(role.strip().upper())


def role_index(role: str) -> int:
    normalized = normalize_role(role)
    if normalized is None:
        raise ValueError(f"Unknown role: {role!r}")
    return ROLES.index(normalized)


def slot_position(team_offset: int, role: str) -> int:
    return team_offset + role_index(role)


def is_empty(slot: DraftSlot) -> bool:
    return slot.champion_id == -1


def _slot_values(slot: DraftSlot) -> list[float]:
    if is_empty(slot):
        return [EMPTY] * FIELDS_PER_SLOT
    build = slot.build
    if build is None:
        return [float(slot.champion_id)] + [EMPTY] * (FIELDS_PER_SLOT - 1)
    return [
        float(slot.champion_id),
        float(build.primary_rune_id),
        float(build.secondary_rune_id),
        float(build.spell1_id),
        float(build.spell2_id),
    ]


def encode_slots(blue: list[DraftSlot], red: list[DraftSlot]) -> FeatureVector:
    features = [EMPTY] * FEATURE_COUNT
    for team_offset, team in ((0, blue), (SLOTS_PER_TEAM, red)):
        seen: set[int] = set()
        for slot in team:
            position = slot_position(team_offset, slot.role)
            if position in seen:
                raise ValueError(f"Two slots on the same team share the role {slot.role!r}")
            seen.add(position)
            start = position * FIELDS_PER_SLOT
            features[start:start + FIELDS_PER_SLOT] = _slot_values(slot)
    return FeatureVector(features)


def count_picks(vector: FeatureVector) -> int:
    champions = vector.features[:FEATURE_COUNT:FIELDS_PER_SLOT]
    return sum(champion != EMPTY for champion in champions)


def encode_match(match: HistoricalMatch) -> FeatureVector:
    return encode_slots(match.blue, match.red)
